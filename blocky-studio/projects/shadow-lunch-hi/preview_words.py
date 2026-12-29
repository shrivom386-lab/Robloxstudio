# -*- coding: utf-8 -*-
# Preview-only word timing estimate for storyboarding BEFORE the real narration is aligned.
# The real timings come from scripts/align.py once audio/narration.wav exists.
#   python projects/shadow-lunch-hi/preview_words.py      -> writes projects/shadow-lunch-hi/words.json
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
text = open(os.path.join(HERE, "script.txt"), encoding="utf-8").read().strip()
toks = text.split()

# pause after word i (seconds) for commas / sentence ends / the "रुको!" beat
PAUSE = {10: 0.10, 17: 0.06, 29: 0.05, 37: 0.08, 45: 0.08, 46: 0.50, 51: 0.10, 56: 0.16,
         59: 0.08, 62: 0.14, 65: 0.14, 70: 0.04}
# slightly different pace for emphasis / English words
FIXED = {"maths": 0.46, "detention": 0.62, "slip": 0.36, "principal": 0.62, "wig": 0.40, "school": 0.44,
         "bus": 0.36, "Earth": 0.50, "dessert": 0.52, "science": 0.50, "test": 0.40}
LEAD_IN = 0.12


def dur(w):
    core = re.sub(r"[^\w\u0900-\u097F]", "", w)
    if core in FIXED:
        return FIXED[core]
    if re.search(r"[A-Za-z]", core):
        return 0.14 + 0.055 * len(core)
    # Devanagari: count akshara-ish units (letters + independent vowels, marks attach)
    units = len(re.findall(r"[\u0900-\u097F]", core))
    return max(0.15, 0.095 + 0.036 * units)


t = LEAD_IN
words = []
for i, w in enumerate(toks):
    d = dur(w)
    words.append({"w": w, "t": round(t, 3), "end": round(t + d, 3)})
    t += d + PAUSE.get(i, 0.0)
speech_end = round(words[-1]["end"], 3)
out = {"source": "estimated-preview", "speech_end": speech_end, "words": words}
json.dump(out, open(os.path.join(HERE, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
for i, w in enumerate(words):
    print(f"{i:2d}  {w['t']:6.2f} - {w['end']:6.2f}  {w['w']}")
print(f"{len(words)} words, speech_end {speech_end:.2f} s")
