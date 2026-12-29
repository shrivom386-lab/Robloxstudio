# =============================================================================
# render_video_v2.py — Upgraded local lyric reel (5 shots, camera moves, motion)
# =============================================================================
# Uses the same visual anchors as STYLE_BIBLE.md (voxel Minecraft look, Hero_Boy,
# Hero_Girl, golden cage + bird, lantern-lit night village) but adds:
#   - 5-shot storyboard with cinematic camera moves (push-in, tilt, pan, pull-back)
#   - animated golden bird, bobbing lanterns, rising sky lanterns, fireflies,
#     twinkling stars, character bob
#   - crossfades between shots, vignette, lyric scrim, fade in/out
#   - SRT-synced 3D voxel lyrics (Hinglish or Hindi), original song muxed
#
#   py render_video_v2.py --mode hinglish --out ai_reel_v2_hinglish.mp4
#   py render_video_v2.py --mode hindi    --out ai_reel_v2_hindi.mp4
#   py render_video_v2.py --smoke         (save one QA frame per shot)
# =============================================================================

import os
import sys
import math
import json
import random
import argparse
import subprocess

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import render_video as rv
import assemble_ai_reel as asm
import imageio_ffmpeg

W, H = rv.W, rv.H
FPS = 30
CANVAS_W, CANVAS_H = 1296, 2304          # 1.2x canvas -> room for camera moves
N_SHOTS = 5
SHOT_FRAMES = 180                        # 6.0 s
SHOT_DUR = SHOT_FRAMES / FPS             # 6.0 s
XFADE_FRAMES = 8                         # 0.267 s crossfade
TOTAL_FRAMES = N_SHOTS * SHOT_FRAMES     # 900 -> 30.0 s

TIMELINE = os.path.join(ROOT, "synced_timeline.json")
AUDIO = os.path.join(ROOT, "..", "clip_01_00-01-25_00-01-55.mp3")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

LYRIC_Y = int(os.environ.get("LYRIC_Y", "450"))

# palette
GOLD = (255, 213, 79, 255)
GOLD_MID = (244, 196, 48, 255)
GOLD_DK = (206, 152, 36, 255)
GOLD_DEEP = (150, 104, 22, 255)
AMBER = (255, 168, 72, 255)
CREAM = (255, 248, 231, 255)
WOOD = (92, 58, 32, 255)
WOOD_DK = (58, 34, 18, 255)
WALL = (196, 140, 84, 255)
ROOF = (150, 74, 50, 255)
WINDOW = (255, 205, 120, 255)
DOOR = (90, 56, 34, 255)
ROOF_FLOOR = (40, 46, 74, 255)
ROOF_BLOCK = (46, 54, 86, 255)
ROOF_EDGE = (58, 66, 102, 255)
PARAPET = (52, 60, 96, 255)
PARAPET_TOP = (66, 76, 118, 255)


# ---------------------------------------------------------------- helpers ----
def lerp3(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def make_sky():
    col = Image.new("RGB", (1, CANVAS_H))
    cpx = col.load()
    for y in range(CANVAS_H):
        t = y / (CANVAS_H - 1)
        if t < 0.55:
            c = lerp3(rv.C_SKY_TOP, rv.C_SKY_MID, t / 0.55)
        else:
            c = lerp3(rv.C_SKY_MID, rv.C_SKY_BOT, (t - 0.55) / 0.45)
        cpx[0, y] = c
    return col.resize((CANVAS_W, CANVAS_H), Image.NEAREST).convert("RGBA")


class Cam:
    """Maps canvas coordinates -> output (screen) coordinates."""

    def __init__(self, z, dx, dy):
        self.z, self.dx, self.dy = z, dx, dy

    def p(self, x, y):
        return ((x - self.dx) / self.z, (y - self.dy) / self.z)

    def s(self, v):
        return v / self.z


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# --------------------------------------------------------------- scenery ----
def add_stars(d, seed, n=70, ymax=None):
    rnd = random.Random(seed)
    ymax = ymax or int(CANVAS_H * 0.60)
    stars = []
    for _ in range(n):
        x = rnd.randint(8, CANVAS_W - 16)
        y = rnd.randint(8, ymax)
        s = rnd.choice([3, 3, 4, 5])
        d.rectangle([x, y, x + s, y + s], fill=(220, 235, 255, 255))
        stars.append((x, y, s, rnd.random() * 6.28))
    return stars


def add_moon(d, cx, cy, s, glow_layer):
    for r, a in ((s * 3.2, 26), (s * 2.2, 40), (s * 1.5, 60)):
        gd = ImageDraw.Draw(glow_layer)
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(236, 226, 196, a))
    cell = s * 2 // 3
    for gx in range(3):
        for gy in range(3):
            if (gx, gy) in ((0, 2), (2, 0)):
                continue
            x = cx - s + gx * cell
            y = cy - s + gy * cell
            d.rectangle([x, y, x + cell - 2, y + cell - 2], fill=(236, 226, 196, 255))


def add_hills(d, variant):
    cw, ch = CANVAS_W, CANVAS_H
    pts = [(0, ch)]
    for i in range(0, cw + 1, 60):
        hh = ch - 560 + int(70 * math.sin(i * 0.004 + variant)) + int(40 * math.sin(i * 0.011 + variant * 2))
        pts.append((i, hh))
    pts += [(cw, ch)]
    d.polygon(pts, fill=(18, 56, 52, 255))

    pts = [(0, ch)]
    for i in range(0, cw + 1, 48):
        hh = ch - 360 + int(50 * math.sin(i * 0.006 + 0.4 + variant)) + int(24 * math.sin(i * 0.017 + 2))
        hh = (hh // 48) * 48
        pts.append((i, hh))
    pts += [(cw, ch)]
    d.polygon(pts, fill=(14, 42, 40, 255))
    for i in range(0, cw, 48):
        hh = ch - 360 + int(50 * math.sin(i * 0.006 + 0.4 + variant)) + int(24 * math.sin(i * 0.017 + 2))
        hh = (hh // 48) * 48
        d.rectangle([i, hh, i + 44, hh + 16], fill=(36, 110, 64, 255))
        d.rectangle([i, hh + 16, i + 44, hh + 30], fill=(24, 78, 48, 255))


def add_house(d, x, base_y, w, h):
    d.rectangle([x, base_y - h, x + w, base_y], fill=WALL)
    rh = max(10, w // 3)
    for i in range(rh):
        inset = int((1 - i / rh) * (w * 0.18))
        d.rectangle([x - inset, base_y - h - i - 1, x + w + inset, base_y - h - i], fill=ROOF)
    wx, wy = x + w // 5, base_y - h + h // 3
    d.rectangle([wx, wy, wx + w // 4, wy + h // 4], fill=WINDOW)
    d.rectangle([x + w // 2, base_y - h // 2, x + w // 2 + w // 5, base_y], fill=DOOR)


def add_roof_floor(d, top_y, with_parapet=True):
    cw, ch = CANVAS_W, CANVAS_H
    if with_parapet:
        d.rectangle([0, top_y - 74, cw, top_y], fill=PARAPET)
        for xx in range(0, cw, 64):
            d.rectangle([xx, top_y - 74, xx + 56, top_y - 58], fill=PARAPET_TOP)
    d.rectangle([0, top_y, cw, ch], fill=ROOF_FLOOR)
    yy = top_y
    row = 0
    while yy < ch:
        off = 32 if row % 2 else 0
        for xx in range(-64, cw, 64):
            d.rectangle([xx + off, yy, xx + off + 60, yy + 44], fill=ROOF_BLOCK)
            d.line([(xx + off, yy), (xx + off + 60, yy)], fill=ROOF_EDGE)
        yy += 48
        row += 1


def add_string_lights(d, x0, y0, x1, y1, sag, n=18):
    pts = []
    for i in range(n + 1):
        u = i / n
        x = x0 + (x1 - x0) * u
        y = y0 + (y1 - y0) * u + sag * math.sin(math.pi * u)
        pts.append((x, y))
    d.line(pts, fill=(70, 50, 30, 255), width=3)
    for j, (x, y) in enumerate(pts):
        col = (255, 190, 70, 255) if j % 2 == 0 else (255, 120, 60, 255)
        d.rectangle([x - 5, y, x + 5, y + 14], fill=col)


def add_branch(d):
    """Thick voxel tree branch entering from the left."""
    x, y = 0, 640
    while x < 780:
        wob = int(26 * math.sin(x * 0.006))
        d.rectangle([x, y + wob, x + 42, y + wob + 30], fill=WOOD)
        d.rectangle([x, y + wob, x + 42, y + wob + 8], fill=WOOD_DK)
        x += 40
    d.rectangle([640, 660, 664, 800], fill=WOOD)          # twig holding cage


# ---------------------------------------------------------------- props -----
def draw_cage(d, x, y, s, open_door=False, glow_alpha=55, bird=True, flap=False):
    """Golden voxel birdcage at output coords (x, y) with output scale s."""
    gd = d
    for r, a in ((s * 1.6, int(glow_alpha * 0.5)), (s * 1.1, int(glow_alpha * 0.8)), (s * 0.7, glow_alpha)):
        gd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 196, 96, a))
    # hook + chain
    gd.line([(x, y - s * 1.9), (x, y - s * 1.35)], fill=GOLD_DEEP, width=max(2, int(s * 0.07)))
    # stepped dome
    rows = 5
    for i in range(rows):
        wdt = s * (0.5 + i * 0.16)
        gd.rectangle([x - wdt / 2, y - s * 1.35 + i * s * 0.14, x + wdt / 2, y - s * 1.35 + (i + 1) * s * 0.14 + 1],
                     fill=GOLD_DK if i % 2 else GOLD)
    top, bot = y - s * 0.62, y + s * 0.78
    n = 7
    for i in range(n):
        bx = x - s * 0.62 + i * (s * 1.24 / (n - 1))
        gd.rectangle([bx - s * 0.04, top, bx + s * 0.04, bot], fill=GOLD if i % 2 else GOLD_MID)
    gd.rectangle([x - s * 0.7, top - s * 0.07, x + s * 0.7, top + s * 0.05], fill=GOLD_DK)
    gd.rectangle([x - s * 0.76, bot - s * 0.03, x + s * 0.76, bot + s * 0.16], fill=GOLD_DK)
    gd.rectangle([x - s * 0.76, bot + s * 0.13, x + s * 0.76, bot + s * 0.24], fill=GOLD_DEEP)
    if open_door:
        gd.rectangle([x + s * 0.7, top + s * 0.1, x + s * 1.35, bot - s * 0.05], outline=GOLD, width=max(2, int(s * 0.06)))
        for i in range(3):
            bx = x + s * 0.78 + i * s * 0.26
            gd.rectangle([bx, top + s * 0.14, bx + s * 0.05, bot - s * 0.08], fill=GOLD_MID)
    if bird:
        draw_bird(d, x, y + s * 0.12, s * 0.42, flap)


def draw_bird(d, x, y, s, flap=False):
    d.rectangle([x - s * 0.5, y - s * 0.3, x + s * 0.45, y + s * 0.3], fill=(255, 200, 60, 255))
    d.rectangle([x + s * 0.4, y - s * 0.55, x + s * 0.9, y + s * 0.05], fill=(255, 214, 90, 255))
    d.rectangle([x + s * 0.88, y - s * 0.3, x + s * 1.18, y - s * 0.08], fill=(255, 140, 40, 255))
    d.rectangle([x + s * 0.6, y - s * 0.36, x + s * 0.74, y - s * 0.22], fill=(40, 26, 10, 255))
    d.rectangle([x - s * 0.95, y - s * 0.22, x - s * 0.45, y + s * 0.24], fill=(230, 170, 40, 255))
    if flap:  # wings up
        d.rectangle([x - s * 0.22, y - s * 0.95, x + s * 0.26, y - s * 0.25], fill=(255, 190, 60, 255))
        d.rectangle([x - s * 0.1, y - s * 1.4, x + s * 0.16, y - s * 0.9], fill=(255, 205, 90, 255))
    else:     # wings down
        d.rectangle([x - s * 0.22, y + s * 0.2, x + s * 0.26, y + s * 0.85], fill=(255, 190, 60, 255))
        d.rectangle([x - s * 0.1, y + s * 0.8, x + s * 0.16, y + s * 1.3], fill=(255, 205, 90, 255))


def draw_lantern_k(d, x, y, t, k, phase=0.0):
    bob = math.sin(t * 2.2 + phase) * 8 * k
    yy = y + bob
    for r, a in ((46, 26), (30, 44), (16, 70)):
        rr = r * k
        d.ellipse([x - rr, yy - rr, x + rr, yy + rr], fill=(255, 190, 90, a))
    d.rectangle([x - 14 * k, yy - 22 * k, x + 14 * k, yy - 12 * k], fill=(60, 40, 24, 230))
    d.rectangle([x - 12 * k, yy - 12 * k, x + 12 * k, yy + 16 * k], fill=(255, 168, 72, 240))
    d.rectangle([x - 6 * k, yy - 6 * k, x + 6 * k, yy + 10 * k], fill=(255, 226, 140, 255))
    d.rectangle([x - 12 * k, yy + 16 * k, x + 12 * k, yy + 22 * k], fill=(60, 40, 24, 230))
    d.line([(x, yy - 22 * k), (x, yy - 40 * k)], fill=(60, 40, 24, 200), width=max(2, int(3 * k)))


def draw_sky_lantern(d, x, y, s, alpha=230):
    d.ellipse([x - s * 1.7, y - s * 1.7, x + s * 1.7, y + s * 1.7], fill=(255, 190, 110, int(alpha * 0.28)))
    d.rectangle([x - s * 0.55, y - s * 0.9, x + s * 0.55, y + s * 0.75], fill=(255, 176, 92, alpha))
    d.rectangle([x - s * 0.4, y - s * 1.15, x + s * 0.4, y - s * 0.85], fill=(255, 200, 120, alpha))
    d.rectangle([x - s * 0.3, y + s * 0.35, x + s * 0.3, y + s * 0.75], fill=(255, 232, 160, min(255, alpha + 25)))


def draw_firefly(d, x, y, s, alpha=200):
    d.ellipse([x - s * 2.6, y - s * 2.6, x + s * 2.6, y + s * 2.6], fill=(255, 230, 140, int(alpha * 0.35)))
    d.rectangle([x - s, y - s, x + s, y + s], fill=(255, 244, 190, alpha))


# ------------------------------------------------------- static overlays ----
def make_vignette(strength=95):
    small = (135, 240)
    mask = Image.new("L", small, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([4, 4, small[0] - 4, small[1] - 4], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(16))
    alpha = mask.point(lambda v: int(strength * (1 - v / 255)))
    vig = Image.new("RGBA", (W, H), (4, 3, 12, 255))
    vig.putalpha(alpha.resize((W, H), Image.BILINEAR))
    return vig


def make_scrim(lyric_y, band_half=310, strength=135):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    top, bot = lyric_y - band_half, lyric_y + band_half
    for y in range(max(0, top - band_half), min(H, bot + band_half + 1)):
        if y < top:
            a = int(strength * (y - (top - band_half)) / band_half)
        elif y <= bot:
            a = strength
        else:
            a = int(strength * (1 - (y - bot) / band_half))
        if a > 0:
            d.line([(0, y), (W, y)], fill=(8, 6, 18, a))
    return img


# ------------------------------------------------------------- shots --------
def build_base(variant, moon_pos, moon_size, houses=(), roof_top=None, branch=False,
               girl=None, boy=None, table_cage=None, string_lights=None):
    """Static opaque canvas + glow layer, composited once per shot."""
    base = make_sky()
    glow = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    stars = add_stars(d, seed=11 + variant)
    add_moon(d, moon_pos[0], moon_pos[1], moon_size, glow)
    add_hills(d, variant * 0.7)
    for hx, hw, hh in houses:
        add_house(d, hx, CANVAS_H - 330, hw, hh)
    if roof_top is not None:
        add_roof_floor(d, roof_top)
    if branch:
        add_branch(d)
    if string_lights:
        add_string_lights(d, *string_lights)
    # static glow (moon halo, windows) is already in glow layer
    out = Image.alpha_composite(base, glow)
    return out, stars


class Shot:
    """One 6s shot: static canvas + per-frame animation + camera move."""

    def __init__(self, k):
        self.k = k
        self.t0 = k * SHOT_FRAMES / FPS
        self._build()

    # -- camera: returns z (<=1), dx, dy in canvas space -------------------
    def cam_at(self, t):
        u = clamp((t - self.t0) / SHOT_DUR, 0, 1)
        if self.k == 0:      # push-in toward cage+girl
            z = 1.0 - 0.08 * u
            cx, cy = 648, 1344
        elif self.k == 1:    # tilt up following the freed bird
            z = 1.0
            cx, cy = 648, 1344 - 344 * u
        elif self.k == 2:    # gentle push-in + pan across terrace
            z = 1.0 - 0.04 * u
            cx, cy = 600 + 100 * u, 1344
        elif self.k == 3:    # push-in on the close two-shot
            z = 1.0 - 0.10 * u
            cx, cy = 648, 1500
        else:                # pull-back for the finale
            z = 0.90 + 0.10 * u
            cx, cy = 648, 1250
        dx = clamp(cx - z * W / 2, 0, CANVAS_W - z * W)
        dy = clamp(cy - z * H / 2, 0, CANVAS_H - z * H)
        return z, dx, dy

    def _build(self):
        k = self.k
        self.bird_home = None
        self.bird_path = False
        self.cage = None
        self.cage_bird = True
        if k == 0:
            self.base, self.stars = build_base(
                1, (1010, 430), 34, houses=((120, 150, 150), (980, 170, 170), (560, 130, 120)),
                branch=True, girl=(648, 2150, 1.25))
            self.girl = (648, 2150, 1.25)
            self.boy = None
            self.lanterns = [(250, 1330), (1050, 1390), (420, 1760), (880, 1810)]
            self.sky_lanterns = [(200, 1500, 26, 15), (1120, 1700, 22, 13), (760, 1900, 30, 16)]
            self.fireflies = [(300, 1500, 0.0), (900, 1600, 1.7), (640, 1950, 3.4), (480, 1450, 5.0)]
            self.cage = (648, 980, 150)          # x, y, s (canvas)
            self.cage_open = False
            self.cage_sway = True
            self.bird_home = None
        elif k == 1:
            self.base, self.stars = build_base(
                2, (900, 520), 40, houses=((150, 150, 140), (1080, 160, 150)),
                roof_top=2120, branch=False)
            self.girl = (830, 2140, 1.2)
            self.boy = (470, 2140, 1.2)
            self.lanterns = [(190, 1560), (1110, 1620)]
            self.sky_lanterns = [(300, 1800, 30, 15), (980, 1950, 26, 13), (640, 2050, 34, 17)]
            self.fireflies = [(420, 1750, 0.8), (860, 1820, 2.4)]
            self.cage = (430, 860, 130)
            self.cage_open = True
            self.cage_sway = True
            self.cage_bird = False   # the bird has flown away
            self.bird_path = True
        elif k == 2:
            self.base, self.stars = build_base(
                3, (1040, 400), 26, houses=((100, 140, 130), (1140, 150, 140)),
                roof_top=2060,
                string_lights=(40, 560, 1256, 520, 130, 20))
            self.girl = (860, 2160, 1.35)
            self.boy = (440, 2160, 1.35)
            self.lanterns = [(210, 1420), (1090, 1480)]
            self.sky_lanterns = [(520, 1750, 24, 13), (1180, 1900, 28, 15)]
            self.fireflies = [(330, 1600, 1.1), (960, 1680, 2.9), (648, 1880, 4.6)]
            self.cage = (648, 1930, 120)         # on a low table
            self.cage_open = False
            self.cage_sway = False
            self.bird_home = (648, 1930 - 150, 1)  # perched on top of cage
        elif k == 3:
            self.base, self.stars = build_base(
                4, (1120, 340), 22, houses=(), roof_top=None)
            # big soft bokeh in the static glow layer
            glow = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            rnd = random.Random(7)
            for _ in range(14):
                bx, by = rnd.randint(40, CANVAS_W - 80), rnd.randint(60, CANVAS_H - 120)
                br = rnd.randint(26, 70)
                gd.ellipse([bx - br, by - br, bx + br, by + br], fill=(255, 196, 110, rnd.randint(22, 55)))
            self.base = Image.alpha_composite(self.base, glow)
            self.girl = (1010, 2500, 3.0)
            self.boy = (290, 2500, 3.0)
            self.lanterns = [(150, 980), (1150, 1060)]
            self.sky_lanterns = []
            self.fireflies = [(380, 1250, 0.4), (760, 1150, 2.2), (560, 1450, 3.9),
                              (900, 1380, 5.5), (300, 1600, 1.3), (840, 1650, 4.7)]
            self.cage = (648, 1720, 200)
            self.cage_open = False
            self.cage_sway = False
            self.bird_home = (648, 1720 - 260, 1)
        else:
            self.base, self.stars = build_base(
                5, (648, 560), 62, houses=((140, 150, 130), (1080, 160, 140)),
                roof_top=2160)
            self.girl = (790, 2180, 1.15)
            self.boy = (510, 2180, 1.15)
            self.lanterns = [(210, 1560), (1090, 1620)]
            self.sky_lanterns = [(430, 2050, 34, 16), (880, 2120, 30, 15), (300, 2200, 26, 13),
                                 (1150, 2150, 36, 17), (640, 2260, 28, 14)]
            self.fireflies = [(360, 1850, 0.9), (930, 1900, 2.7)]
            self.cage = None
            self.cage_open = False
            self.cage_sway = False
            self.bird_path = True

    # -- per-frame ----------------------------------------------------------
    def frame(self, t):
        z, dx, dy = self.cam_at(t)
        cam = Cam(z, dx, dy)
        img = self.base.transform((W, H), Image.AFFINE, (z, 0, dx, 0, z, dy), Image.BICUBIC)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        tl = t - self.t0
        flap = int(t * 5.5) % 2 == 0

        # twinkling stars (extra brightness)
        for (sx, sy, ss, ph) in self.stars:
            a = int(110 + 100 * (0.5 + 0.5 * math.sin(t * 2.0 + ph)))
            ox, oy = cam.p(sx, sy)
            k = cam.s(ss)
            d.rectangle([ox, oy, ox + k, oy + k], fill=(225, 240, 255, a))

        # lanterns (bobbing)
        for i, (lx, ly) in enumerate(self.lanterns):
            ox, oy = cam.p(lx, ly)
            draw_lantern_k(d, ox, oy, t, cam.s(1.0), phase=i * 1.7)

        # sky lanterns (rising)
        for (sx, sy0, spd, ss) in self.sky_lanterns:
            yy = sy0 - ((tl * spd) % 1000)
            if yy < 120:
                continue
            ox, oy = cam.p(sx, yy)
            a = 230 if yy > 300 else int(230 * (yy - 120) / 180)
            draw_sky_lantern(d, ox, oy, cam.s(ss), alpha=max(60, a))

        # fireflies
        for (fx, fy, ph) in self.fireflies:
            wx = fx + 34 * math.sin(t * 0.8 + ph)
            wy = fy + 22 * math.cos(t * 0.62 + ph * 1.3)
            ox, oy = cam.p(wx, wy)
            draw_firefly(d, ox, oy, cam.s(3.5), alpha=int(140 + 90 * (0.5 + 0.5 * math.sin(t * 3 + ph))))

        # cage (+ sway) and bird
        if self.cage:
            cx, cy, cs = self.cage
            sway = (math.sin(t * 0.9) * 12 if self.cage_sway else 0)
            ox, oy = cam.p(cx + sway, cy)
            glow_pulse = int(48 + 16 * math.sin(t * 2.0))
            draw_cage(d, ox, oy, cam.s(cs), open_door=self.cage_open,
                      glow_alpha=glow_pulse, bird=(self.cage_bird and self.bird_home is None), flap=flap)

        # perched bird (shot 3/4): hops and flaps on the cage top
        if self.bird_home and self.cage:
            bx, by, _ = self.bird_home
            hop = abs(math.sin(t * 2.4)) * 10
            ox, oy = cam.p(bx + sway * 0.6 if self.cage_sway else bx, by - hop)
            draw_bird(d, ox, oy, cam.s(46), flap=flap)

        # flying bird (shots 2 and 5)
        if getattr(self, "bird_path", False):
            if self.k == 1:
                u = clamp((tl - 0.3) / 5.2, 0, 1)
                bx = 430 + 760 * u
                by = 900 - 560 * u + 70 * math.sin(math.pi * u)
                bs = 52
            else:
                u = clamp((tl - 0.2) / 5.4, 0, 1)
                bx = 648 + 240 * u + 40 * math.sin(2 * math.pi * u)
                by = 1500 - 1020 * u
                bs = 58
            ox, oy = cam.p(bx, by)
            draw_bird(d, ox, oy, cam.s(bs), flap=flap)

        # characters (gentle bob)
        bob = int(5 * math.sin(t * 1.6))
        if self.boy:
            bx, by, bs = self.boy
            ox, oy = cam.p(bx, by + bob)
            rv.draw_boy(d, ox, oy, scale=cam.s(bs))
        if self.girl:
            gx, gy, gs = self.girl
            ox, oy = cam.p(gx, gy - bob)
            rv.draw_girl(d, ox, oy, scale=cam.s(gs))

        return Image.alpha_composite(img, ov)


# ------------------------------------------------------------- main ---------
def make_layers(phrases, font_path, is_hindi):
    layers = {}
    for p in phrases:
        text = rv.HINDI_TEXTS.get(p["id"], p["text"]) if is_hindi else p["text"]
        layers[p["id"]] = rv.render_phrase_layer_fast(text, font_path, is_hindi=is_hindi)
    return layers


def render(mode="hinglish", out_path=None, smoke=False):
    out_path = out_path or os.path.join(HERE, f"ai_reel_v2_{mode}.mp4")
    is_hindi = (mode == "hindi")
    font_path = rv.resolve_font(hindi=is_hindi)

    with open(TIMELINE, "r", encoding="utf-8") as f:
        phrases = json.load(f)["phrases"]

    print(f"[v2] mode={mode} font={os.path.basename(font_path)} lyric_y={LYRIC_Y}")
    shots = [Shot(k) for k in range(N_SHOTS)]

    if smoke:
        out_dir = os.path.join(HERE, "smoke")
        os.makedirs(out_dir, exist_ok=True)
        for k, sh in enumerate(shots):
            img = sh.frame(sh.t0 + 3.0)
            ov = Image.alpha_composite(img, make_scrim(LYRIC_Y))
            p = phrases[min(len(phrases) - 1, k * 3 + 1)]
            layer = make_layers(phrases, font_path, is_hindi)[p["id"]]
            ov.alpha_composite(layer, ((W - layer.width) // 2, LYRIC_Y - layer.height // 2))
            ov.convert("RGB").save(os.path.join(out_dir, f"shot_{k + 1}.png"))
        print("[v2] smoke frames written to", out_dir)
        return

    layers = make_layers(phrases, font_path, is_hindi)
    static_ov = Image.alpha_composite(make_vignette(), make_scrim(LYRIC_Y))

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

    g = 0
    prev_tail = None
    try:
        for k, sh in enumerate(shots):
            tail = []
            for idx in range(SHOT_FRAMES):
                t = sh.t0 + idx / FPS
                base = sh.frame(t)
                raw = base.convert("RGB").tobytes()
                if k > 0 and idx < XFADE_FRAMES and prev_tail is not None:
                    w = (idx + 0.5) / XFADE_FRAMES
                    raw = asm.blend_frames(prev_tail[idx], raw, w).tobytes()
                if idx >= SHOT_FRAMES - XFADE_FRAMES and k < N_SHOTS - 1:
                    tail.append(raw)

                frame = Image.frombytes("RGB", (W, H), raw).convert("RGBA")
                frame = Image.alpha_composite(frame, static_ov)

                t = g / FPS
                for p in phrases:
                    if p["start_sec"] <= t <= p["end_sec"]:
                        vis, scale, alpha, dy = rv.phrase_anim_state(t, p["start_sec"], p["end_sec"])
                        if vis and alpha > 0.01:
                            layer = layers[p["id"]]
                            if scale != 1.0:
                                nw = max(1, int(layer.width * scale))
                                nh = max(1, int(layer.height * scale))
                                layer = layer.resize((nw, nh), Image.LANCZOS)
                            if alpha < 0.999:
                                layer = layer.copy()
                                layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
                            x = (W - layer.width) // 2
                            y = LYRIC_Y - layer.height // 2 + dy
                            if x >= 0 and y >= 0:
                                frame.alpha_composite(layer, (x, y))
                        break

                if g < 12:
                    frame = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), frame, g / 12.0)
                elif g >= TOTAL_FRAMES - 15:
                    frame = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), frame,
                                        (TOTAL_FRAMES - 1 - g) / 15.0)

                enc.stdin.write(frame.convert("RGB").tobytes())
                g += 1
                if g % 90 == 0:
                    print(f"  [v2] frame {g}/{TOTAL_FRAMES} (shot {k + 1})")
            prev_tail = tail if k < N_SHOTS - 1 else None
    finally:
        try:
            enc.stdin.close()
        except Exception:
            pass
        rc = enc.wait()

    print("[v2] ffmpeg exit:", rc)
    if rc != 0:
        raise RuntimeError("ffmpeg encode failed")
    print("[v2] WROTE:", out_path)
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["hinglish", "hindi"], default="hinglish")
    ap.add_argument("--out", default=None)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    render(args.mode, args.out, args.smoke)
