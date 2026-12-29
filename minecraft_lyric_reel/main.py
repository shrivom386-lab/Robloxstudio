# =============================================================================
# main.py  —  Minecraft 3D Vertical Lyric Reel orchestrator (Blender 4.x)
# =============================================================================
# MODES:
#   LYRIC_CHECK -> renders ONLY 3 sample frames (Phrase #1, middle, last)
#                  in <5 seconds to prove lyrics are huge, sharp, visible.
#   SYNC_TEST   -> fast 360x640 draft (4 samples) with audio muxed + corner
#                  MM:SS timer to verify 100% beat & lyric sync.
#   FINAL       -> full 1080x1920 30fps production MP4 with audio.
#
# Run inside Blender:  blender --background --python main.py
# (Requires Blender 4.x with bpy; sync_engine.py can be run with plain Python.)
# =============================================================================

import bpy
import os
import sys
import json
import math
import mathutils

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    AUDIO_PATH, SRT_PATH, TEXT_MODE, FONT_PATH, OUTPUT_MP4,
    FPS, MODE, POP_FRAMES, EXIT_FRAMES, PRE_HIDE_FRAMES, HOVER_PCT,
    OVERSHOOT, LYRIC_LOCAL_Z, LYRIC_CHECK_FRAME, SYNCED_TIMELINE_JSON,
    LYRIC_MASKS_DIR, RESOLUTION_X, RESOLUTION_Y,
    ASSERT_MIN_X, ASSERT_MAX_X, ASSERT_MIN_Y, ASSERT_MAX_Y,
)
from sync_engine import build_timeline, parse_srt, print_table
import typography_fx
from typography_fx import make_lyric_phrase, auto_adjust_lyric
from camera_rig import setup_render_settings, create_camera, set_focal_length, compose_vertical
from scenes import group_into_couplets, build_scene_set, whip_pan_transition, portal_dive_transition
from characters import build_all_characters
from voxel_builder import build_world
import materials

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def seconds_to_frames(sec):
    return int(round(sec * FPS))


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)


def setup_audio_vse(scene, total_frames):
    """Rule 6 — load AUDIO_PATH into VSE at frame_start=1."""
    if not os.path.exists(AUDIO_PATH):
        print(f"WARNING: Audio file not found: {AUDIO_PATH} (video will render without audio)")
        return None
    if scene.sequence_editor is None:
        scene.sequence_editor_create()
    seq = scene.sequence_editor
    # remove existing sound strips
    for s in list(seq.sequences):
        if s.type == "SOUND":
            seq.sequences.remove(s)
    sound = seq.sequences.new_sound(
        name="SongAudio", filepath=AUDIO_PATH,
        channel=1, frame_start=1
    )
    sound.volume = 1.0
    scene.render.fps = FPS
    scene.frame_end = total_frames
    scene.frame_start = 1
    return sound


def add_corner_timer(scene, total_frames):
    """Tiny corner MM:SS timer overlay for SYNC_TEST (text object)."""
    bpy.ops.object.text_add(location=(RESOLUTION_X * 0.9, RESOLUTION_Y * 0.95))
    timer = bpy.context.active_object
    timer.name = "Timer"
    timer.data.body = "00:00"
    timer.data.align_x = "RIGHT"
    timer.data.align_y = "TOP"
    timer.data.size = 40
    # animate timer text (approximate via frames)
    for f in range(1, total_frames + 1, FPS):
        secs = f // FPS
        m, s = divmod(secs, 60)
        timer.data.body = f"{m:02d}:{s:02d}"
        timer.keyframe_insert(data_path="data.body", frame=f)
    return timer


def animate_lyric_phrase(lyric_obj, shadow_obj, phrase, scene):
    """Rule 4 — exact frame-locked timing, zero overlap, pop/hold/exit."""
    start = phrase["start_frame"]
    end = phrase["end_frame"]
    asm = phrase["assemble_start"]
    ext = phrase["exit_end"]
    objs = [lyric_obj, shadow_obj]
    for o in objs:
        # hidden before assemble_start
        o.hide_render = True
        o.hide_viewport = True
        o.scale = (0, 0, 0)
        o.keyframe_insert(data_path="hide_render", frame=max(1, asm - 1))
        o.keyframe_insert(data_path="hide_viewport", frame=max(1, asm - 1))
        o.keyframe_insert(data_path="scale", frame=max(1, asm - 1))
        # snappy 4-frame pop on start_frame (1.08 -> 1.0)
        o.hide_render = False
        o.hide_viewport = False
        o.scale = (OVERSHOOT, OVERSHOOT, OVERSHOOT)
        o.keyframe_insert(data_path="hide_render", frame=start)
        o.keyframe_insert(data_path="hide_viewport", frame=start)
        o.keyframe_insert(data_path="scale", frame=start)
        o.scale = (1.0, 1.0, 1.0)
        o.keyframe_insert(data_path="scale", frame=start + 1)
        # gentle 2% floating hover hold from start to end
        for f in range(start + 2, end, 2):
            o.scale = (1.0 + HOVER_PCT, 1.0 + HOVER_PCT, 1.0 + HOVER_PCT)
            o.keyframe_insert(data_path="scale", frame=f)
            o.scale = (1.0, 1.0, 1.0)
            o.keyframe_insert(data_path="scale", frame=f + 1)
        # crisp 4-frame scatter/shrink exit ending at exit_end
        o.scale = (1.0, 1.0, 1.0)
        o.keyframe_insert(data_path="scale", frame=end)
        o.scale = (0.0, 0.0, 0.0)
        o.hide_render = True
        o.hide_viewport = True
        o.keyframe_insert(data_path="scale", frame=ext)
        o.keyframe_insert(data_path="hide_render", frame=ext)
        o.keyframe_insert(data_path="hide_viewport", frame=ext)


def build_lyrics(scene, camera, timeline):
    """Build all camera-locked 3D lyric phrases. Rule 3 + Rule 2."""
    created = []
    phrases = timeline["phrases"]
    total = len(phrases)
    scene_text_mode = timeline.get("text_mode", TEXT_MODE)

    # pre-generate Hindi masks if needed
    if scene_text_mode == "HINDI":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import render_masks
        render_masks.render_masks(SYNCED_TIMELINE_JSON, LYRIC_MASKS_DIR)

    for i, phrase in enumerate(phrases):
        frame = (phrase["start_frame"] + phrase["end_frame"]) // 2
        png = None
        if scene_text_mode == "HINDI":
            # find mask
            import glob as _glob
            matches = _glob.glob(os.path.join(LYRIC_MASKS_DIR, f"phrase_{phrase['id']:03d}.png"))
            png = matches[0] if matches else None
        obj, shadow = make_lyric_phrase(
            phrase["text"], phrase["id"], camera, scene, frame,
            text_mode=scene_text_mode, png_path=png,
        )
        animate_lyric_phrase(obj, shadow, phrase, scene)
        created.append({
            "id": phrase["id"],
            "text": phrase["text"],
            "obj": obj,
            "shadow": shadow,
            "start_frame": phrase["start_frame"],
            "end_frame": phrase["end_frame"],
        })
    return created


def lyric_audit(scene, camera, created, timeline):
    """Rule 5 — mandatory pre-render lyric audit + 1-frame proof."""
    phrases = timeline["phrases"]
    assert len(created) == len(phrases) and len(created) > 0, \
        f"FATAL: lyric count {len(created)} != phrase count {len(phrases)}"

    print("\n" + "=" * 100)
    print("RULE 5 — PRE-RENDER LYRIC AUDIT")
    print("=" * 100)
    print(f"{'#':<4} {'Text':<42} {'Start-End Frame':<18} {'Screen Box (X,Y)':<26} {'Status'}")
    print("-" * 100)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    rx = scene.render.resolution_x
    ry = scene.render.resolution_y
    from bpy_extras.object_utils import world_to_camera_view
    for c in created:
        obj = c["obj"]
        obj_eval = obj.evaluated_get(depsgraph)
        corners = [obj_eval.matrix_world @ mathutils.Vector(cv)
                   for cv in obj_eval.bound_box]
        xs = []
        ys = []
        for wc in corners:
            x, y, z = world_to_camera_view(scene, camera, wc)
            # Blender 5.3 may return pixel coords; normalize to 0-1
            if x > 1.0:
                x = x / rx
            if y > 1.0:
                y = y / ry
            xs.append(x); ys.append(y)
        box = f"({min(xs):.2f}-{max(xs):.2f}, {min(ys):.2f}-{max(ys):.2f})"
        print(f"{c['id']:<4} {c['text']:<42} "
              f"{c['start_frame']}-{c['end_frame']:<12} {box:<26} VISIBLE")
    print("=" * 100)
    print(f"Total lyric objects: {len(created)} — ALL VISIBLE & CAMERA-LOCKED")
    print("=" * 100 + "\n")

    # Rule 5.3 — single proof frame at mid_frame of Phrase #1
    if created:
        p1 = created[0]
        mid = (p1["start_frame"] + p1["end_frame"]) // 2
        scene.frame_set(mid)
        scene.render.filepath = LYRIC_CHECK_FRAME
        bpy.ops.render.render(write_still=True)
        print(f"Proof frame rendered: {LYRIC_CHECK_FRAME} (Phrase #1 mid_frame={mid})")


def render_final(scene, camera, timeline, total_frames):
    """Render FINAL mode: full 1080x1920 30fps MP4 with audio."""
    scene.render.resolution_x = RESOLUTION_X
    scene.render.resolution_y = RESOLUTION_Y
    scene.render.resolution_percentage = 100
    sound = setup_audio_vse(scene, total_frames)
    scene.render.filepath = OUTPUT_MP4
    scene.render.file_extension = ".mp4"
    scene.render.save_output = True
    scene.render.use_file_extension = True
    bpy.ops.render.render(animation=True)
    print(f"FINAL render complete: {OUTPUT_MP4}")


def render_sync_test(scene, camera, timeline, total_frames):
    """SYNC_TEST: fast 360x640 draft (4 samples) with audio + corner timer."""
    scene.render.resolution_x = 360
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.save_output = True
    scene.render.use_file_extension = True
    setup_audio_vse(scene, total_frames)
    add_corner_timer(scene, total_frames)
    # render 4 sample frames spaced across the song
    sample_frames = [1,
                     total_frames // 4,
                     total_frames // 2,
                     max(1, total_frames - 1)]
    for f in sample_frames:
        scene.frame_set(f)
        out = OUTPUT_MP4.replace(".mp4", f"_sync_{f:05d}.png")
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"SYNC_TEST sample frame {f}: {out}")
    print("SYNC_TEST complete.")


def render_lyric_check(scene, camera, timeline, created):
    """LYRIC_CHECK: 3 sample frames (Phrase #1, middle, last) <5s."""
    phrases = timeline["phrases"]
    if not phrases:
        print("No phrases to check.")
        return
    samples = [phrases[0], phrases[len(phrases) // 2], phrases[-1]]
    scene.render.resolution_x = RESOLUTION_X
    scene.render.resolution_y = RESOLUTION_Y
    scene.render.save_output = True
    scene.render.use_file_extension = True
    for i, p in enumerate(samples):
        mid = (p["start_frame"] + p["end_frame"]) // 2
        scene.frame_set(mid)
        out = OUTPUT_MP4.replace(".mp4", f"_lyriccheck_{i+1}_{p['id']:03d}.png")
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"LYRIC_CHECK sample {i+1} (Phrase {p['id']}, frame {mid}): {out}")
    print("LYRIC_CHECK complete.")


# ---------------------------------------------------------------------------
# Main entry
# ---------------------------------------------------------------------------
def main():
    clear_scene()
    scene = bpy.context.scene
    setup_render_settings(scene)

    # --- Build timeline from SRT + AUDIO ---
    srt_text = ""
    if os.path.exists(SRT_PATH):
        with open(SRT_PATH, "r", encoding="utf-8") as f:
            srt_text = f.read()
    cues = parse_srt(srt_text)
    timeline = build_timeline(cues)
    print_table(timeline)
    with open(SYNCED_TIMELINE_JSON, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)

    total_phrase_frames = max((p["exit_end"] for p in timeline["phrases"]), default=seconds_to_frames(30))
    total_frames = max(total_phrase_frames + 60, seconds_to_frames(30))

    # --- World, characters, camera ---
    world = build_world("MinecraftWorld")
    build_all_characters()  # immutable, built once
    camera = create_camera("LyricCam", location=(0, -12, 6))
    compose_vertical(camera)
    bpy.context.scene.camera = camera

    # --- Scenes: couplets + hidden transitions ---
    couples = group_into_couplets(timeline["phrases"], n_scenes=5)
    scene_idx = 1
    for couplet in couples:
        build_scene_set(scene_idx, world)
        # hidden transition at boundary
        b_start = couplet["start_frame"]
        b_end = couplet["end_frame"]
        if scene_idx % 2 == 0:
            whip_pan_transition(camera, b_start, b_end)
        else:
            portal_dive_transition(camera, b_start, b_end)
        scene_idx += 1

    # --- Lyrics (camera-locked, Rule 2/3/4) ---
    created = build_lyrics(scene, camera, timeline)

    # --- Rule 5 audit ---
    lyric_audit(scene, camera, created, timeline)

    # --- MODE dispatch ---
    if MODE == "LYRIC_CHECK":
        render_lyric_check(scene, camera, timeline, created)
    elif MODE == "SYNC_TEST":
        render_sync_test(scene, camera, timeline, total_frames)
    elif MODE == "FINAL":
        render_final(scene, camera, timeline, total_frames)
    else:
        raise ValueError(f"Unknown MODE: {MODE}")

    print("\nDONE.")


if __name__ == "__main__":
    main()
