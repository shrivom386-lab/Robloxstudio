"""Word timestamps for a Hindi/Hinglish narration, aligned to the written script. Runs locally (faster-whisper).
usage: python align_hi.py <narration.wav> <script.txt> <words.json>
Same output contract as align.py: [{"w": <script word>, "t": start s, "end": end s}], one entry per script word, plus speech_end.
Differences from align.py: Unicode-aware normalization (Devanagari letters, matras and nukta are kept), the multilingual
Whisper model is used with Hindi as the preferred language (auto-detect as fallback), the script is given as prompt so
English words come back reliably, and misheard / transliterated words inside a replaced block are paired by position."""
import sys, json, re, subprocess, difflib, unicodedata
import numpy as np, imageio_ffmpeg
from faster_whisper import WhisperModel

wav, script_path, out = sys.argv[1:4]
raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0

def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s.replace("\u2019", "'")).lower()
    s = s.replace("\u093c", "")  # drop nukta so ज़ / ज compare equal
    keep = []
    for ch in s:
        o = ord(ch)
        if ch == "'" or ch.isalnum() or (0x0900 <= o <= 0x097f and o not in (0x0964, 0x0965)):
            keep.append(ch)
    return "".join(keep)

script_text = open(script_path, encoding="utf-8").read()
script = [w for w in script_text.split() if norm(w)]
a = [norm(w) for w in script]

model = WhisperModel("small", device="cpu", compute_type="int8")

def transcribe(lang):
    segs, _ = model.transcribe(audio, word_timestamps=True, vad_filter=False, language=lang, initial_prompt=script_text,
                               condition_on_previous_text=False)
    return [w for s in segs for w in s.words]

def align(heard):
    b = [norm(w.word) for w in heard]
    times = [None] * len(script)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i1 - i0):
                times[i0 + k] = (heard[j0 + k].start, heard[j0 + k].end)
        elif tag == "replace" and i1 - i0 == j1 - j0:  # misheard or transliterated words, same count: keep their timing
            for k in range(i1 - i0):
                times[i0 + k] = (heard[j0 + k].start, heard[j0 + k].end)
        elif tag == "replace":
            # unequal block: greedily pair the most similar tokens in order (Devanagari spelling variants)
            j = j0
            for i in range(i0, i1):
                best, bj = 0.0, None
                for jj in range(j, j1):
                    r = difflib.SequenceMatcher(None, a[i], b[jj]).ratio()
                    if r > best: best, bj = r, jj
                if bj is not None and best >= 0.72:
                    times[i] = (heard[bj].start, heard[bj].end)
                    j = bj + 1
    matched = sum(1 for t in times if t)
    # return matched count, matched indices, times
    return matched, sum(1 for k in range(len(a)) if a[k] in b), times, b

heard = transcribe("hi")
m_hi, exact_hi, times, b = align(heard)
if exact_hi < 0.5 * len(script):
    try:
        heard2 = transcribe(None)
        m_auto, exact_auto, times2, b2 = align(heard2)
        if exact_auto > exact_hi or (exact_auto == exact_hi and m_auto > m_hi):
            heard, times, b, exact_hi, m_hi = heard2, times2, b2, exact_auto, m_auto
    except Exception as e:  # keep the Hindi pass if auto-detect fails
        print("auto-detect pass failed:", e)
missing = [i for i, t in enumerate(times) if t is None]
for i in missing:  # spread unmatched words evenly between their matched neighbours
    p = next((k for k in range(i - 1, -1, -1) if times[k] and k not in missing), None)
    n = next((k for k in range(i + 1, len(times)) if times[k] and k not in missing), None)
    t0 = times[p][1] if p is not None else 0.0; t1 = times[n][0] if n is not None else len(audio) / 16000
    run = [k for k in missing if (p is None or k > p) and (n is None or k < n)]
    j = run.index(i); step = (t1 - t0) / len(run)
    times[i] = (t0 + j * step, t0 + (j + 1) * step)
# end of speech = last window above -40 dBFS (trailing silence in the file must not delay the dead stop)
win = 320; n = len(audio) // win
rms = np.sqrt((audio[:n * win].reshape(n, win) ** 2).mean(axis=1) + 1e-12)
loud = np.nonzero(20 * np.log10(rms) > -40)[0]
speech_end = float((loud[-1] + 1) * win / 16000) if len(loud) else len(audio) / 16000
json.dump({"speech_end": round(speech_end, 3), "words": [{"w": w, "t": round(t[0], 3), "end": round(t[1], 3)} for w, t in zip(script, times)]}, open(out, "w", encoding="utf-8"), indent=1)
print(f"{len(script)} script words, {len(heard)} heard, {exact_hi} exact word matches, {len(script) - len(missing)}/{len(script)} timed, {len(missing)} interpolated" + (": " + ", ".join(script[i] for i in missing) if missing else "") + f"; speech ends at {speech_end:.2f} s")
print("script:", " ".join(a)); print("heard :", " ".join(b))
