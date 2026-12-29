# =============================================================================
# config.py  —  Minecraft 3D Vertical Lyric Reel (Blender 4.x pipeline)
# =============================================================================
# USER INPUTS (ONLY CHANGE THESE FOR EACH NEW SONG)
# =============================================================================

import os

# --- Project root (this file's folder) ---------------------------------------
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Audio & subtitle inputs -------------------------------------------------
AUDIO_PATH = os.path.join(ROOT_DIR, "..", "clip_01_00-01-25_00-01-55.mp3")
SRT_PATH   = os.path.join(ROOT_DIR, "..", "Untitled - December 28, 2026.srt")

# TEXT_MODE: "HINGLISH" (zero-dependency native Blender, ultra-reliable)
#            "HINDI"    (Devanagari via pre-baked PNG masks -> 3D voxel cubes)
TEXT_MODE = "HINGLISH"

# Font path — auto-resolved if missing (see typography_fx.py / materials.py)
FONT_PATH = os.path.join(ROOT_DIR, "fonts", "NotoSansDevanagari-Black.ttf")

OUTPUT_MP4 = os.path.join(ROOT_DIR, "final_reel.mp4")

# --- RAW SRT content (verbatim from your .srt file) --------------------------
# Paste your .srt text here. sync_engine.py parses this (or SRT_PATH).
RAW_SRT_CONTENT = """\
1
00:00:03,290 --> 00:00:12,589
Speaker:
पंछी से छुड़ाकर उसका घर। तुम
अपने घर पर ले आये। ये प्यार का

2
00:00:12,589 --> 00:00:22,190
Speaker:
पिंजरा मन भाया। हम जी भर भर कर
मुस्काए। जब प्यार हुआ इस पिंजरे

3
00:00:22,190 --> 00:00:30,100
Speaker:
से तुम कहने लगे आज़ाद रहो। हम
कैसे भुलाएं प्यार तेरा।
"""

# =============================================================================
# CHARACTER BIBLE (LOCKED ACROSS ALL SCENES)
# =============================================================================
CHARACTER_BIBLE = {
    "Hero_Boy": {
        "skin": "#E0AC82",
        "hair": "dark brown 3D blocky",
        "glasses": "#111111",
        "kurta": "#0F8B8D",
        "stole": "#F28C28",
        "pajama": "#F4F1EA",
        "shoes": "#4A2C1D",
    },
    "Hero_Girl": {
        "skin": "#E3B088",
        "hair": "dark brown 3D + side flower clip",
        "bindi": "#D92B2B",
        "bangles": "#F4C430",
        "saree": "#E63982",
        "pallu_hem": "#F4C430",
    },
}

# =============================================================================
# RENDER SETTINGS
# =============================================================================
BLOCK = 0.5  # 0.5m beveled voxel unit
RESOLUTION_X = 1080
RESOLUTION_Y = 1920          # Vertical 9:16 Reels/Shorts
FPS = 30
AUDIO_SYNC = True

# MODE: "LYRIC_CHECK" | "SYNC_TEST" | "FINAL"
#   LYRIC_CHECK -> renders ONLY 3 sample frames (Phrase #1, middle, last)
#   SYNC_TEST   -> fast 360x640 draft (4 samples) with audio muxed + MM:SS timer
#   FINAL       -> full 1080x1920 30fps production MP4 with audio
MODE = "LYRIC_CHECK"

# Timing safeguards (frames)
POP_FRAMES = 4          # snappy voxel assemble
EXIT_FRAMES = 4         # crisp scatter/shrink exit
PRE_HIDE_FRAMES = 4     # hidden before assemble_start - 4
HOVER_PCT = 0.02        # gentle 2% floating hover during hold
OVERSHOOT = 1.08        # bouncy overshoot 1.08 -> 1.0

# Camera-locked lyric framing
LYRIC_LOCAL_Z = -3.4            # directly in front of camera
LYRIC_LOCAL_Y = -0.30           # camera-space Y offset -> upper-middle safe zone (-Y = up on screen)
SAFE_ZONE_TOP_PCT = (0.22, 0.38)  # upper-middle 22%-38% from top
BBOX_WIDTH_PCT = (0.60, 0.82)     # bbox spans 60%-82% of frame width
WRAP_CHAR_LIMIT = 14            # wrap to 2 lines if > 14 chars
ASSERT_MIN_X = 0.04
ASSERT_MAX_X = 0.96
ASSERT_MIN_Y = 0.22
ASSERT_MAX_Y = 0.38

# Output files
SYNCED_TIMELINE_JSON = os.path.join(ROOT_DIR, "synced_timeline.json")
LYRIC_MASKS_DIR = os.path.join(ROOT_DIR, "lyric_masks")
LYRIC_CHECK_FRAME = os.path.join(ROOT_DIR, "lyric_check_frame.png")

# =============================================================================
# Helpers
# =============================================================================
def srt_time_to_seconds(t):
    """'00:00:03,290' -> 3.29"""
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)

def seconds_to_frames(sec, fps=FPS):
    return int(round(sec * fps))
