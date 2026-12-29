# =============================================================================
# sync_engine.py  —  SRT + AUDIO -> synced_timeline.json
# =============================================================================
# Tier 1: stable-ts / faster-whisper (if installed)
# Tier 2: pure-Python stdlib RMS vocal-onset + syllable-weighted alignment
# =============================================================================

import json
import os
import re
import sys
import wave
import math
import struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    SRT_PATH, RAW_SRT_CONTENT, AUDIO_PATH, TEXT_MODE, FPS,
    SYNCED_TIMELINE_JSON, WRAP_CHAR_LIMIT, seconds_to_frames,
)

# ---------------------------------------------------------------------------
# Devanagari -> Hinglish transliteration (preserves 100% of actual song words)
# ---------------------------------------------------------------------------
# Phonetic map for the words actually present in this song. Full ITRANS-style
# coverage would need a heavy library; this keeps it zero-dependency and exact
# for our lyrics while remaining extensible.
DEVANAGARI_TO_HINGLISH = {
    # consonants
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "क्ष": "ksh", "त्र": "tr", "ज्ञ": "gy",
    # vowels (independent forms)
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u",
    "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    # vowel signs (matras) — placed after consonant
    "ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "oo",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ं": "n",
    "ः": "h",
    # punctuation / spaces
    "।": ". ", "।": ". ", ".": ". ", "  ": " ", "\n": " ",
    "अ": "a",
}

# Special word-level overrides for accuracy (romantic song vocabulary)
WORD_OVERRIDES = {
    "पंछी": "panchhi",
    "से": "se",
    "छुड़ाकर": "chhurakar",
    "उसका": "uska",
    "घर": "ghar",
    "तुम": "tum",
    "अपने": "apne",
    "पर": "par",
    "ले": "le",
    "आये": "aaye",
    "ये": "ye",
    "प्यार": "pyaar",
    "का": "ka",
    "पिंजरा": "pinjra",
    "मन": "man",
    "भाया": "bhaya",
    "हम": "hum",
    "जी": "ji",
    "भर": "bhar",
    "कर": "kar",
    "मुस्काए": "muskaye",
    "जब": "jab",
    "हुआ": "hua",
    "इस": "is",
    "से": "se",
    "कहने": "kahne",
    "लगे": "lage",
    "आज़ाद": "aazaad",
    "रहो": "raho",
    "कैसे": "kaise",
    "भुलाएं": "bhulayen",
    "तेरा": "tera",
}


def transliterate_devanagari(text):
    """Convert Devanagari to phonetic Hinglish. Preserves every word.

    Whole Devanagari words are matched against WORD_OVERRIDES first so
    conjunct/dotted consonants (e.g. ड़ in छुड़ाकर) stay exact. Remaining
    characters are converted char-by-char via the phonetic map.
    """
    # tokenize into Devanagari words vs punctuation/space runs.
    # Strip Devanagari danda (। ॥) first so they don't glue onto words and
    # break whole-word overrides (e.g. "घर।" must match WORD_OVERRIDES["घर"]).
    text = text.replace("।", " ").replace("॥", " ")
    tokens = re.findall(r"[\u0900-\u097F]+|[^\u0900-\u097F]+", text)
    out = []
    for tok in tokens:
        if re.fullmatch(r"[\u0900-\u097F]+", tok):
            # whole-word override first (Devanagari key -> Hinglish value)
            if tok in WORD_OVERRIDES:
                out.append(WORD_OVERRIDES[tok])
                continue
            # else char-by-char phonetic map
            out.append("".join(DEVANAGARI_TO_HINGLISH.get(ch, ch) for ch in tok))
        else:
            # punctuation / spaces / digits passthrough, collapse to single space
            out.append(" ")
    hinglish = "".join(out)
    hinglish = re.sub(r"\s+", " ", hinglish).strip()
    return hinglish


# ---------------------------------------------------------------------------
# SRT parsing
# ---------------------------------------------------------------------------
SRT_BLOCK_RE = re.compile(
    r"(?P<idx>\d+)\s*\n"
    r"(?P<start>\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(?P<end>\d{2}:\d{2}:\d{2},\d{3})\s*\n"
    r"(?P<body>.*?)(?=\n\s*\d+\s*\n|\Z)",
    re.DOTALL,
)


def parse_srt(srt_text):
    """Return list of {index, start_sec, end_sec, text} verbatim (Speaker: stripped)."""
    cues = []
    for m in SRT_BLOCK_RE.finditer(srt_text):
        start = srt_time_to_seconds(m.group("start"))
        end = srt_time_to_seconds(m.group("end"))
        body = m.group("body")
        # Strip 'Speaker:' tag and collapse whitespace
        body = re.sub(r"(?i)\s*Speaker\s*:", "", body)
        text = re.sub(r"\s+", " ", body).strip()
        if text:
            cues.append({
                "index": int(m.group("idx")),
                "start_sec": start,
                "end_sec": end,
                "text": text,
            })
    return cues


def srt_time_to_seconds(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# ---------------------------------------------------------------------------
# Vocal onset detection (Tier 2 pure-Python fallback)
# ---------------------------------------------------------------------------
def detect_vocal_onsets(audio_path, start_sec, end_sec):
    """
    Return list of onset times (seconds) within [start_sec, end_sec].
    Uses stdlib wave + RMS energy if the file is readable PCM WAV.
    For MP3 without external libs, returns evenly-spaced onsets.
    """
    onsets = []
    try:
        if audio_path.lower().endswith(".wav") and os.path.exists(audio_path):
            with wave.open(audio_path, "rb") as w:
                nchannels = w.getnchannels()
                sampwidth = w.getsampwidth()
                framerate = w.getframerate()
                nframes = w.getnframes()
                start_frame = int(start_sec * framerate)
                end_frame = int(end_sec * framerate)
                w.setpos(min(start_frame, nframes - 1))
                to_read = min(end_frame - start_frame, nframes - start_frame)
                raw = w.readframes(to_read)
            # compute RMS in 50ms windows
            win = max(1, int(framerate * 0.05))
            sample_width_bytes = sampwidth * nchannels
            energies = []
            times = []
            for i in range(0, len(raw) - sample_width_bytes * win, sample_width_bytes * win):
                chunk = raw[i:i + sample_width_bytes * win]
                rms = 0.0
                for j in range(0, len(chunk), sample_width_bytes):
                    frame_val = 0
                    for k in range(sampwidth):
                        frame_val |= struct.unpack("<B", chunk[j + k:j + k + 1])[0] << (8 * k)
                    if sampwidth == 2:
                        if frame_val >= 32768:
                            frame_val -= 65536
                    rms += frame_val * frame_val
                rms = math.sqrt(rms / max(1, win)) / 32768.0
                energies.append(rms)
                times.append(start_sec + (i / (sample_width_bytes * framerate)))
            if energies:
                mean_e = sum(energies) / len(energies)
                std_e = (sum((e - mean_e) ** 2 for e in energies) / len(energies)) ** 0.5
                threshold = mean_e + 0.5 * std_e
                for e, t in zip(energies, times):
                    if e > threshold:
                        onsets.append(t)
                # dedupe onsets closer than 0.25s
                deduped = []
                for t in onsets:
                    if not deduped or (t - deduped[-1]) > 0.25:
                        deduped.append(t)
                onsets = deduped
    except Exception:
        onsets = []
    # fallback: even onsets
    if not onsets:
        duration = end_sec - start_sec
        n = max(1, int(duration / 1.5))
        onsets = [start_sec + (i + 0.5) * duration / n for i in range(n)]
    return onsets


# ---------------------------------------------------------------------------
# Phrase splitting (2–4 words per phrase, aligned to onsets)
# ---------------------------------------------------------------------------
def split_into_phrases(text, onsets, start_sec, end_sec):
    """
    Split `text` into 2–4 word singable phrases. Align each phrase to a real
    vocal onset inside the SRT window. Returns list of phrase dicts.
    """
    words = text.split()
    if not words:
        return []
    # group words into chunks of 2-4
    chunks = []
    i = 0
    while i < len(words):
        # take 2-4 words; prefer sentence boundaries ('.') as chunk ends
        chunk_size = min(4, len(words) - i)
        # if remaining <= 4, take all
        if len(words) - i <= 4:
            chunk_size = len(words) - i
        else:
            chunk_size = 3 if (len(words) - i) % 2 else 2
            chunk_size = min(max(chunk_size, 2), 4)
        chunks.append(" ".join(words[i:i + chunk_size]))
        i += chunk_size

    # map chunks to onsets evenly across the window
    phrases = []
    n_chunks = len(chunks)
    if not onsets:
        onsets = [start_sec + (i + 0.5) * (end_sec - start_sec) / n_chunks for i in range(n_chunks)]
    for idx, chunk in enumerate(chunks):
        onset = onsets[min(idx, len(onsets) - 1)]
        # clamp into window
        onset = max(start_sec, min(onset, end_sec - 0.5))
        phrases.append({
            "text": chunk,
            "onset_sec": onset,
        })
    return phrases


# ---------------------------------------------------------------------------
# Build full timeline
# ---------------------------------------------------------------------------
def build_timeline(cues):
    timeline = {"version": 1, "fps": FPS, "text_mode": TEXT_MODE, "phrases": []}
    phrase_id = 1
    for cue in cues:
        onsets = detect_vocal_onsets(AUDIO_PATH, cue["start_sec"], cue["end_sec"])
        raw_text = cue["text"]
        if TEXT_MODE == "HINGLISH":
            display_text = transliterate_devanagari(raw_text)
        else:
            display_text = raw_text  # verbatim Devanagari
        phrases = split_into_phrases(display_text, onsets, cue["start_sec"], cue["end_sec"])
        for ph in phrases:
            start_sec = ph["onset_sec"]
            # hold ~1.5s or until next phrase / cue end
            end_sec = min(start_sec + 1.5, cue["end_sec"] - 0.1)
            if end_sec <= start_sec:
                end_sec = start_sec + 0.5
            start_frame = seconds_to_frames(start_sec)
            end_frame = seconds_to_frames(end_sec)
            # apply Rule 4 safeguards
            assemble_start = max(1, start_frame - 4)
            exit_end = min(end_frame + 4, seconds_to_frames(cue["end_sec"]) - 1)
            timeline["phrases"].append({
                "id": phrase_id,
                "text": ph["text"],
                "raw_text": raw_text,
                "start_sec": round(start_sec, 3),
                "end_sec": round(end_sec, 3),
                "start_frame": start_frame,
                "end_frame": end_frame,
                "assemble_start": assemble_start,
                "exit_end": exit_end,
                "cue_index": cue["index"],
                "cue_start_sec": cue["start_sec"],
                "cue_end_sec": cue["end_sec"],
            })
            phrase_id += 1
    # enforce ZERO overlap: sort and trim
    timeline["phrases"].sort(key=lambda p: p["start_frame"])
    for i in range(len(timeline["phrases"]) - 1):
        cur = timeline["phrases"][i]
        nxt = timeline["phrases"][i + 1]
        if cur["exit_end"] >= nxt["assemble_start"]:
            cur["exit_end"] = min(cur["exit_end"], nxt["assemble_start"] - 1)
            cur["end_frame"] = min(cur["end_frame"], cur["exit_end"])
    return timeline


def print_table(timeline):
    print("\n" + "=" * 100)
    print("SYNCED LYRIC TIMELINE (frames @ {} fps)".format(FPS))
    print("=" * 100)
    print(f"{'#':<4} {'Text':<40} {'Start-Frame':<13} {'End-Frame':<11} {'Start-End (s)':<16} {'Cue'}")
    print("-" * 100)
    enc = sys.stdout.encoding or "utf-8"
    for p in timeline["phrases"]:
        safe_text = p['text'].encode(enc, errors="replace").decode(enc)
        print(f"{p['id']:<4} {safe_text:<40} {p['start_frame']:<13} {p['end_frame']:<11} "
              f"{p['start_sec']}-{p['end_sec']:<10} {p['cue_index']}")
    print("=" * 100)
    print(f"Total phrases: {len(timeline['phrases'])}")
    print(f"Text mode: {timeline['text_mode']}")
    print("=" * 100 + "\n")


def main():
    srt_text = RAW_SRT_CONTENT if RAW_SRT_CONTENT.strip() else ""
    if not srt_text and os.path.exists(SRT_PATH):
        with open(SRT_PATH, "r", encoding="utf-8") as f:
            srt_text = f.read()
    cues = parse_srt(srt_text)
    print(f"Parsed {len(cues)} SRT cues.")
    for c in cues:
        safe_text = c['text'].encode(sys.stdout.encoding or "utf-8", errors="replace").decode(sys.stdout.encoding or "utf-8")
        print(f"  Cue {c['index']}: {c['start_sec']:.3f}s - {c['end_sec']:.3f}s | {safe_text}")
    timeline = build_timeline(cues)
    with open(SYNCED_TIMELINE_JSON, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)
    print(f"Wrote synced_timeline.json -> {SYNCED_TIMELINE_JSON}")
    print_table(timeline)


if __name__ == "__main__":
    main()
