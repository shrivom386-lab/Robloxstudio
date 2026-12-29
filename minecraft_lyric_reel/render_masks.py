# =============================================================================
# render_masks.py  —  Pre-bake Devanagari PNG masks (HINDI mode only)
# =============================================================================
# Run with normal Python where Pillow is installed (OUTSIDE Blender).
# Renders each Devanagari phrase as a crisp transparent PNG mask with proper
# font shaping. typography_fx.py loads these via bpy.data.images.load().
# =============================================================================

import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    LYRIC_MASKS_DIR, FONT_PATH, TEXT_MODE, SYNCED_TIMELINE_JSON,
    WRAP_CHAR_LIMIT,
)

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    raise SystemExit("Pillow required: pip install pillow")


def _wrap(text, max_chars=WRAP_CHAR_LIMIT):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if len(trial) <= max_chars or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines[:2])


def resolve_font():
    import os
    cands = [FONT_PATH,
             r"C:/Windows/Fonts/NirmalaB.ttf",
             r"C:/Windows/Fonts/mangalb.ttf",
             r"C:/Windows/Fonts/arialbd.ttf",
             r"C:/Windows/Fonts/impact.ttf",
             "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError("No bold Devanagari-capable font found for masks.")


def render_masks(timeline_json=SYNCED_TIMELINE_JSON, out_dir=LYRIC_MASKS_DIR):
    if TEXT_MODE != "HINDI":
        print("TEXT_MODE != HINDI — skipping mask generation.")
        return []
    os.makedirs(out_dir, exist_ok=True)
    with open(timeline_json, "r", encoding="utf-8") as f:
        timeline = json.load(f)
    font_path = resolve_font()
    font_size = 200
    pad = 40
    mask_paths = []
    for p in timeline["phrases"]:
        text = _wrap(p["text"])
        # measure
        tmp = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        draw = ImageDraw.Draw(tmp)
        font = ImageFont.truetype(font_path, font_size)
        bbox = draw.textbbox((0, 0), text, font=font, stroke_width=4)
        w = bbox[2] - bbox[0] + 2 * pad
        h = bbox[3] - bbox[1] + 2 * pad
        img = Image.new("RGBA", (max(w, 1), max(h, 1)), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.text((pad - bbox[0], pad - bbox[1]), text, font=font,
                  fill=(255, 255, 255, 255), stroke_width=4,
                  stroke_fill=(255, 255, 255, 255))
        out = os.path.join(out_dir, f"phrase_{p['id']:03d}.png")
        img.save(out)
        mask_paths.append({"id": p["id"], "png": out, "text": p["text"]})
        print(f"Mask {p['id']}: {out}  ({p['text']})")
    print(f"Generated {len(mask_paths)} Devanagari masks in {out_dir}")
    return mask_paths


if __name__ == "__main__":
    render_masks()
