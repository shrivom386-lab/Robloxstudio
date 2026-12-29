# =============================================================================
# sync_engine.py  —  SRT + audio -> synced_timeline.json
# Tier 1: faster-whisper word timestamps (if available)
# Tier 2: pure-Python numpy RMS vocal onset + syllable-weighted alignment
# =============================================================================
import json
import math
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

# Optional audio deps
try:
    import numpy as np
    _HAVE_NUMPY = True
except Exception:
    np = None
    _HAVE_NUMPY = False

try:
    import wave
    _HAVE_WAVE = True
except Exception:
    _HAVE_WAVE = False

try:
    from faster_whisper import WhisperModel
    _HAVE_WHISPER = True
except Exception:
    WhisperModel = None
    _HAVE_WHISPER = False


# ---------------------------------------------------------------------------
# SRT parsing
# ---------------------------------------------------------------------------
_TIME_RE = re.compile(r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)")


def _ts_to_seconds(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse_srt(path):
    """Parse SRT into list of cues: {index, start_s, end_s, text} (verbatim,
    Speaker: tags and numbering stripped)."""
    raw = Path(path).read_text(encoding="utf-8")
    cues = []
    blocks = re.split(r"\n\s*\n", raw.strip())
    for block in blocks:
        lines = [l for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        m = _TIME_RE.search(block)
        if not m:
            continue
        start_s = _ts_to_seconds(*m.groups()[0:4])
        end_s = _ts_to_seconds(*m.groups()[4:8])
        text_lines = []
        for ln in lines:
            if _TIME_RE.search(ln):
                continue
            t = ln.strip()
            if t.isdigit():
                continue
            # strip "Speaker:" / "Speaker name:" tags
            t = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*\s*:\s*", "", t)
            text_lines.append(t)
        text = " ".join(text_lines).strip()
        if text:
            cues.append(dict(index=len(cues) + 1, start_s=start_s, end_s=end_s, text=text))
    if not cues:
        raise RuntimeError(f"No cues parsed from SRT: {path}")
    return cues


# ---------------------------------------------------------------------------
# Transliteration (HINGLISH mode)
# ---------------------------------------------------------------------------
def to_hinglish(text):
    return config.srt_to_hinglish(text)


def to_hindi(text):
    return text  # verbatim Devanagari


# ---------------------------------------------------------------------------
# Phrase splitting: long cues -> 2-4 word singable phrases
# ---------------------------------------------------------------------------
_PUNCT_SPLIT = re.compile(r"[।,.?!\u0964…\-—–]+")


def _split_into_words(text):
    # keep Devanagari/Hinglish words; split on whitespace & sentence punctuation
    parts = []
    for chunk in _PUNCT_SPLIT.split(text):
        for w in chunk.split():
            w = w.strip("।,.?!\u0964…\"'()[]")
            if w:
                parts.append(w)
    return parts


def split_cue_into_phrases(text, max_words=4, min_words=2):
    """Split a lyric line into 2-4 word phrases at natural boundaries."""
    words = _split_into_words(text)
    if not words:
        return []
    phrases = []
    i = 0
    n = len(words)
    while i < n:
        # take up to max_words, but prefer breaking at >= min_words
        take = min(max_words, n - i)
        # if remaining tail is 1 word, merge into previous phrase
        if n - i - take == 1 and take > min_words:
            take -= 1
        phrase = " ".join(words[i:i + take])
        phrases.append(phrase)
        i += take
    # merge any trailing 1-word phrase into previous
    if len(phrases) >= 2 and len(phrases[-1].split()) == 1:
        phrases[-2] = phrases[-2] + " " + phrases.pop()
    return phrases


# ---------------------------------------------------------------------------
# Audio word timings (Tier 1: faster-whisper)
# ---------------------------------------------------------------------------
def _overlaps(a_start, a_end, b_start, b_end):
    return max(a_start, b_start) < min(a_end, b_end)


def transcribe_words(audio_path):
    """Return merged list of {start, end, word}:
    Tier 1 faster-whisper word timings + Tier 2 RMS onsets to fill gaps.
    Never returns None when audio has energy — caller always gets onsets."""
    words = []
    if _HAVE_WHISPER:
        cache = os.path.join(os.path.dirname(config.SYNCED_TIMELINE_JSON),
                             "whisper_words.json")
        try:
            if os.path.exists(cache):
                words = json.load(open(cache, encoding="utf-8"))
                print(f"[whisper] loaded {len(words)} cached words")
            else:
                model = WhisperModel("small", device="cpu", compute_type="int8",
                                     download_root=os.path.join(
                                         os.path.dirname(audio_path), "whisper_models"))
                segments, info = model.transcribe(audio_path, language="hi",
                                                  word_timestamps=True, vad_filter=False,
                                                  beam_size=5, condition_on_previous_text=False)
                for seg in segments:
                    for w in seg.words:
                        words.append(dict(start=float(w.start), end=float(w.end),
                                          word=w.word, probability=float(w.probability)))
                json.dump(words, open(cache, "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                print(f"[whisper] {len(words)} words, lang={info.language} dur={info.duration:.2f}s")
        except Exception as e:
            print(f"[whisper] failed ({e}); using RMS only")

    # Tier 2 RMS onsets to cover any stretch whisper missed
    rms_segs = []
    if _HAVE_NUMPY and _HAVE_WAVE:
        try:
            rms_segs = rms_onsets(audio_path)
            print(f"[rms] {len(rms_segs)} onset segments")
        except Exception as e:
            print(f"[rms] failed ({e})")

    # Merge: keep whisper words; add RMS segments that don't overlap whisper words
    merged = list(words)
    for sg in rms_segs:
        if not any(_overlaps(sg["start"], sg["end"], w["start"], w["end"]) for w in words):
            merged.append(dict(start=sg["start"], end=sg["end"],
                               word=sg.get("word", "[vocal]"), probability=1.0))
    merged.sort(key=lambda w: w["start"])
    print(f"[merge] {len(merged)} total vocal onsets")
    return merged if merged else None


# ---------------------------------------------------------------------------
# Audio RMS onset (Tier 2 fallback)
# ---------------------------------------------------------------------------
def _read_wav_mono(wav_path):
    with wave.open(wav_path, "rb") as wf:
        nch = wf.getnchannels(); sw = wf.getsampwidth(); fr = wf.getframerate()
        n = wf.getnframes()
        raw = wf.readframes(n)
    import audioop
    mono = audioop.tomono(raw, sw, 0.5, 0.5) if nch > 1 else raw
    if sw == 2:
        samples = np.frombuffer(mono, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 1:
        samples = (np.frombuffer(mono, dtype=np.uint8).astype(np.float64) - 128) / 128.0
    else:
        samples = np.frombuffer(mono, dtype=np.float32).astype(np.float64)
    return samples, fr


def rms_onsets(audio_path):
    """Return list of {start, end, word=''} onset segments from RMS energy."""
    wav_path = audio_path.rsplit(".", 1)[0] + "_16k.wav"
    if not os.path.exists(wav_path):
        import subprocess, sys as _sys
        ff = os.path.join(os.path.dirname(config.SYNCED_TIMELINE_JSON), "ffmpeg.exe")
        # use imageio ffmpeg if available
        try:
            import imageio_ffmpeg
            ff = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            pass
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-i", audio_path,
                        "-ac", "1", "-ar", "16000", wav_path], check=True)
    samples, fr = _read_wav_mono(wav_path)
    frame = int(0.05 * fr)  # 50ms analysis frames
    rms = []
    for i in range(0, len(samples) - frame, frame):
        seg = samples[i:i + frame]
        rms.append(float(np.sqrt(np.mean(seg ** 2)) + 1e-9))
    rms = np.array(rms)
    # adaptive threshold
    thr = np.percentile(rms, 40) + 0.5 * (np.percentile(rms, 90) - np.percentile(rms, 40))
    active = rms > thr
    # group contiguous active frames into segments
    segs = []
    i = 0
    n = len(active)
    while i < n:
        if not active[i]:
            i += 1
            continue
        j = i
        while j < n and active[j]:
            j += 1
        segs.append(dict(start=i * 0.05, end=min(j * 0.05, len(samples) / fr), word=""))
        i = j
    return segs


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------
def build_timeline():
    os.makedirs(config.PROJECT_DIR, exist_ok=True)
    cues = parse_srt(config.SRT_PATH)

    # convert text per mode
    for c in cues:
        c["text_orig"] = c["text"]
        c["text"] = to_hinglish(c["text"]) if config.TEXT_MODE == "HINGLISH" else to_hindi(c["text"])

    # split cues into phrases
    raw_phrases = []  # {cue_index, text, cue_start, cue_end}
    for c in cues:
        phrases = split_cue_into_phrases(c["text"])
        for p in phrases:
            raw_phrases.append(dict(text=p, cue_start=c["start_s"], cue_end=c["end_s"],
                                    cue_index=c["index"]))

    # audio alignment
    words = transcribe_words(config.AUDIO_PATH)
    if words is None and _HAVE_NUMPY and _HAVE_WAVE:
        segs = rms_onsets(config.AUDIO_PATH)
        # synthesize pseudo-words from segments evenly
        words = []
        for sg in segs:
            words.append(dict(start=sg["start"], end=sg["end"], word="[vocal]", probability=1.0))

    # assign each phrase a start/end from vocal onsets within its cue window,
    # distributing the cue's onsets evenly across that cue's phrases so no
    # phrase spans the whole cue.
    phrases = []
    idx = 0
    for rp in raw_phrases:
        cs, ce = rp["cue_start"], rp["cue_end"]
        n_words = len(rp["text"].split())
        # onsets strictly inside this cue window
        cue_onsets = [w for w in words if cs - 0.2 <= w["start"] <= ce + 0.2]
        cue_onsets.sort(key=lambda w: w["start"])
        idx += 1
        if not cue_onsets:
            # no onset detected: synthesize even split across cue
            dur = max(0.8, ce - cs)
            np_ = max(1, int(round(dur / 0.5)))
            start_s = cs
            end_s = min(ce, cs + dur / np_)
            phrases.append(dict(id=idx, text=rp["text"], start_s=round(start_s, 3),
                                end_s=round(end_s, 3), cue_index=rp["cue_index"],
                                n_words=n_words))
            continue
        # phrase occupies its fair share of the onset timeline
        share_start = cue_onsets[0]["start"]
        share_end = cue_onsets[-1]["end"]
        # give each phrase of THIS cue an equal slice of the onset span
        # (we process phrases of a cue together; handle grouping below)
        # mark slice boundaries by cumulative fraction
        rp["_slice"] = (share_start, share_end)

    # group raw_phrases by cue and assign equal slices
    phrases = []
    idx = 0
    i = 0
    while i < len(raw_phrases):
        rp = raw_phrases[i]
        cue_idx = rp["cue_index"]
        # collect all phrases of this cue
        group = []
        j = i
        while j < len(raw_phrases) and raw_phrases[j]["cue_index"] == cue_idx:
            group.append(raw_phrases[j]); j += 1
        # onsets for this cue
        cs, ce = group[0]["cue_start"], group[0]["cue_end"]
        cue_onsets = [w for w in words if cs - 0.2 <= w["start"] <= ce + 0.2]
        cue_onsets.sort(key=lambda w: w["start"])
        ng = len(group)
        if cue_onsets:
            share_start = cue_onsets[0]["start"]
            share_end = cue_onsets[-1]["end"]
            span = max(0.6, share_end - share_start)
            per = span / ng
        else:
            span = max(0.8, ce - cs); per = span / ng
            share_start = cs; share_end = ce
        for k, rp in enumerate(group):
            idx += 1
            start_s = share_start + k * per
            end_s = min(share_start + (k + 1) * per, ce)
            # nudge start to nearest onset for beat accuracy
            best = None; best_d = 1e9
            for w in cue_onsets:
                if abs(w["start"] - start_s) < best_d:
                    best_d = abs(w["start"] - start_s); best = w["start"]
            if best is not None:
                start_s = best
            end_s = max(start_s + 0.4, min(ce, end_s))
            phrases.append(dict(id=idx, text=rp["text"], start_s=round(start_s, 3),
                                end_s=round(end_s, 3), cue_index=rp["cue_index"],
                                n_words=rp["text"].count(" ") + 1))
        i = j

    # enforce no overlap & no lyrics before first phrase start
    phrases.sort(key=lambda p: p["start_s"])
    for i in range(1, len(phrases)):
        if phrases[i]["start_s"] < phrases[i - 1]["end_s"]:
            phrases[i]["start_s"] = phrases[i - 1]["end_s"]
            if phrases[i]["end_s"] <= phrases[i]["start_s"]:
                phrases[i]["end_s"] = phrases[i]["start_s"] + 0.5

    total_frames = config.TOTAL_FRAMES
    for p in phrases:
        p["start_frame"] = max(1, int(round(p["start_s"] * config.FPS)))
        p["end_frame"] = min(total_frames, int(round(p["end_s"] * config.FPS)))
        if p["end_frame"] <= p["start_frame"]:
            p["end_frame"] = min(total_frames, p["start_frame"] + 12)
        p["mid_frame"] = (p["start_frame"] + p["end_frame"]) // 2
        p["assemble_start"] = max(1, p["start_frame"] - 4)
        p["exit_end"] = min(total_frames, p["end_frame"] + 4)

    timeline = dict(fps=config.FPS, width=config.WIDTH, height=config.HEIGHT,
                    text_mode=config.TEXT_MODE, duration_s=30.0,
                    total_frames=total_frames, audio_path=config.AUDIO_PATH,
                    srt_path=config.SRT_PATH, phrases=phrases)

    json.dump(timeline, open(config.SYNCED_TIMELINE_JSON, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # print table
    print("\n=== SYNCED TIMELINE ===")
    print(f"{'#':>3} {'start-end (s)':>14} {'frames':>12} {'phrase'}")
    for p in phrases:
        print(f"{p['id']:>3} {p['start_s']:>6.2f}-{p['end_s']:<6.2f} "
              f"{p['start_frame']:>4}-{p['end_frame']:<4}  {p['text']}")
    print(f"\nTotal phrases: {len(phrases)}  |  Total frames: {total_frames}  |  "
          f"Mode: {config.TEXT_MODE}")
    print(f"Written: {config.SYNCED_TIMELINE_JSON}\n")
    return timeline


if __name__ == "__main__":
    build_timeline()
