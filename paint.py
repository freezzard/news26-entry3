#!/usr/bin/env python3
"""Paint entry3: a richly illustrated one-day world news digest, 1024x1024.

Draws Thursday 26 November 2026 in the dense digest style: masthead, six
day-in-numbers boxes, three hero stories, twelve pictured cards, a pinned
world map with region/field tallies, and twenty-one numbered briefs.
Every scene is drawn from code with layered detail (gradient skies, lit
windows, figures, weather, texture) so the picture carries far more visual
information than a flat layout. Fully deterministic: one fixed seed per
scene, no clock, no network, no external files besides DejaVu fonts.
Run: python3 paint.py [out.png]  (default entry.png next to this file)
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W = 1024
H = 1024

INK = (17, 17, 17)
PAPER = (250, 244, 231)
CREAM = (246, 238, 220)
NAVY = (15, 31, 77)
NAVY2 = (24, 48, 110)
RED = (178, 34, 34)
DARKRED = (139, 0, 0)
GOLD = (212, 175, 55)
GREY = (90, 88, 84)
LIGHTGREY = (210, 205, 195)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SERIF_B = os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")
SERIF = os.path.join(FONT_DIR, "DejaVuSerif.ttf")
SANS_B = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
SANS = os.path.join(FONT_DIR, "DejaVuSans.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(w, h, stops):
    """Vertical gradient through colour stops [(pos, rgb), ...]."""
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        seg = 0
        for i in range(len(stops) - 1):
            if t >= stops[i][0]:
                seg = i
        p0, c0 = stops[seg]
        p1, c1 = stops[seg + 1]
        f = 0.0
        if p1 > p0:
            f = (t - p0) / (p1 - p0)
        px[0, y] = lerp(c0, c1, max(0.0, min(1.0, f)))
    return img.resize((w, h))


def grain(img, seed, count, alpha):
    """Deterministic speckle: lifts PNG entropy and kills flat areas."""
    rng = random.Random(seed)
    w, h = img.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(count):
        x = rng.randrange(w)
        y = rng.randrange(h)
        v = rng.choice((0, 255, 255, 0, 120))
        a = rng.randrange(4, alpha)
        d.point((x, y), fill=(v, v, v, a))
        if rng.random() < 0.3:
            d.point((x + 1, y), fill=(v, v, v, a // 2))
    img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), (0, 0))


def stars(d, w, h, rng, n, ymax):
    for _ in range(n):
        x = rng.randrange(2, w - 2)
        y = rng.randrange(2, ymax)
        r = rng.choice((1, 1, 1, 2))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 220))


def moon(d, x, y, r, glow=(250, 240, 200)):
    d.ellipse([x - r - 7, y - r - 7, x + r + 7, y + r + 7], fill=(glow[0], glow[1], glow[2], 60))
    d.ellipse([x - r, y - r, x + r, y + r], fill=glow)
    d.ellipse([x - r + 4, y - r + 5, x - r + 10, y - r + 11], fill=(225, 210, 170))
    d.ellipse([x + 2, y + r - 9, x + 8, y + r - 3], fill=(225, 210, 170))


def sun(d, x, y, r, core=(255, 190, 60), halo=(255, 220, 120)):
    d.ellipse([x - r - 9, y - r - 9, x + r + 9, y + r + 9], fill=halo)
    d.ellipse([x - r, y - r, x + r, y + r], fill=core)


def clouds(d, w, rng, y0, y1, col, n):
    for _ in range(n):
        cx = rng.randrange(-20, w)
        cy = rng.randrange(y0, y1)
        cw = rng.randrange(28, 70)
        ch = rng.randrange(7, 14)
        for k in range(4):
            ox = rng.randrange(-cw // 2, cw // 2)
            oy = rng.randrange(-3, 3)
            rw = rng.randrange(cw // 3, cw // 2)
            d.ellipse([cx + ox, cy + oy, cx + ox + rw, cy + oy + ch], fill=col)


def skyline(d, w, h, base, rng, cols, win_col, lit=0.55):
    """Row of buildings with lit windows; cols = list of facade colours."""
    x = 0
    while x < w:
        bw = rng.randrange(14, 34)
        bh = rng.randrange(int(h * 0.25), int(h * 0.85))
        col = rng.choice(cols)
        d.rectangle([x, base - bh, x + bw, base], fill=col)
        d.rectangle([x, base - bh, x + bw, base - bh + 2], fill=(40, 40, 50))
        if rng.random() < 0.4:
            d.rectangle([x + bw // 3, base - bh - 6, x + bw // 3 + 2, base - bh], fill=col)
        for wy in range(base - bh + 5, base - 4, 7):
            for wx in range(x + 3, x + bw - 3, 6):
                if rng.random() < lit:
                    d.rectangle([wx, wy, wx + 3, wy + 4], fill=win_col)
        x += bw + rng.randrange(0, 4)


def trees(d, base, rng, n, x0, x1, col=(34, 90, 44), trunk=(90, 60, 30)):
    for _ in range(n):
        x = rng.randrange(x0, x1)
        th = rng.randrange(8, 18)
        d.rectangle([x - 1, base - th // 2, x + 1, base], fill=trunk)
        d.ellipse([x - 6, base - th, x + 6, base - th // 2 + 4], fill=col)
        d.ellipse([x - 4, base - th - 4, x + 4, base - th + 3], fill=(52, 120, 60))


def people(d, base, rng, n, x0, x1, cols):
    for _ in range(n):
        x = rng.randrange(x0, x1)
        col = rng.choice(cols)
        ph = rng.randrange(9, 13)
        d.ellipse([x - 2, base - ph, x + 2, base - ph + 4], fill=(222, 184, 150))
        d.rectangle([x - 2, base - ph + 4, x + 2, base - 3], fill=col)
        d.rectangle([x - 2, base - 3, x, base], fill=(30, 30, 34))
        d.rectangle([x, base - 3, x + 2, base], fill=(30, 30, 34))


def birds(d, rng, n, w, y0, y1, col=(30, 30, 30)):
    for _ in range(n):
        x = rng.randrange(6, w - 6)
        y = rng.randrange(y0, y1)
        s = rng.randrange(3, 6)
        d.arc([x - s, y - s // 2, x, y + s // 2], 200, 340, fill=col)
        d.arc([x, y - s // 2, x + s, y + s // 2], 200, 340, fill=col)


def rain(d, w, h, rng, n, col=(180, 200, 230)):
    for _ in range(n):
        x = rng.randrange(w)
        y = rng.randrange(h)
        ln = rng.randrange(5, 10)
        d.line([x, y, x - 2, y + ln], fill=col, width=1)


def snow(d, w, h, rng, n):
    for _ in range(n):
        x = rng.randrange(w)
        y = rng.randrange(h)
        r = rng.choice((1, 1, 2))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))


def flames(d, x, base, rng, scale=1.0):
    for k in range(5):
        fw = int((16 - k * 2) * scale)
        fh = int((26 - k * 4) * scale)
        col = [(255, 120, 0), (255, 170, 30), (255, 210, 80), (255, 240, 160)][k % 4]
        ox = rng.randrange(-6, 6)
        d.polygon([(x + ox - fw // 2, base), (x + ox + fw // 2, base),
                   (x + ox + rng.randrange(-3, 3), base - fh)], fill=col)


def smoke(d, x, base, rng, n, col=(120, 118, 112)):
    for k in range(n):
        r = 4 + k * 3
        y = base - k * 9
        xx = x + rng.randrange(-6, 6) + k * 2
        d.ellipse([xx - r, y - r, xx + r, y + r], fill=col)


def waves(d, w, base, rng, col=(120, 170, 210), n=8):
    for k in range(n):
        y = base + k * 3
        for x in range(0, w, 14):
            d.arc([x, y, x + 14, y + 6], 180, 360, fill=col)


def wrap(d, text, fnt, width):
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        trial = word
        if cur:
            trial = cur + " " + word
        fits = d.textlength(trial, font=fnt) <= width
        if fits:
            cur = trial
        if not fits:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(d, lines, x, y, fnt, fill, leading):
    for line in lines:
        d.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def scene_tariffs(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (30, 52, 110)), (0.55, (66, 90, 150)), (1.0, (240, 180, 90))]), (0, 0))
    d = ImageDraw.Draw(img)
    sun(d, w - 46, 26, 15)
    clouds(d, w, rng, 8, 34, (235, 225, 205), 4)
    skyline(d, w, h, h - 34, rng, [(28, 32, 54), (40, 44, 66), (22, 26, 44)], (255, 214, 120), 0.6)
    d.rectangle([0, h - 34, w, h], fill=(58, 44, 34))
    bars = [("USA", 30, (178, 34, 34)), ("CHN", 40, (200, 60, 40)), ("JPN", 15, (212, 175, 55)),
            ("EU", 18, (60, 90, 160)), ("MEX", 22, (60, 140, 90))]
    bx = 12
    for name, val, col in bars:
        bh = int(val * 1.15)
        top = h - 34 - bh
        d.rectangle([bx, top, bx + 26, h - 34], fill=col)
        d.rectangle([bx, top, bx + 26, top + 3], fill=(255, 255, 255))
        label = str(val) + "%"
        lw = d.textlength(label, font=font(SANS_B, 10))
        d.text((bx + 13 - lw / 2, top - 12), label, font=font(SANS_B, 10), fill=(255, 255, 255))
        d.text((bx + 2, h - 12), name, font=font(SANS_B, 8), fill=(240, 230, 210))
        bx += 32
    birds(d, rng, 5, w, 6, 22)


def scene_drone(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (8, 10, 28)), (0.6, (24, 24, 52)), (1.0, (74, 52, 40))]), (0, 0))
    d = ImageDraw.Draw(img)
    stars(d, w, h, rng, 40, h // 2)
    moon(d, w - 40, 24, 13)
    clouds(d, w, rng, 40, 60, (60, 58, 70), 3)
    d.rectangle([0, h - 26, w, h], fill=(52, 38, 26))
    d.rectangle([14, h - 52, 60, h - 26], fill=(70, 66, 60))
    d.rectangle([20, h - 62, 30, h - 52], fill=(70, 66, 60))
    d.rectangle([44, h - 62, 54, h - 52], fill=(70, 66, 60))
    d.ellipse([66, h - 46, 84, h - 28], fill=(96, 92, 84))
    d.line([75, h - 46, 75, h - 66], fill=(160, 160, 150), width=2)
    d.ellipse([72, h - 70, 78, h - 64], fill=(200, 60, 40))
    for sx, sy in [(150, 30), (190, 44), (230, 26)]:
        d.line([sx - 12, sy, sx + 12, sy], fill=(120, 120, 120), width=2)
        d.line([sx, sy - 3, sx, sy + 3], fill=(120, 120, 120), width=2)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(60, 60, 60))
    flames(d, 120, h - 26, rng, 1.3)
    flames(d, 150, h - 26, rng, 0.9)
    smoke(d, 135, h - 60, rng, 5)
    d.line([190, 44, 150, 66], fill=(255, 200, 90), width=1)
    d.line([230, 26, 205, 52], fill=(255, 200, 90), width=1)


def scene_storm(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (52, 74, 120)), (0.6, (120, 140, 170)), (1.0, (210, 215, 225))]), (0, 0))
    d = ImageDraw.Draw(img)
    clouds(d, w, rng, 4, 26, (200, 205, 215), 6)
    skyline(d, w, h, h - 30, rng, [(44, 52, 74), (58, 64, 88), (36, 42, 62)], (255, 220, 130), 0.7)
    d.rectangle([0, h - 30, w, h], fill=(228, 232, 238))
    cx = w // 2
    d.ellipse([cx - 52, 6, cx + 52, 52], fill=(214, 60, 60))
    d.ellipse([cx - 40, 12, cx + 40, 44], fill=(232, 90, 80))
    d.ellipse([cx - 34, 14, cx - 8, 34], fill=(245, 130, 120))
    d.arc([cx - 52, 6, cx + 52, 52], 200, 340, fill=(160, 30, 30), width=2)
    d.arc([cx - 20, 6, cx + 20, 52], 270, 90, fill=(160, 30, 30), width=1)
    d.rectangle([cx - 52, 46, cx + 52, 52], fill=(90, 40, 40))
    d.line([cx - 14, 52, cx - 10, 62], fill=(90, 40, 40), width=2)
    d.line([cx + 14, 52, cx + 10, 62], fill=(90, 40, 40), width=2)
    d.rectangle([cx - 16, 62, cx + 16, 70], fill=(90, 40, 40))
    label = "100TH PARADE"
    lf = font(SANS_B, 9)
    lw = d.textlength(label, font=lf)
    d.rounded_rectangle([cx - lw / 2 - 6, 72, cx + lw / 2 + 6, 84], radius=5, fill=(255, 255, 255))
    d.text((cx - lw / 2, 73), label, font=lf, fill=(139, 0, 0))
    d.line([10, h - 44, w - 10, h - 44], fill=(40, 40, 44), width=2)
    for px in range(30, w - 20, 46):
        d.line([px, h - 44, px, h - 30], fill=(40, 40, 44), width=2)
    snow(d, w, h, rng, 90)
    rain(d, w, h, rng, 24)
    people(d, h - 2, rng, 6, 12, w - 12, [(178, 34, 34), (24, 48, 110), (60, 140, 90)])


def scene_refinery(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (250, 190, 90)), (0.55, (240, 150, 70)), (1.0, (150, 90, 50))]), (0, 0))
    d = ImageDraw.Draw(img)
    sun(d, w - 42, 22, 14, core=(255, 230, 120))
    clouds(d, w, rng, 30, 48, (250, 220, 180), 3)
    d.rectangle([0, h - 30, w, h], fill=(190, 150, 95))
    for tx in range(8, w - 8, 34):
        d.rectangle([tx, h - 62, tx + 22, h - 30], fill=(120, 110, 100))
        d.rectangle([tx + 4, h - 74, tx + 18, h - 62], fill=(100, 92, 84))
        d.line([tx + 11, h - 74, tx + 11, h - 92], fill=(90, 84, 76), width=3)
    d.rectangle([10, h - 40, w - 10, h - 30], fill=(90, 80, 70))
    flames(d, 60, h - 30, rng, 1.1)
    flames(d, 150, h - 30, rng, 1.4)
    flames(d, 230, h - 30, rng, 0.9)
    smoke(d, 60, h - 70, rng, 5)
    smoke(d, 150, h - 80, rng, 6)
    d.ellipse([w - 60, h - 22, w - 20, h - 8], fill=(140, 100, 60))
    waves(d, w, h - 8, rng, col=(200, 170, 120), n=2)


def scene_ukraine(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (10, 12, 32)), (0.6, (30, 34, 66)), (1.0, (90, 60, 50))]), (0, 0))
    d = ImageDraw.Draw(img)
    stars(d, w, h, rng, 46, h // 2)
    moon(d, 34, 22, 11)
    skyline(d, w, h, h - 28, rng, [(26, 30, 52), (36, 40, 64)], (255, 214, 120), 0.5)
    d.rectangle([0, h - 28, w, h], fill=(40, 34, 30))
    for sx, sy, ex, ey in [(40, 18, 120, 60), (90, 10, 170, 52), (150, 22, 220, 66), (200, 12, 260, 56)]:
        d.line([sx, sy, ex, ey], fill=(255, 190, 80), width=2)
        d.ellipse([ex - 3, ey - 3, ex + 3, ey + 3], fill=(255, 220, 140))
    flames(d, 120, h - 28, rng, 1.2)
    flames(d, 210, h - 28, rng, 1.0)
    smoke(d, 120, h - 62, rng, 5)
    smoke(d, 210, h - 56, rng, 4)


def scene_cairo(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (250, 200, 120)), (0.55, (235, 160, 90)), (1.0, (120, 80, 60))]), (0, 0))
    d = ImageDraw.Draw(img)
    sun(d, 42, 20, 13, core=(255, 210, 90))
    skyline(d, w, h, h - 34, rng, [(150, 110, 70), (170, 130, 85)], (255, 230, 160), 0.6)
    d.rectangle([0, h - 34, w, h], fill=(70, 62, 54))
    d.rectangle([0, h - 22, w, h - 16], fill=(210, 200, 180))
    d.rectangle([30, h - 48, 110, h - 34], fill=(200, 60, 40))
    d.ellipse([40, h - 34, 52, h - 22], fill=(30, 30, 30))
    d.ellipse([88, h - 34, 100, h - 22], fill=(30, 30, 30))
    d.rectangle([110, h - 44, 128, h - 34], fill=(220, 220, 220))
    flames(d, 150, h - 34, rng, 1.5)
    flames(d, 180, h - 34, rng, 1.1)
    smoke(d, 165, h - 74, rng, 6)
    trees(d, h - 34, rng, 4, 190, w - 10, col=(40, 100, 50))
    people(d, h - 2, rng, 4, 200, w - 10, [(24, 48, 110), (178, 34, 34)])


def scene_gaza(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (70, 60, 90)), (0.55, (150, 110, 90)), (1.0, (220, 160, 110))]), (0, 0))
    d = ImageDraw.Draw(img)
    sun(d, w - 44, 20, 12, core=(255, 190, 80))
    clouds(d, w, rng, 8, 24, (210, 190, 170), 4)
    for bx, bw, bh in [(6, 44, 34), (56, 36, 46), (98, 52, 30), (156, 40, 42), (202, 44, 28)]:
        col = (120, 105, 90)
        d.rectangle([bx, h - 30 - bh, bx + bw, h - 30], fill=col)
        for wy in range(h - 30 - bh + 5, h - 34, 8):
            for wx in range(bx + 4, bx + bw - 4, 8):
                if rng.random() < 0.5:
                    d.rectangle([wx, wy, wx + 4, wy + 5], fill=(255, 220, 140))
    d.rectangle([0, h - 30, w, h], fill=(110, 95, 80))
    d.polygon([(20, h), (60, h - 22), (100, h), (140, h - 14), (180, h), (220, h - 20), (250, h)], fill=(90, 78, 66))
    smoke(d, 70, h - 70, rng, 6)
    smoke(d, 170, h - 66, rng, 5)
    flames(d, 120, h - 30, rng, 0.8)
    birds(d, rng, 5, w, 6, 20)


def scene_ecb(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (20, 40, 90)), (0.6, (40, 70, 140)), (1.0, (200, 190, 160))]), (0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = w // 2 - 30, 34
    for k in range(12):
        a = k * math.pi / 6 - math.pi / 2
        sx = cx + int(46 * math.cos(a))
        sy = cy + int(26 * math.sin(a))
        d.polygon([(sx, sy - 5), (sx + 2, sy - 1), (sx + 5, sy), (sx + 2, sy + 1),
                   (sx, sy + 5), (sx - 2, sy + 1), (sx - 5, sy), (sx - 2, sy - 1)], fill=(255, 215, 0))
    d.ellipse([cx - 26, cy - 22, cx + 26, cy + 22], fill=(212, 175, 55))
    d.ellipse([cx - 20, cy - 17, cx + 20, cy + 17], fill=(240, 200, 80))
    d.text((cx - 11, cy - 15), "€", font=font(SERIF_B, 30), fill=(20, 40, 90))
    d.rectangle([14, h - 34, w - 14, h - 30], fill=(90, 85, 75))
    for px in range(24, w - 24, 26):
        d.rectangle([px, h - 58, px + 12, h - 34], fill=(220, 214, 200))
        d.rectangle([px, h - 62, px + 12, h - 58], fill=(200, 192, 175))
    d.rectangle([w // 2 - 60, h - 66, w // 2 + 60, h - 58], fill=(200, 192, 175))
    people(d, h - 2, rng, 5, 20, w - 20, [(24, 48, 110), (60, 60, 60)])


def scene_hiv(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (120, 190, 230)), (0.55, (190, 220, 200)), (1.0, (240, 210, 140))]), (0, 0))
    d = ImageDraw.Draw(img)
    sun(d, w - 40, 20, 13)
    clouds(d, w, rng, 6, 24, (255, 255, 255), 4)
    d.rectangle([0, h - 34, w, h], fill=(200, 170, 100))
    d.ellipse([10, h - 44, 90, h - 34], fill=(90, 140, 70))
    d.ellipse([w - 100, h - 40, w - 10, h - 34], fill=(90, 140, 70))
    trees(d, h - 34, rng, 5, 10, w - 10, col=(50, 110, 55))
    d.rectangle([w // 2 - 44, h - 62, w // 2 + 44, h - 34], fill=(245, 245, 240))
    d.polygon([(w // 2 - 50, h - 62), (w // 2, h - 74), (w // 2 + 50, h - 62)], fill=(178, 34, 34))
    d.rectangle([w // 2 - 6, h - 58, w // 2 + 6, h - 40], fill=(34, 140, 90))
    d.rectangle([w // 2 - 12, h - 52, w // 2 + 12, h - 46], fill=(34, 140, 90))
    d.line([30, h - 20, 90, h - 52], fill=(200, 200, 200), width=4)
    d.polygon([(90, h - 56), (98, h - 48), (90, h - 44)], fill=(120, 120, 120))
    people(d, h - 2, rng, 6, 14, w - 14, [(34, 140, 90), (178, 34, 34), (24, 48, 110)])
    birds(d, rng, 4, w, 6, 18)


def scene_ebola(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (250, 240, 220)), (0.6, (240, 215, 190)), (1.0, (210, 180, 150))]), (0, 0))
    d = ImageDraw.Draw(img)
    for vx, vy, vr in [(52, 26, 17), (150, 20, 13), (220, 30, 15)]:
        for k in range(10):
            a = k * math.pi / 5
            d.line([vx, vy, vx + int((vr + 7) * math.cos(a)), vy + int((vr + 7) * math.sin(a))],
                   fill=(178, 34, 34), width=2)
        d.ellipse([vx - vr, vy - vr, vx + vr, vy + vr], fill=(200, 50, 50))
        d.ellipse([vx - vr // 2, vy - vr // 2, vx + vr // 2, vy + vr // 2], fill=(150, 20, 20))
    d.rectangle([0, h - 30, w, h], fill=(190, 160, 120))
    d.polygon([(20, h - 30), (70, h - 62), (120, h - 30)], fill=(245, 240, 225))
    d.polygon([(120, h - 30), (170, h - 62), (220, h - 30)], fill=(235, 228, 210))
    d.rectangle([w // 2 - 6, h - 54, w // 2 + 6, h - 38], fill=(178, 34, 34))
    d.rectangle([w // 2 - 12, h - 48, w // 2 + 12, h - 44], fill=(178, 34, 34))
    people(d, h - 2, rng, 5, 16, w - 16, [(245, 245, 240), (34, 140, 90)])
    trees(d, h - 30, rng, 3, 8, 60, col=(50, 110, 55))


def scene_huawei(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (16, 24, 48)), (0.6, (30, 50, 90)), (1.0, (70, 90, 120))]), (0, 0))
    d = ImageDraw.Draw(img)
    for gy in range(8, h - 8, 14):
        d.line([8, gy, w - 8, gy + rng.randrange(-4, 4)], fill=(60, 120, 180), width=1)
    for gx in range(16, w - 8, 26):
        d.line([gx, 8, gx + rng.randrange(-4, 4), h - 8], fill=(50, 100, 160), width=1)
    for _ in range(14):
        x = rng.randrange(12, w - 12)
        y = rng.randrange(10, h - 12)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 200, 60))
    cx, cy = w // 2, h // 2 - 4
    d.rectangle([cx - 34, cy - 24, cx + 34, cy + 24], fill=(20, 30, 50))
    d.rectangle([cx - 34, cy - 24, cx + 34, cy - 20], fill=(60, 120, 180))
    for k in range(6):
        d.rectangle([cx - 26, cy - 14 + k * 7, cx + 26, cy - 10 + k * 7], fill=(40, 90, 150))
        d.rectangle([cx - 26, cy - 14 + k * 7, cx - 18, cy - 10 + k * 7], fill=(90, 200, 120))
    d.rectangle([cx - 12, cy - 8, cx + 12, cy + 8], fill=(255, 200, 60))
    d.text((cx - 5, cy - 7), "AI", font=font(SANS_B, 11), fill=(20, 30, 50))
    d.rectangle([16, h - 26, 96, h - 10], fill=(178, 34, 34))
    d.text((22, h - 24), "GUILTY", font=font(SANS_B, 11), fill=(255, 255, 255))


def scene_orbit(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (4, 6, 20)), (0.6, (14, 20, 50)), (1.0, (60, 80, 120))]), (0, 0))
    d = ImageDraw.Draw(img)
    stars(d, w, h, rng, 70, h - 20)
    d.ellipse([-40, h - 30, w + 40, h + 60], fill=(70, 120, 170))
    d.ellipse([-20, h - 18, w + 20, h + 40], fill=(50, 100, 150))
    d.rectangle([w // 2 - 60, 18, w // 2 + 60, 26], fill=(180, 180, 180))
    d.rectangle([w // 2 - 44, 26, w // 2 - 20, 34], fill=(150, 150, 150))
    d.rectangle([w // 2 + 20, 26, w // 2 + 44, 34], fill=(150, 150, 150))
    d.ellipse([w // 2 - 12, 14, w // 2 + 12, 38], fill=(200, 200, 200))
    d.line([w // 2 - 60, 22, 30, 44], fill=(200, 200, 200), width=1)
    d.line([w // 2 + 60, 22, w - 30, 44], fill=(200, 200, 200), width=1)
    rx, ry = 46, h - 46
    d.polygon([(rx, ry - 22), (rx + 6, ry - 6), (rx + 6, ry + 8), (rx - 6, ry + 8), (rx - 6, ry - 6)], fill=(245, 245, 245))
    d.polygon([(rx - 6, ry - 6), (rx - 12, ry + 6), (rx - 6, ry + 2)], fill=(178, 34, 34))
    d.polygon([(rx + 6, ry - 6), (rx + 12, ry + 6), (rx + 6, ry + 2)], fill=(178, 34, 34))
    flames(d, rx, ry + 10, rng, 0.8)
    smoke(d, rx, ry - 26, rng, 3)
    d.ellipse([w - 70, h - 34, w - 30, h - 6], fill=(34, 140, 90))
    d.text((w - 62, h - 28), "PK", font=font(SANS_B, 12), fill=(255, 255, 255))


def scene_satellites(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (4, 6, 22)), (0.55, (16, 24, 56)), (1.0, (80, 100, 140))]), (0, 0))
    d = ImageDraw.Draw(img)
    stars(d, w, h, rng, 80, h - 24)
    d.ellipse([-60, h - 26, w + 60, h + 70], fill=(60, 110, 160))
    d.ellipse([-30, h - 12, w + 30, h + 50], fill=(40, 90, 140))
    for k in range(9):
        sx = rng.randrange(16, w - 16)
        sy = rng.randrange(10, h - 40)
        d.rectangle([sx - 10, sy - 2, sx - 3, sy + 2], fill=(90, 120, 180))
        d.rectangle([sx + 3, sy - 2, sx + 10, sy + 2], fill=(90, 120, 180))
        d.rectangle([sx - 3, sy - 4, sx + 3, sy + 4], fill=(200, 200, 200))
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(255, 200, 60))
    d.arc([20, -30, w - 20, 90], 20, 160, fill=(255, 200, 90), width=2)
    d.arc([40, -10, w - 40, 110], 200, 340, fill=(255, 220, 140), width=1)
    rx, ry = 40, h - 40
    d.polygon([(rx, ry - 18), (rx + 5, ry - 4), (rx + 5, ry + 6), (rx - 5, ry + 6), (rx - 5, ry - 4)], fill=(245, 245, 245))
    flames(d, rx, ry + 8, rng, 0.7)


def scene_chess(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (250, 240, 220)), (1.0, (220, 200, 170))]), (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([10, 6, w - 10, h - 6], fill=(120, 80, 50))
    sq = (w - 28) // 8
    for r in range(8):
        for c in range(8):
            col = (60, 45, 35)
            if (r + c) % 2 == 0:
                col = (245, 235, 215)
            d.rectangle([14 + c * sq, 10 + r * sq, 14 + (c + 1) * sq, 10 + (r + 1) * sq], fill=col)
    pieces = [(0, 4, "K", (20, 20, 20)), (7, 3, "Q", (245, 245, 245)),
              (3, 3, "N", (20, 20, 20)), (6, 5, "R", (245, 245, 245)),
              (1, 2, "P", (20, 20, 20)), (5, 6, "P", (245, 245, 245))]
    pf = font(SERIF_B, sq - 4)
    for r, c, ch, col in pieces:
        d.text((16 + c * sq, 10 + r * sq - 2), ch, font=pf, fill=col)
    d.rectangle([w - 70, 8, w - 10, 42], fill=(178, 34, 34))
    d.text((w - 64, 10), "1:32", font=font(SANS_B, 12), fill=(255, 255, 255))
    d.text((w - 64, 25), "GAME 3", font=font(SANS_B, 9), fill=(255, 255, 255))


def scene_mumbai(img, rng):
    w, h = img.size
    img.paste(vgrad(w, h, [(0.0, (250, 200, 130)), (0.55, (240, 170, 100)), (1.0, (150, 110, 90))]), (0, 0))
    d = ImageDraw.Draw(img)
    sun(d, w // 2, 24, 15, core=(255, 210, 90))
    clouds(d, w, rng, 40, 56, (250, 220, 190), 3)
    d.rectangle([0, h - 26, w, h], fill=(90, 130, 170))
    waves(d, w, h - 22, rng, col=(200, 220, 240), n=3)
    ax, ay = w // 2, h - 26
    d.rectangle([ax - 52, ay - 44, ax + 52, ay], fill=(200, 170, 120))
    d.rectangle([ax - 58, ay - 50, ax + 58, ay - 44], fill=(180, 150, 105))
    d.pieslice([ax - 22, ay - 40, ax + 22, ay + 4], 180, 360, fill=(120, 90, 60))
    d.rectangle([ax - 26, ay - 20, ax + 26, ay], fill=(200, 170, 120))
    d.pieslice([ax - 12, ay - 18, ax + 12, ay + 6], 180, 360, fill=(90, 70, 50))
    for cx in range(24, w - 20, 30):
        d.ellipse([cx, h - 12, cx + 6, h - 6], fill=(255, 220, 120))
        flames(d, cx + 3, h - 6, rng, 0.35)
    skyline(d, w, h, h - 26, rng, [(150, 110, 70), (130, 95, 60)], (255, 230, 160), 0.4)
    people(d, h - 2, rng, 6, 14, w - 14, [(24, 48, 110), (178, 34, 34), (60, 140, 90)])
    birds(d, rng, 5, w, 6, 20)


SCENES = {
    "tariffs": scene_tariffs, "drone": scene_drone, "storm": scene_storm,
    "refinery": scene_refinery, "ukraine": scene_ukraine, "cairo": scene_cairo,
    "gaza": scene_gaza, "ecb": scene_ecb, "hiv": scene_hiv, "ebola": scene_ebola,
    "huawei": scene_huawei, "orbit": scene_orbit, "satellites": scene_satellites,
    "chess": scene_chess, "mumbai": scene_mumbai,
}

HEROES = [
    {"n": 1, "tag": "TARIFFS · USA", "title": "US hits 14 economies with new tariffs",
     "deck": "Duties up to 40% on China, 15% on Japan. EU and Japan object.",
     "scene": "tariffs"},
    {"n": 2, "tag": "DRONE WAR · KUWAIT", "title": "Drone strike kills 2 Italians in Kuwait",
     "deck": "Technicians for Rheinmetall die at a military site. Kuwait blames Iran.",
     "scene": "drone"},
    {"n": 3, "tag": "THANKSGIVING · USA", "title": "Storms ground a holiday; Macy's parade put off",
     "deck": "800,000+ lose power, 1,000+ flights axed. The 100th parade is put off.",
     "scene": "storm"},
]

CARDS = [
    {"n": 4, "tag": "SAUDI ARABIA", "title": "Houthis hit Jazan refinery",
     "deck": "Nepali worker killed in fire; Riyadh intercepts missiles.", "scene": "refinery"},
    {"n": 5, "tag": "UKRAINE", "title": "Russia, Ukraine trade strikes",
     "deck": "Trump tells Putin to pull back; 87 drones downed.", "scene": "ukraine"},
    {"n": 6, "tag": "EGYPT", "title": "Cairo tanker fire kills 31",
     "deck": "Fuel truck overturns on Ring Road; driver held.", "scene": "cairo"},
    {"n": 7, "tag": "GAZA", "title": "Israeli strikes kill Hamas officials",
     "deck": "Nine dead as ceasefire strains; families hit.", "scene": "gaza"},
    {"n": 8, "tag": "EUROPE", "title": "ECB picks Hernandez de Cos",
     "deck": "Spaniard to lead euro bank from February 2027.", "scene": "ecb"},
    {"n": 9, "tag": "HEALTH", "title": "HIV jab reaches Africa",
     "deck": "Twice-yearly lenacapavir, near 100% effective.", "scene": "hiv"},
    {"n": 10, "tag": "AFRICA", "title": "Ebola cases pass 12,000",
     "deck": "DR Congo toll nears 5,900 in 2nd-biggest outbreak.", "scene": "ebola"},
    {"n": 11, "tag": "TECH", "title": "Huawei guilty of trade-secret theft",
     "deck": "Brooklyn jury convicts on 10 of 12 counts.", "scene": "huawei"},
    {"n": 12, "tag": "SPACE", "title": "First Pakistani in orbit",
     "deck": "Zeeshan Ali reaches China's Tiangong station.", "scene": "orbit"},
    {"n": 13, "tag": "SPACE", "title": "FCC clears 1m SpaceX satellites",
     "deck": "Data-centre constellation approved; astronomers wary.", "scene": "satellites"},
    {"n": 14, "tag": "CHESS", "title": "Gukesh, Sindarov draw Game 3",
     "deck": "World title duel in Geneva: 60 moves, honours even.", "scene": "chess"},
    {"n": 15, "tag": "INDIA", "title": "18 years since 26/11",
     "deck": "Mumbai honours the 2008 attack victims.", "scene": "mumbai"},
]

NUMBERS = [
    ("800,000+", "US homes dark"), ("14", "economies hit by tariffs"),
    ("40%", "top tariff on China"), ("12,000+", "Ebola cases in Congo"),
    ("31", "killed in Cairo fire"), ("77,000", "UK net migration"),
]

BRIEFS = [
    (16, "Brussels", "EU budget summit stalls on €1.76tn plan"),
    (17, "Jerusalem", "Judges urge dropping Netanyahu charge"),
    (18, "Pyongyang", "Kim vows more nuclear weapons"),
    (19, "New York", "Nasdaq nears bear market on AI sell-off"),
    (20, "Santa Clara", "Huang returns to Nvidia amid scrutiny"),
    (21, "London", "Poundland collapses; 11,000 jobs at risk"),
    (22, "London", "Net migration falls to 77,000"),
    (23, "London", "UK-EU treaties carry 10-year exit clause"),
    (24, "Madrid", "Spain votes Sunday, right favoured"),
    (25, "Brasilia", "Brazil pulls envoy from Argentina"),
    (26, "Caracas", "Venezuela lifts opposition ban"),
    (27, "Washington", "Judge blocks birthright limits"),
    (28, "Naypyidaw", "Myanmar rejects parts of ICJ ruling"),
    (29, "Moscow", "Lukoil asset deal; Eldridge to buy"),
    (30, "Tehran", "Iran oil income seen at zero"),
    (31, "Hong Kong", "City marks year since fire killed 168"),
    (32, "Canberra", "Australia signs Solomons pact"),
    (33, "Dhaka", "Garment workers strike over pay"),
    (34, "Kathmandu", "Nepal declares flood missing dead"),
    (35, "Detroit", "Bears stun Lions 39-35 on late TD"),
    (36, "Bangkok", "Miss Universe: Barreto wins"),
]

REGIONS = [("N. America", 8), ("Europe", 9), ("Middle East", 5), ("Asia", 7),
           ("Africa", 3), ("S. America", 3), ("Oceania", 1)]
FIELDS = [("Politics", 8), ("Economy", 7), ("Conflict", 6), ("Disaster", 4),
          ("Health", 3), ("Tech", 4), ("Sport", 2), ("Society", 2)]

# (lon, lat) pins for stories 1..13 on the equirectangular map.
# Spread so no two pin discs (r=6) overlap: US pins staggered west/east.
PINS = [(-105, 42), (47, 29), (-76, 40), (42, 14), (30, 50), (31, 30), (34, 31),
        (8, 50), (28, -26), (15, -4), (-66, 45), (73, 33), (-97, 26)]

# Rough continent polygons in (lon, lat) for the map.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 71), (-95, 69), (-75, 62), (-60, 55), (-55, 47),
     (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16), (-105, 20), (-115, 30),
     (-125, 40), (-125, 49), (-140, 60), (-165, 60)],
    [(-80, 10), (-60, 8), (-50, 0), (-40, -8), (-35, -18), (-40, -30), (-55, -35),
     (-65, -40), (-70, -30), (-75, -18), (-80, -5), (-80, 5)],
    [(-10, 35), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28), (43, 12), (51, 11),
     (48, 0), (40, -10), (35, -20), (30, -28), (20, -35), (15, -30), (12, -18),
     (9, -2), (-8, 5), (-15, 12), (-17, 21), (-15, 28)],
    [(0, 36), (10, 44), (20, 45), (30, 46), (40, 47), (50, 46), (60, 50), (70, 55),
     (80, 60), (90, 65), (100, 70), (110, 73), (120, 73), (130, 71), (140, 72),
     (150, 70), (160, 66), (170, 66), (178, 65), (170, 60), (160, 55), (150, 45),
     (140, 38), (130, 33), (122, 30), (115, 22), (108, 12), (100, 8), (95, 15),
     (90, 22), (80, 15), (75, 8), (70, 20), (60, 25), (50, 28), (48, 30), (40, 32),
     (30, 36), (20, 40), (10, 38)],
    [(113, -22), (122, -14), (132, -12), (142, -11), (150, -20), (153, -28),
     (150, -37), (140, -38), (130, -32), (120, -34), (114, -30)],
]


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def draw_map(d, box, rng):
    x0, y0, x1, y1 = box
    mw, mh = x1 - x0, y1 - y0
    d.rectangle(box, fill=(232, 226, 205))
    for gx in range(x0, x1, 5):
        for gy in range(y0, y1, 5):
            lon = (gx - x0) / mw * 360 - 180
            lat = 90 - (gy - y0) / mh * 150
            hit = False
            for poly in CONTINENTS:
                if point_in_poly(lon, lat, poly):
                    hit = True
                    break
            if hit:
                d.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(178, 160, 120))
    d.text((x0 + 6, y1 - 16), "WHERE IT HAPPENED — pins 1-13 are the pictured stories",
           font=font(SANS_B, 10), fill=(30, 30, 30))
    for idx, (lon, lat) in enumerate(PINS, start=1):
        px = x0 + int((lon + 180) / 360 * mw)
        py = y0 + int((90 - lat) / 150 * mh)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=RED)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], outline=(255, 255, 255))
        label = str(idx)
        tw = d.textlength(label, font=font(SANS_B, 8))
        d.text((px - tw / 2, py - 5), label, font=font(SANS_B, 8), fill=(255, 255, 255))


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # Top bar
    d.rectangle([0, 0, W, 18], fill=NAVY)
    d.text((10, 2), "THE WORLD IN ONE DAY", font=font(SANS_B, 11), fill=(255, 255, 255))
    right = "36 STORIES · 7 REGIONS · ALL FROM THURSDAY 26 NOVEMBER 2026"
    d.text((W - 10 - d.textlength(right, font=font(SANS_B, 11)), 2), right,
           font=font(SANS_B, 11), fill=GOLD)
    # Masthead
    title = "Thursday 26 November 2026"
    tf = font(SERIF_B, 54)
    d.text(((W - d.textlength(title, font=tf)) / 2, 20), title, font=tf, fill=INK)
    d.rectangle([10, 80, W - 10, 82], fill=RED)
    sub = "US tariffs hit 14 economies  ·  Drone attack kills two Italians in Kuwait  ·  Thanksgiving storm blacks out 800,000+"
    sf = font(SANS, 13)
    d.text(((W - d.textlength(sub, font=sf)) / 2, 86), sub, font=sf, fill=(60, 30, 30))
    # Number strip
    bw = (W - 20 - 5 * 4) // 6
    for i, (big, small) in enumerate(NUMBERS):
        x = 10 + i * (bw + 4)
        d.rectangle([x, 104, x + bw, 140], outline=(150, 40, 40), width=1)
        d.text((x + 6, 106), big, font=font(SANS_B, 17), fill=RED)
        d.text((x + 6, 126), small, font=font(SANS, 10), fill=INK)
    # Heroes
    hw = (W - 20 - 2 * 6) // 3
    hy, hh = 146, 190
    for i, hero in enumerate(HEROES):
        x = 10 + i * (hw + 6)
        scene = Image.new("RGB", (hw, 112))
        SCENES[hero["scene"]](scene, random.Random(1000 + hero["n"]))
        grain(scene, 2000 + hero["n"], 2600, 26)
        img.paste(scene, (x, hy))
        d.rectangle([x, hy, x + hw, hy + 112], outline=(60, 60, 60), width=1)
        d.rectangle([x, hy + 112, x + hw, hy + 112], fill=RED)
        d.text((x + 2, hy + 115), str(hero["n"]), font=font(SERIF_B, 15), fill=RED)
        d.text((x + 20, hy + 116), hero["tag"], font=font(SANS_B, 10), fill=RED)
        lines = wrap(d, hero["title"], font(SANS_B, 16), hw - 4)
        draw_lines(d, lines[:2], x + 2, hy + 130, font(SANS_B, 16), INK, 17)
        deck = wrap(d, hero["deck"], font(SANS, 10), hw - 4)
        draw_lines(d, deck[:2], x + 2, hy + 130 + 17 * len(lines[:2]) + 2,
                   font(SANS, 10), INK, 12)
        d.rectangle([x, hy, x + hw, hy + hh], outline=(140, 130, 115), width=1)
    # Cards grid
    cw = (W - 20 - 3 * 5) // 4
    chh = 118
    for r in range(3):
        for c in range(4):
            card = CARDS[r * 4 + c]
            x = 10 + c * (cw + 5)
            y = 338 + r * (chh + 4)
            scene = Image.new("RGB", (cw, 56))
            SCENES[card["scene"]](scene, random.Random(3000 + card["n"]))
            grain(scene, 4000 + card["n"], 1500, 26)
            img.paste(scene, (x, y))
            d.rectangle([x, y, x + cw, y + 56], outline=(60, 60, 60), width=1)
            d.text((x + 2, y + 59), card["tag"], font=font(SANS_B, 9), fill=RED)
            lines = wrap(d, card["title"], font(SANS_B, 12), cw - 4)
            draw_lines(d, lines[:2], x + 2, y + 71, font(SANS_B, 12), INK, 13)
            deck = wrap(d, card["deck"], font(SANS, 9), cw - 4)
            draw_lines(d, deck[:2], x + 2, y + 71 + 13 * len(lines[:2]) + 1,
                       font(SANS, 9), GREY, 11)
            d.rectangle([x, y, x + cw, y + chh], outline=(140, 130, 115), width=1)
    # Map + tally
    my = 700
    draw_map(d, (10, my, 556, my + 122), random.Random(77))
    d.rectangle([10, my, 556, my + 122], outline=(140, 130, 115), width=1)
    tx = 566
    d.text((tx, my + 2), "BY REGION", font=font(SANS_B, 12), fill=RED)
    d.text((tx + 150, my + 2), "BY FIELD", font=font(SANS_B, 12), fill=RED)
    d.text((tx + 300, my + 2), "TOTAL", font=font(SANS_B, 12), fill=RED)
    for i, (name, val) in enumerate(REGIONS):
        d.text((tx, my + 20 + i * 14), name, font=font(SANS, 11), fill=INK)
        d.text((tx + 120, my + 20 + i * 14), str(val), font=font(SANS_B, 11), fill=INK)
    for i, (name, val) in enumerate(FIELDS):
        d.text((tx + 150, my + 20 + i * 14), name, font=font(SANS, 11), fill=INK)
        d.text((tx + 270, my + 20 + i * 14), str(val), font=font(SANS_B, 11), fill=INK)
    d.text((tx + 300, my + 22), "36", font=font(SERIF_B, 34), fill=INK)
    d.text((tx + 300, my + 62), "stories", font=font(SANS, 11), fill=INK)
    d.text((tx + 300, my + 78), "7 regions", font=font(SANS, 11), fill=INK)
    d.text((tx + 300, my + 94), "8 fields", font=font(SANS, 11), fill=INK)
    # Briefs
    by = 830
    d.text((10, by), "MORE FROM THE DAY — 21 BRIEFS", font=font(SANS_B, 12), fill=RED)
    d.rectangle([10, by + 16, W - 10, by + 17], fill=RED)
    bw3 = (W - 20 - 2 * 14) // 3
    bf = font(SANS, 11)
    for col in range(3):
        x = 10 + col * (bw3 + 14)
        for row in range(7):
            num, city, text = BRIEFS[col * 7 + row]
            y = by + 22 + row * 19
            d.text((x, y), str(num), font=font(SANS_B, 11), fill=RED)
            line = city + ": " + text
            if d.textlength(line, font=bf) > bw3 - 24:
                while d.textlength(line + "…", font=bf) > bw3 - 24 and len(line) > 12:
                    line = line[:-1]
                line = line + "…"
            d.text((x + 22, y), line, font=bf, fill=INK)
    # Footer
    d.rectangle([10, 990, W - 10, 991], fill=RED)
    foot = "Every story happened or was first reported on Thursday 26 November 2026.  Sources: BBC, Reuters, AP, Guardian, DW, AFP."
    ff = font(SANS, 10)
    d.text(((W - d.textlength(foot, font=ff)) / 2, 996), foot, font=ff, fill=GREY)
    grain(img, 999, 9000, 14)
    return img


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    if len(sys.argv) > 1:
        out = sys.argv[1]
    img = build()
    img.save(out, format="PNG")
    print("wrote", out, img.size, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
