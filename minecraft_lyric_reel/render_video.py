# =============================================================================
# render_video.py  —  Pure-Python (Pillow + imageio-ffmpeg) synced lyric video
# =============================================================================
# Renders a 1080x1920 30fps vertical Minecraft-style 3D lyric reel WITHOUT
# Blender. Uses synced_timeline.json (SRT timing) + the song MP3.
#
#   pip install Pillow imageio-ffmpeg
#   py render_video.py [--mode hinglish|hindi]
# =============================================================================

import os
import sys
import json
import math
import subprocess
import argparse

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

W, H = 1080, 1920
FPS = 30
AUDIO = os.path.join(ROOT, "..", "clip_01_00-01-25_00-01-55.mp3")
TIMELINE = os.path.join(ROOT, "synced_timeline.json")
OUT = os.path.join(ROOT, "final_reel.mp4")

# ---- palette (Minecraft + warm lantern feel) --------------------------------
C_SKY_TOP = (13, 20, 44)
C_SKY_MID = (28, 46, 86)
C_SKY_BOT = (10, 18, 36)
C_HILL = (14, 42, 40)
C_HILL_BACK = (18, 56, 52)
C_GRASS = (24, 78, 48)
C_GRASS_LIGHT = (36, 110, 64)
C_LANTERN = (255, 168, 72)
C_LANTERN_GLOW = (255, 196, 96)
C_GOLD = (255, 213, 79)
C_CREAM = (255, 248, 231)
C_SHADOW = (20, 12, 8)
C_GRID = (255, 255, 255, 14)

# Hero_Boy / Hero_Girl palette from CHARACTER_BIBLE
BOY_SKIN = (224, 172, 130)
BOY_HAIR = (74, 44, 29)
BOY_KURTA = (15, 139, 141)
BOY_STOLE = (242, 140, 40)
BOY_PAJAMA = (244, 241, 234)
BOY_SHOES = (74, 44, 29)
GIRL_SKIN = (227, 176, 136)
GIRL_HAIR = (74, 44, 29)
GIRL_SAREE = (230, 57, 130)
GIRL_GOLD = (244, 196, 48)
GIRL_BINDI = (217, 43, 43)

EMPHASIS_HINGLISH = {"pyaar", "pyaar ka", "aazaad", "raho", "pyaar tera"}
EMPHASIS_HINDI = {"प्यार", "आज़ाद", "रहो", "तेरा"}

# Hindi phrase text (verbatim word chunks aligned to the same timeline)
HINDI_TEXTS = {
    1: "पंछी से", 2: "छुड़ाकर उसका", 3: "घर तुम", 4: "अपने घर",
    5: "पर ले", 6: "आये ये प्यार का", 7: "पिंजरा मन", 8: "भाया हम",
    9: "जी भर", 10: "भर कर", 11: "मुस्काए जब", 12: "प्यार हुआ इस पिंजरे",
    13: "से तुम कहने", 14: "लगे आज़ाद", 15: "रहो हम", 16: "कैसे भुलाएं प्यार तेरा",
}

# ---- fonts ------------------------------------------------------------------
def resolve_font(hindi=False):
    cands = []
    if hindi:
        cands += [os.path.join(ROOT, "fonts", "NotoSansDevanagari-Black.ttf"),
                  r"C:/Windows/Fonts/NirmalaB.ttf",
                  r"C:/Windows/Fonts/mangalb.ttf",
                  r"C:/Windows/Fonts/arialbd.ttf"]
    else:
        cands += [r"C:/Windows/Fonts/arialbd.ttf",
                  r"C:/Windows/Fonts/impact.ttf",
                  r"C:/Windows/Fonts/calibrib.ttf",
                  r"C:/Windows/Fonts/NirmalaB.ttf"]
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError("No bold font found")


# ---- background (static) ----------------------------------------------------
def make_background():
    img = Image.new("RGB", (W, H), C_SKY_TOP)
    px = img.load()
    # vertical gradient: top deep blue -> mid twilight -> bottom dark
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            k = t / 0.55
            r = int(C_SKY_TOP[0] + (C_SKY_MID[0] - C_SKY_TOP[0]) * k)
            g = int(C_SKY_TOP[1] + (C_SKY_MID[1] - C_SKY_TOP[1]) * k)
            b = int(C_SKY_TOP[2] + (C_SKY_MID[2] - C_SKY_TOP[2]) * k)
        else:
            k = (t - 0.55) / 0.45
            r = int(C_SKY_MID[0] + (C_SKY_BOT[0] - C_SKY_MID[0]) * k)
            g = int(C_SKY_MID[1] + (C_SKY_BOT[1] - C_SKY_MID[1]) * k)
            b = int(C_SKY_MID[2] + (C_SKY_BOT[2] - C_SKY_MID[2]) * k)
        row = (r, g, b)
        for x in range(W):
            px[x, y] = row

    # voxel grid (subtle)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 60
    for x in range(0, W, step):
        gd.line([(x, 0), (x, H)], fill=(120, 160, 255, 18), width=1)
    for y in range(0, H, step):
        gd.line([(0, y), (W, y)], fill=(120, 160, 255, 18), width=1)
    img = Image.alpha_composite(img.convert("RGBA"), grid)

    d = ImageDraw.Draw(img)

    # stars (fixed pixel dots)
    stars = [(120, 150), (260, 90), (410, 210), (600, 120), (780, 180),
             (920, 100), (1000, 260), (180, 340), (320, 420), (700, 360),
             (860, 440), (520, 60), (60, 280), (990, 400), (740, 70)]
    for sx, sy in stars:
        d.rectangle([sx, sy, sx + 4, sy + 4], fill=(220, 235, 255, 180))
        d.rectangle([sx - 6, sy + 1, sx + 10, sy + 3], fill=(180, 210, 255, 90))
        d.rectangle([sx + 1, sy - 6, sx + 3, sy + 10], fill=(180, 210, 255, 90))

    # blocky moon (top right, faded)
    moon_x, moon_y, s = 880, 210, 22
    for mx in range(moon_x, moon_x + s * 3, s):
        for my in range(moon_y, moon_y + s * 3, s):
            if (mx, my) in ((moon_x, moon_y + 2 * s), (moon_x + 2 * s, moon_y)):
                continue
            d.rectangle([mx, my, mx + s - 2, my + s - 2], fill=(236, 226, 196, 210))

    # stepped voxel hills (back layer)
    hill_back = [(0, 1480)]
    for i in range(0, W + 1, 60):
        h = 1320 + int(70 * math.sin(i * 0.004 + 1.2)) + int(40 * math.sin(i * 0.011))
        hill_back.append((i, h))
    hill_back += [(W, H), (0, H)]
    d.polygon(hill_back, fill=C_HILL_BACK)

    # front voxel hills with step blocks
    hill_front = [(0, 1560)]
    for i in range(0, W + 1, 45):
        h = 1490 + int(40 * math.sin(i * 0.006 + 0.4)) + int(22 * math.sin(i * 0.017 + 2))
        h = (h // 45) * 45  # quantize -> blocky steps
        hill_front.append((i, h))
    hill_front += [(W, H), (0, H)]
    d.polygon(hill_front, fill=C_HILL)

    # grass top blocks on front hill
    for i in range(0, W, 45):
        h = 1490 + int(40 * math.sin(i * 0.006 + 0.4)) + int(22 * math.sin(i * 0.017 + 2))
        h = (h // 45) * 45
        d.rectangle([i, h, i + 40, h + 14], fill=C_GRASS_LIGHT)
        d.rectangle([i, h + 14, i + 40, h + 26], fill=C_GRASS)

    return img


# ---- simple blocky characters (static, drawn on ground) ----------------------
def draw_block(d, x, y, w, h, color):
    d.rectangle([x, y, x + w, y + h], fill=color)


def draw_boy(d, cx, base_y, scale=1.0):
    """Minecraft blocky Hero_Boy (stepped rectangles)."""
    s = scale
    def bx(x, y, w, h, col):
        draw_block(d, cx + int(x * s), base_y + int(y * s), int(w * s), int(h * s), col)
    # legs / pajama
    bx(-30, -95, 24, 70, BOY_PAJAMA)
    bx(6, -95, 24, 70, BOY_PAJAMA)
    bx(-32, -25, 28, 18, BOY_SHOES)
    bx(4, -25, 28, 18, BOY_SHOES)
    # torso kurta
    bx(-40, -200, 80, 110, BOY_KURTA)
    # stole (saffron)
    bx(-10, -200, 20, 118, BOY_STOLE)
    # arms
    bx(-58, -196, 18, 84, BOY_KURTA)
    bx(40, -196, 18, 84, BOY_KURTA)
    bx(-56, -112, 14, 22, BOY_SKIN)
    bx(42, -112, 14, 22, BOY_SKIN)
    # head
    bx(-34, -286, 68, 68, BOY_SKIN)
    # hair
    bx(-36, -300, 72, 30, BOY_HAIR)
    bx(-36, -270, 10, 26, BOY_HAIR)
    bx(26, -270, 10, 26, BOY_HAIR)
    # glasses
    bx(-26, -254, 22, 10, (17, 17, 17))
    bx(4, -254, 22, 10, (17, 17, 17))
    bx(-4, -250, 8, 4, (17, 17, 17))
    # smile
    bx(-8, -232, 16, 4, (120, 70, 50))


def draw_girl(d, cx, base_y, scale=1.0):
    s = scale
    def bx(x, y, w, h, col):
        draw_block(d, cx + int(x * s), base_y + int(y * s), int(w * s), int(h * s), col)
    # flared saree skirt (stepped)
    bx(-46, -80, 92, 30, GIRL_SAREE)
    bx(-38, -112, 76, 32, GIRL_SAREE)
    bx(-30, -140, 60, 28, GIRL_SAREE)
    # gold hem
    bx(-48, -54, 96, 12, GIRL_GOLD)
    # torso blouse
    bx(-32, -200, 64, 64, GIRL_SAREE)
    # pallu (gold, diagonal stepped)
    bx(-40, -204, 26, 40, GIRL_GOLD)
    bx(-22, -170, 26, 40, GIRL_GOLD)
    bx(-4, -136, 26, 22, GIRL_GOLD)
    # arms + bangles
    bx(-52, -196, 16, 74, GIRL_SKIN)
    bx(36, -196, 16, 74, GIRL_SKIN)
    bx(-52, -136, 16, 10, GIRL_GOLD)
    bx(36, -136, 16, 10, GIRL_GOLD)
    # head
    bx(-32, -284, 64, 68, GIRL_SKIN)
    # hair + flower clip
    bx(-34, -298, 68, 30, GIRL_HAIR)
    bx(-40, -284, 12, 60, GIRL_HAIR)
    bx(28, -284, 12, 50, GIRL_HAIR)
    bx(24, -296, 16, 16, (255, 140, 60))
    bx(28, -292, 8, 8, (255, 220, 120))
    # bindi
    bx(-2, -262, 6, 6, GIRL_BINDI)
    # eyes
    bx(-18, -252, 8, 8, (30, 20, 20))
    bx(10, -252, 8, 8, (30, 20, 20))
    # smile
    bx(-8, -230, 16, 4, (150, 60, 70))


def draw_lantern(d, x, y, t):
    """Warm glowing lantern with animated bobbing."""
    bob = int(math.sin(t * 2.2 + x * 0.05) * 8)
    yy = y + bob
    # glow halo
    for r, a in ((46, 26), (30, 44), (16, 70)):
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=(255, 190, 90, a))
    # cap + body + flame
    d.rectangle([x - 14, yy - 22, x + 14, yy - 12], fill=(60, 40, 24, 230))
    d.rectangle([x - 12, yy - 12, x + 12, yy + 16], fill=(255, 168, 72, 240))
    d.rectangle([x - 6, yy - 6, x + 6, yy + 10], fill=(255, 226, 140, 255))
    d.rectangle([x - 12, yy + 16, x + 12, yy + 22], fill=(60, 40, 24, 230))
    d.line([(x, yy - 22), (x, yy - 40)], fill=(60, 40, 24, 200), width=3)


# ---- text rendering: 3D voxel style ------------------------------------------
def wrap_words(words, font, max_width):
    lines, cur = [], []
    for w in words:
        trial = cur + [w]
        width = font.getbbox(" ".join(trial))[2]
        if width <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = [w]
    if cur:
        lines.append(cur)
    return lines[:2]


def render_phrase_layer(phrase, font_path, is_hindi=False, font_size=128):
    """Render phrase to an RGBA layer with 3D extruded shadow + warm fill + glow."""
    font = ImageFont.truetype(font_path, font_size)
    words = phrase.split()
    emphasis = EMPHASIS_HINDI if is_hindi else EMPHASIS_HINGLISH

    # wrap to max 2 lines, max width token-based on font size
    max_w = int(W * 0.86)
    lines = wrap_words(words, font, max_w)
    line_h = int(font_size * 1.12)
    total_h = line_h * len(lines)
    pad = 60
    layer_w, layer_h = W, total_h + pad * 2

    # --- text mask for glow ---
    mask = Image.new("L", (layer_w, layer_h), 0)
    md = ImageDraw.Draw(mask)
    em_mask = Image.new("L", (layer_w, layer_h), 0)
    ed = ImageDraw.Draw(em_mask)

    y = pad
    for line in lines:
        # center each line
        line_text_w = font.getbbox(" ".join(line))[2]
        x = (layer_w - line_text_w) // 2
        for w in line:
            ww = font.getbbox(w)[2]
            # advance with space
            is_em = any(e in w.lower() for e in emphasis)
            target = ed if is_em else md
            target.text((x, y), w, font=font, fill=255, stroke_width=2, stroke_fill=255)
            x += ww + font.getbbox(" ")[2]
        y += line_h

    # glow: blurred copy of full mask tinted warm
    full = Image.new("L", (layer_w, layer_h), 0)
    full.paste(md, (0, 0))
    full = Image.composite(full, full, Image.new("L", (layer_w, layer_h), 255))
    # combine masks
    comb = Image.new("L", (layer_w, layer_h), 0)
    comb.paste(Image.new("L", (layer_w, layer_h), 255), mask=md)  # no-op placeholder
    # easier: create colored layer via colorize
    def colorize(mask_img, color):
        layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
        solid = Image.new("RGBA", (layer_w, layer_h), color + (255,))
        layer.paste(solid, mask=mask_img)
        return layer

    glow_src = Image.new("L", (layer_w, layer_h), 0)
    glow_src = Image.frombytes("L", (layer_w, layer_h), bytes([
        max(md.getpixel((xx, yy)), ed.getpixel((xx, yy)))
        for yy in range(layer_h) for xx in range(layer_w)
    ]))
    glow = glow_src.filter(ImageFilter.GaussianBlur(18))

    out = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))

    # 1) glow (warm)
    g_layer = colorize(glow, (255, 200, 100))
    g_alpha = g_layer.getchannel("A").point(lambda a: int(a * 0.55))
    g_layer.putalpha(g_alpha)
    out = Image.alpha_composite(out, g_layer)

    # 2) 3D extruded shadow: offsets (12,12)->(3,3) in dark
    for off in range(14, 0, -3):
        col = (20, 12, 8, 255)
        # build shadow from both masks
        sh = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (layer_w, layer_h), col), (off, off), mask=glow_src)
        out = Image.alpha_composite(out, sh)

    # 3) main fill (cream) & emphasis (gold)
    fill = colorize(md, C_CREAM)
    out = Image.alpha_composite(out, fill)
    em = colorize(ed, C_GOLD)
    out = Image.alpha_composite(out, em)

    # 4) crisp dark outline for readability
    edge = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    edge.paste(Image.new("RGBA", (layer_w, layer_h), C_SHADOW + (255,)), (0, 0), mask=glow_src)
    # outline only: erode
    return out


def render_phrase_layer_fast(phrase, font_path, is_hindi=False, font_size=128):
    """Faster, cleaner 3D text renderer (word-by-word, no per-pixel python)."""
    font = ImageFont.truetype(font_path, font_size)
    words = phrase.split()
    emphasis = EMPHASIS_HINDI if is_hindi else EMPHASIS_HINGLISH
    max_w = int(W * 0.86)
    lines = wrap_words(words, font, max_w)
    line_h = int(font_size * 1.15)
    total_h = line_h * len(lines)
    pad = 70
    layer_w, layer_h = W, total_h + pad * 2

    # Build color masks
    fill_mask = Image.new("L", (layer_w, layer_h), 0)
    gold_mask = Image.new("L", (layer_w, layer_h), 0)
    fmd = ImageDraw.Draw(fill_mask)
    gmd = ImageDraw.Draw(gold_mask)

    y = pad
    space_w = font.getbbox(" ")[2]
    for line in lines:
        line_w = font.getbbox(" ".join(line))[2]
        x = (layer_w - line_w) // 2
        for w in line:
            ww = font.getbbox(w)[2]
            is_em = any(e in w.lower() for e in emphasis)
            d = gmd if is_em else fmd
            d.text((x, y), w, font=font, fill=255, stroke_width=3, stroke_fill=255)
            x += ww + space_w
        y += line_h

    # combined mask
    all_mask = Image.new("L", (layer_w, layer_h), 0)
    all_mask.paste(fill_mask, (0, 0))
    all_mask.paste(gold_mask, (0, 0), mask=gold_mask)

    out = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))

    # 1) soft glow
    glow = all_mask.filter(ImageFilter.GaussianBlur(16))
    glow_layer = Image.new("RGBA", (layer_w, layer_h), (255, 205, 110, 0))
    glow_layer.putalpha(glow.point(lambda a: int(a * 0.5)))
    out = Image.alpha_composite(out, glow_layer)

    # 2) extruded dark 3D shadow (stepped offsets)
    shadow_mask = Image.new("L", (layer_w, layer_h), 0)
    for off in (12, 9, 6, 3):
        shifted = Image.new("L", (layer_w, layer_h), 0)
        shifted.paste(all_mask, (off, off))
        shadow_mask.paste(255, mask=shifted)
    shadow_layer = Image.new("RGBA", (layer_w, layer_h), C_SHADOW + (255,))
    shadow_layer.putalpha(shadow_mask)
    out = Image.alpha_composite(out, shadow_layer)

    # 3) outline (1px dark border) for contrast
    outline = all_mask.filter(ImageFilter.MaxFilter(5))
    outline_layer = Image.new("RGBA", (layer_w, layer_h), C_SHADOW + (255,))
    outline_layer.putalpha(outline)
    out = Image.alpha_composite(out, outline_layer)

    # 4) main fill (cream / gold)
    cream_layer = Image.new("RGBA", (layer_w, layer_h), C_CREAM + (255,))
    cream_layer.putalpha(fill_mask)
    out = Image.alpha_composite(out, cream_layer)
    gold_layer = Image.new("RGBA", (layer_w, layer_h), C_GOLD + (255,))
    gold_layer.putalpha(gold_mask)
    out = Image.alpha_composite(out, gold_layer)

    # 5) inner highlight line (subtle bright top edge)
    highlight = fill_mask.filter(ImageFilter.MinFilter(7))
    # skip for simplicity

    return out


# ---- animation helpers -------------------------------------------------------
def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def phrase_anim_state(t, start, end):
    """Return (visible, scale, alpha, dy) for phrase at time t."""
    pop = 0.22   # seconds pop-in
    out = 0.16   # seconds pop-out
    if t < start or t > end:
        return False, 1.0, 0.0, 0
    if t < start + pop:
        k = (t - start) / pop
        scale = 0.55 + 0.45 * ease_out_back(k)
        # slight overshoot bounce
        scale *= 1.0 + 0.06 * math.sin(k * math.pi)
        alpha = min(1.0, k * 3.0)
    elif t > end - out:
        k = (t - (end - out)) / out
        scale = 1.0 + 0.10 * k
        alpha = 1.0 - k
    else:
        scale = 1.0
        alpha = 1.0
    # gentle hover
    dy = int(math.sin((t - start) * 2.4) * 5)
    return True, scale, alpha, dy


# ---- main renderer -----------------------------------------------------------
def render(mode="hinglish", out_path=None):
    from PIL import Image as _I
    out_path = out_path or OUT
    # timeline
    with open(TIMELINE, "r", encoding="utf-8") as f:
        tl = json.load(f)
    phrases = tl["phrases"]
    is_hindi = (mode == "hindi")
    font_path = resolve_font(hindi=is_hindi)

    # audio duration
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    dur = 30.0
    try:
        gen = imageio_ffmpeg.read_frames(AUDIO)
        meta = next(gen)
        dur = float(meta.get("duration", 30.0))
        gen.close()
    except Exception as e:
        print("duration meta failed, using 30s:", e)
    dur = max(dur, max(p["end_sec"] for p in phrases) + 0.5)
    total_frames = int(math.ceil(dur * FPS))
    print(f"Render: {total_frames} frames @ {FPS} fps, {dur:.2f}s, mode={mode}")
    print(f"Font: {font_path}")

    # pre-render phrase layers
    layers = {}
    for p in phrases:
        text = HINDI_TEXTS.get(p["id"], p["text"]) if is_hindi else p["text"]
        layers[p["id"]] = render_phrase_layer_fast(text, font_path, is_hindi=is_hindi)

    # background + characters & lanterns (pre-composited static part)
    bg = make_background().convert("RGBA")
    # draw characters once onto a static overlay (so they sit on the hill)
    char_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(char_layer)
    draw_boy(cd, 420, 1600, scale=1.05)
    draw_girl(cd, 660, 1600, scale=1.05)
    bg = Image.alpha_composite(bg, char_layer)

    # lantern layer (animated -> redrawn each frame)
    lanterns = [(140, 780), (930, 830), (250, 1180), (830, 1230), (540, 1010)]

    # spawn ffmpeg
    cmd = [
        ffmpeg, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", AUDIO,
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(total_frames):
            t = fi / FPS
            frame = bg.copy()
            # draw lanterns (animated glow)
            fl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(fl)
            for (lx, ly) in lanterns:
                draw_lantern(ld, lx, ly, t)
            frame = Image.alpha_composite(frame, fl)

            # active phrase
            for p in phrases:
                vis, scale, alpha, dy = phrase_anim_state(t, p["start_sec"], p["end_sec"])
                if not vis or alpha <= 0.01:
                    continue
                layer = layers[p["id"]]
                if scale != 1.0:
                    nw = max(1, int(layer.width * scale))
                    nh = max(1, int(layer.height * scale))
                    layer = layer.resize((nw, nh), Image.LANCZOS)
                if alpha < 0.999:
                    a = layer.getchannel("A").point(lambda v: int(v * alpha))
                    layer = layer.copy()
                    layer.putalpha(a)
                # center horizontally, place in upper-middle safe zone (center y ~ 560)
                x = (W - layer.width) // 2
                y = 560 - layer.height // 2 + dy
                frame.alpha_composite(layer, (x, y))
                break

            proc.stdin.write(frame.convert("RGB").tobytes())
            if fi % 90 == 0:
                print(f"  frame {fi}/{total_frames}")
    finally:
        proc.stdin.close()
        rc = proc.wait()
    print("ffmpeg exit:", rc)
    if rc != 0:
        raise RuntimeError("ffmpeg failed")
    print("WROTE:", out_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["hinglish", "hindi"], default="hinglish")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    render(args.mode, args.out)
