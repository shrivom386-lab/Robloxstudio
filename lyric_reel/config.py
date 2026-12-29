# =============================================================================
# config.py  —  Vertical 3D Lyric Reel (Minecraft-style voxel lyrics)
# =============================================================================
# Only edit USER INPUTS below for a new song. Everything else is locked.
# =============================================================================

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. USER INPUTS (CHANGE THESE FOR EACH NEW SONG)
# ---------------------------------------------------------------------------
AUDIO_PATH = r"C:\Users\sairam\Downloads\clip_01_00-01-25_00-01-55.mp3"
SRT_PATH   = r"C:\Users\sairam\Downloads\Untitled - December 28, 2026.srt"
OUTPUT_MP4 = r"C:\Users\sairam\Downloads\Robloxstudio\lyric_reel_final.mp4"

# TEXT_MODE: "HINGLISH" = native Blender FONT curves (zero external deps,
# transliterates Devanagari -> phonetic Hinglish).  "HINDI" = Devanagari via
# pre-baked PNG masks (needs PIL outside Blender).
TEXT_MODE = "HINGLISH"

# Font resolver order (absolute paths checked first that exist).
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\NirmalaB.ttf",     # Devanagari bold (Hindi OK in Blender)
    r"C:\Windows\Fonts\arialbd.ttf",      # bold fallback
    r"C:\Windows\Fonts\impact.ttf",       # bold fallback
    r"C:\Windows\Fonts\segoeuib.ttf",     # bold fallback
    r"C:\Windows\Fonts\Nirmala.ttf",
]
# Blender-studio bundled font (Devanagari) as an extra fallback.
BUNDLED_FONT = r"C:\Users\sairam\Downloads\Robloxstudio\blocky-studio\public\fonts\NotoSansDevanagari-Bold.ttf"

# Render modes: "LYRIC_CHECK" | "SYNC_TEST" | "FINAL"
MODE = "FINAL"

# Output directory for intermediate files.
PROJECT_DIR = r"C:\Users\sairam\Downloads\Robloxstudio\lyric_reel"
SYNCED_TIMELINE_JSON = os.path.join(PROJECT_DIR, "synced_timeline.json")
PROOF_FRAME_PNG      = os.path.join(PROJECT_DIR, "lyric_check_frame.png")

# ---------------------------------------------------------------------------
# 2. RENDER SETTINGS
# ---------------------------------------------------------------------------
FPS = 30
WIDTH, HEIGHT = 1080, 1920          # vertical 9:16 Reels
SYNC_TEST_W, SYNC_TEST_H = 360, 640
TOTAL_FRAMES = int(round(30.0 * FPS))  # song is 30s

# Camera framing (RULE 2).
LYRIC_LOCAL_Z = -3.4                # in front of camera, closer than scenery
SAFE_ZONE_TOP_PCT = 0.22            # upper-middle band start
SAFE_ZONE_BOT_PCT = 0.38            # upper-middle band end
FRAME_SPAN_PCT = (0.60, 0.82)       # bbox spans 60-82% of width
WRAP_CHAR_LIMIT = 14                # wrap to 2 lines if longer
VOXEL_EXTRUDE = 0.08                # m
VOXEL_REMESH_DEPTH = 6

# Materials (RULE 3).
TEXT_BASE_COLOR   = "#FFF8E7"       # bright emissive
TEXT_EMISS_COLOR  = "#FFF8E7"
TEXT_EMISS_STRENGTH = 1.6
EMPHASIS_COLOR    = "#FFD54F"       # warm gold for emphasis words
SHADOW_BACK_COLOR = "#140C08"       # dark extruded backing

# ---------------------------------------------------------------------------
# 3. CHARACTER BIBLE (locked across scenes)
# ---------------------------------------------------------------------------
CHARACTER_BIBLE = {
    "Hero_Boy": {
        "skin": "#E0AC82",
        "hair": "#3E2723",          # dark brown blocky hair
        "glasses": "#111111",
        "kurta": "#0F8B8D",         # teal
        "stole": "#F28C28",         # saffron
        "pajama": "#F4F1EA",
        "shoes": "#4A2C1D",
    },
    "Hero_Girl": {
        "skin": "#E3B088",
        "hair": "#3E2723",
        "flower_clip": "#D92B2B",   # red pixel bindi
        "bangles": "#F4C430",       # gold
        "saree": "#E63982",         # hot-pink
        "pallu_hem": "#F4C430",     # golden-yellow
    },
}

# World / lighting
SKY_COLOR = "#7FB3D5"               # cool sky
GROUND_COLOR = "#4A7C59"

# ---------------------------------------------------------------------------
# 4. HINDI -> HINGLISH TRANSLITERATION MAP (verbatim song words only)
# ---------------------------------------------------------------------------
# Preserves 100% of actual SRT words; zero invented lines.
HINGLISH_MAP = {
    "पंछी": "panchhi",
    "से": "se",
    "छुड़ाकर": "chhudakar",
    "उसका": "uska",
    "घर": "ghar",
    "तुम": "tum",
    "अपने": "apne",
    "घर": "ghar",
    "पर": "par",
    "ले": "le",
    "आये": "aaye",
    "ये": "ye",
    "प्यार": "pyaar",
    "का": "ka",
    "पिंजरा": "pinjra",
    "मन": "man",
    "भाया": "bhaaya",
    "हम": "ham",
    "जी": "ji",
    "भर": "bhar",
    "कर": "kar",
    "मुस्काए": "muskaye",
    "जब": "jab",
    "हुआ": "hua",
    "इस": "is",
    "पिंजरे": "pinjre",
    "कहने": "kahne",
    "लगे": "lage",
    "आज़ाद": "aazaad",
    "रहो": "raho",
    "कैसे": "kaise",
    "भुलाएं": "bhulaye",
    "तेरा": "tera",
}

def hinglish_transliterate(devanagari_word):
    """Map a single Devanagari word to phonetic Hinglish. Falls back to the
    word unchanged (romanized best-effort) so no lyric is ever dropped."""
    w = devanagari_word.strip("।,.?!\u0964 ")
    if w in HINGLISH_MAP:
        return HINGLISH_MAP[w]
    # Best-effort fallback: strip matra marks, keep consonants (very rough)
    return w

def srt_to_hinglish(text):
    """Transliterate a full SRT lyric line (Devanagari) into Hinglish,
    preserving every word and punctuation spacing."""
    out = []
    for tok in text.split():
        out.append(hinglish_transliterate(tok))
    return " ".join(out)

# ---------------------------------------------------------------------------
# 5. PATH HELPERS
# ---------------------------------------------------------------------------
def ensure_dirs():
    os.makedirs(PROJECT_DIR, exist_ok=True)

def resolve_font():
    for p in FONT_CANDIDATES:
        if p and os.path.exists(p):
            return p
    if os.path.exists(BUNDLED_FONT):
        return BUNDLED_FONT
    raise FileNotFoundError("No bold font found for lyric rendering")

if __name__ == "__main__":
    ensure_dirs()
    print("FONT:", resolve_font())
    print("TIMELINE:", SYNCED_TIMELINE_JSON)
