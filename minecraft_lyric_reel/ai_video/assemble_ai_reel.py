# =============================================================================
# assemble_ai_reel.py  —  Post-production for the AI-generated lyric reel
# =============================================================================
#  - reads 5 AI video clips (ai_video/clips/shot_1.mp4 .. shot_5.mp4)
#  - normalises each to 1080x1920 @ 30fps, 6.0s slot, 0.267s crossfades
#  - overlays SRT-synced 3D voxel lyric text (16 phrases from synced_timeline)
#  - muxes the original song MP3 (AI clip audio is discarded)
#
#  Usage:
#    py assemble_ai_reel.py --mode hinglish --out ai_reel_hinglish.mp4
#    py assemble_ai_reel.py --mode hindi    --out ai_reel_hindi.mp4
#  Options:
#    --lyric-y 480        vertical centre of lyric block (px)
#    --no-scrim           disable soft dark gradient behind lyrics
#    --clips shot_1.mp4,shot_2.mp4,...   custom clip list (names in ai_video/clips)
# =============================================================================

import os
import sys
import json
import math
import argparse
import subprocess

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # minecraft_lyric_reel/
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import render_video as rv  # reuse lyric renderer + fonts + phrase animation
import imageio_ffmpeg

W, H = rv.W, rv.H
FPS = 30
N_SHOTS = 5
SHOT_DUR = 6.0
SHOT_FRAMES = int(SHOT_DUR * FPS)          # 180
XFADE_FRAMES = 8                           # ~0.267 s crossfade
CLIP_FRAMES = SHOT_FRAMES + XFADE_FRAMES   # 188 frames needed per clip
TOTAL_FRAMES = N_SHOTS * SHOT_FRAMES       # 900 -> 30.0 s

TIMELINE = os.path.join(ROOT, "synced_timeline.json")
AUDIO = os.path.join(ROOT, "..", "clip_01_00-01-25_00-01-55.mp3")
CLIPS_DIR = os.path.join(HERE, "clips")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FSIZE = W * H * 3


def _read_exact(stream, nbytes):
    chunks = []
    remaining = nbytes
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def iter_clip_frames(path, n_frames):
    """Yield exactly n_frames RGB frames (bytes) of path at 1080x1920@30fps."""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-stream_loop", "-1", "-i", path,
        "-an",
        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}",
        "-t", f"{(n_frames + 2) / FPS:.4f}",
        "-r", str(FPS),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    got = 0
    last = None
    try:
        while got < n_frames:
            buf = _read_exact(proc.stdout, FSIZE)
            if len(buf) < FSIZE:
                # clip ended unexpectedly: hold last frame (or black)
                if last is None:
                    last = bytes(FSIZE)
                buf = last
            else:
                last = buf
            got += 1
            yield buf
    finally:
        try:
            proc.stdout.close()
        except Exception:
            pass
        try:
            proc.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def make_scrim(lyric_y, band_half=260, strength=120):
    """Soft dark horizontal gradient behind lyric block for legibility."""
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = scrim.load()
    top = lyric_y - band_half
    bot = lyric_y + band_half
    for y in range(H):
        if y < top - band_half or y > bot + band_half:
            a = 0
        elif y < top:
            k = (y - (top - band_half)) / max(1, band_half)
            a = int(strength * k)
        elif y <= bot:
            a = strength
        else:
            k = 1 - (y - bot) / max(1, band_half)
            a = int(strength * k)
        if a > 0:
            row = (8, 6, 18, a)
            for x in range(W):
                px[x, y] = row
    return scrim


def blend_frames(a_rgb_bytes, b_rgb_bytes, k):
    """Crossfade two raw RGB frames. k in [0,1] -> weight of b."""
    ia = Image.frombytes("RGB", (W, H), a_rgb_bytes)
    ib = Image.frombytes("RGB", (W, H), b_rgb_bytes)
    return Image.blend(ia, ib, k)


def fade_black(img, k):
    """k=0 -> black, k=1 -> original."""
    if k >= 0.999:
        return img
    black = Image.new("RGB", img.size, (0, 0, 0))
    return Image.blend(black, img, max(0.0, min(1.0, k)))


def build_phrase_layers(phrases, font_path, is_hindi):
    layers = {}
    for p in phrases:
        text = rv.HINDI_TEXTS.get(p["id"], p["text"]) if is_hindi else p["text"]
        layers[p["id"]] = rv.render_phrase_layer_fast(text, font_path, is_hindi=is_hindi)
    return layers


def prep_layer(layer, scale, alpha):
    out = layer
    if scale != 1.0:
        nw = max(1, int(out.width * scale))
        nh = max(1, int(out.height * scale))
        out = out.resize((nw, nh), Image.LANCZOS)
    if alpha < 0.999:
        out = out.copy()
        out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out


def find_active_phrase(phrases, t):
    for p in phrases:
        if p["start_sec"] <= t <= p["end_sec"]:
            return p
    return None


def assemble(mode="hinglish", out_path=None, lyric_y=480, scrim=True, clip_names=None, clips_dir=None):
    out_path = out_path or os.path.join(HERE, f"ai_reel_{mode}.mp4")
    is_hindi = (mode == "hindi")
    font_path = rv.resolve_font(hindi=is_hindi)

    with open(TIMELINE, "r", encoding="utf-8") as f:
        tl = json.load(f)
    phrases = tl["phrases"]

    clips_dir = clips_dir or CLIPS_DIR
    if clip_names is None:
        clip_names = [f"shot_{i}.mp4" for i in range(1, N_SHOTS + 1)]
    clips = [os.path.join(clips_dir, n) for n in clip_names]
    for c in clips:
        if not os.path.exists(c):
            raise FileNotFoundError(c)

    print(f"[assemble] mode={mode} font={os.path.basename(font_path)} lyric_y={lyric_y} scrim={scrim}")
    layers = build_phrase_layers(phrases, font_path, is_hindi)
    scrim_img = make_scrim(lyric_y) if scrim else None

    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", AUDIO,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        out_path,
    ]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    g = 0  # global frame index
    prev_tail = None  # last XFADE_FRAMES raw frames of previous shot
    try:
        for k, clip_path in enumerate(clips):
            tail = []
            it = iter_clip_frames(clip_path, CLIP_FRAMES)
            for idx, raw in enumerate(it):
                if idx >= SHOT_FRAMES:
                    if k < N_SHOTS - 1:
                        tail.append(raw)
                    continue
                # --- base frame (with crossfade at shot start) ---
                if k > 0 and idx < XFADE_FRAMES and prev_tail is not None:
                    w = (idx + 0.5) / XFADE_FRAMES
                    frame = blend_frames(prev_tail[idx], raw, w)
                else:
                    frame = Image.frombytes("RGB", (W, H), raw)
                frame = frame.convert("RGBA")

                # --- fade from black at very start / to black at very end ---
                if g < 12:
                    frame = fade_black(frame.convert("RGB"), g / 12.0).convert("RGBA")
                elif g >= TOTAL_FRAMES - 15:
                    frame = fade_black(frame.convert("RGB"), (TOTAL_FRAMES - 1 - g) / 15.0).convert("RGBA")

                # --- scrim + lyric ---
                if scrim_img is not None:
                    frame = Image.alpha_composite(frame, scrim_img)
                t = g / FPS
                p = find_active_phrase(phrases, t)
                if p is not None:
                    vis, scale, alpha, dy = rv.phrase_anim_state(t, p["start_sec"], p["end_sec"])
                    if vis and alpha > 0.01:
                        layer = prep_layer(layers[p["id"]], scale, alpha)
                        x = (W - layer.width) // 2
                        y = lyric_y - layer.height // 2 + dy
                        frame.alpha_composite(layer, (x, y)) if (x >= 0 and y >= 0) else frame.paste(layer, (x, y), layer)

                # --- write to encoder ---
                enc.stdin.write(frame.convert("RGB").tobytes())
                g += 1

                if g % 90 == 0:
                    print(f"  [assemble] frame {g}/{TOTAL_FRAMES}  (shot {k + 1})")
            prev_tail = tail if k < N_SHOTS - 1 else None

        if g != TOTAL_FRAMES:
            print(f"[assemble] WARNING: wrote {g} frames, expected {TOTAL_FRAMES}")
    finally:
        try:
            enc.stdin.close()
        except Exception:
            pass
        rc = enc.wait()

    print("[assemble] ffmpeg exit:", rc)
    if rc != 0:
        raise RuntimeError("ffmpeg encode failed")
    print("[assemble] WROTE:", out_path)
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["hinglish", "hindi"], default="hinglish")
    ap.add_argument("--out", default=None)
    ap.add_argument("--lyric-y", type=int, default=480)
    ap.add_argument("--no-scrim", action="store_true")
    ap.add_argument("--clips", default=None, help="comma separated clip filenames in ai_video/clips")
    ap.add_argument("--clips-dir", default=None, help="directory containing the clips (default: ai_video/clips)")
    args = ap.parse_args()
    names = [c.strip() for c in args.clips.split(",")] if args.clips else None
    assemble(args.mode, args.out, args.lyric_y, not args.no_scrim, names, args.clips_dir)
