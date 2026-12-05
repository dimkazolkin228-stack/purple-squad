"""Генератор многослойных пиксельных фонов-локаций.

Каждая локация = небо (sky_*.png, 480x270) + дальний слой (far_*.png) + ближний слой (near_*.png).
Слои с прозрачностью и бесшовные по горизонтали — в игре они прокручиваются с разной
скоростью (параллакс). Масштаб x3 задаётся при отрисовке.
"""
import math
import os
import random
from PIL import Image, ImageDraw

W, H = 480, 270
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "bg")
os.makedirs(OUT, exist_ok=True)


def hexc(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def sky(top, bottom, stars=0, moon=None, seed=1):
    im = Image.new("RGB", (W, H))
    t0, t1 = hexc(top), hexc(bottom)
    for y in range(H):
        k = y / (H - 1)
        c = tuple(int(t0[i] * (1 - k) + t1[i] * k) for i in range(3))
        for x in range(W):
            im.putpixel((x, y), c)
    rnd = random.Random(seed)
    for _ in range(stars):
        im.putpixel((rnd.randrange(W), rnd.randrange(int(H * 0.55))), (235, 228, 255))
    if moon:
        d = ImageDraw.Draw(im)
        x, y, r, col = moon
        d.ellipse([x - r, y - r, x + r, y + r], fill=hexc(col)[:3])
    return im


def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def rect(d, x0, y0, x1, y1, col):
    """Прямоугольник с переносом через край — слой бесшовный."""
    for off in (-W, 0, W):
        d.rectangle([x0 + off, y0, x1 + off, y1], fill=col)


def poly(d, pts, col):
    for off in (-W, 0, W):
        d.polygon([(x + off, y) for x, y in pts], fill=col)


def windows(d, x0, y0, x1, y1, rnd, col, p=0.35, step=(6, 8)):
    for wy in range(y0 + 5, y1 - 4, step[1]):
        for wx in range(x0 + 3, x1 - 3, step[0]):
            if rnd.random() < p:
                rect(d, wx, wy, wx + 1, wy + 2, col)


# ---------------- CITY ----------------
def city():
    s = sky("8a5aa0", "2a1c45", stars=60, seed=1)
    far, near = layer(), layer()
    rnd = random.Random(2)
    d = ImageDraw.Draw(far)
    x = 0
    while x < W:
        w, h = rnd.randint(14, 34), rnd.randint(50, 120)
        rect(d, x, H - h, x + w, H, hexc("40 2c 63".replace(" ", "")))
        windows(d, x, H - h, x + w, H, rnd, hexc("f2d27a"), 0.3)
        x += w + rnd.randint(2, 6)
    d = ImageDraw.Draw(near)
    x = 0
    while x < W:
        w, h = rnd.randint(30, 60), rnd.randint(40, 80)
        rect(d, x, H - h, x + w, H, hexc("2a1b40"))
        rect(d, x + w // 2 - 1, H - h - 10, x + w // 2 + 1, H - h, hexc("2a1b40"))  # антенна
        windows(d, x, H - h, x + w, H, rnd, hexc("ffb35a"), 0.18, (8, 10))
        x += w + rnd.randint(10, 30)
    return s, far, near


# ---------------- FOREST ----------------
def pine(d, x, base, h, col):
    for i in range(4):
        w = h // 3 - i * (h // 14)
        y = base - i * (h // 4)
        poly(d, [(x - w, y), (x + w, y), (x, y - h // 3)], col)
    rect(d, x - 1, base, x + 1, base + 6, col)


def forest():
    s = sky("1d2b4a", "0d1424", stars=90, moon=(380, 60, 18, "f3efd2"), seed=3)
    far, near = layer(), layer()
    rnd = random.Random(4)
    d = ImageDraw.Draw(far)
    pts = [(x, H - 70 - int(25 * math.sin(x / W * 2 * math.pi * 2)) - int(10 * math.sin(x / 13))) for x in range(0, W + 1, 4)]
    poly(d, pts + [(W, H), (0, H)], hexc("1f3a3a"))
    for x in range(0, W, 9):
        pine(d, x, H - 60 + rnd.randint(-6, 6), rnd.randint(30, 46), hexc("1a3030"))
    d = ImageDraw.Draw(near)
    for x in range(0, W, 22):
        pine(d, x + rnd.randint(-4, 4), H - 10, rnd.randint(70, 110), hexc("0e1c1e"))
    rect(d, 0, H - 12, W, H, hexc("0e1c1e"))
    return s, far, near


# ---------------- INDUSTRY ----------------
def industry():
    s = sky("d9824a", "4a2238", stars=0, seed=5)
    far, near = layer(), layer()
    rnd = random.Random(6)
    d = ImageDraw.Draw(far)
    x = 0
    while x < W:
        w, h = rnd.randint(40, 70), rnd.randint(40, 70)
        rect(d, x, H - h, x + w, H, hexc("6a3448"))
        poly(d, [(x, H - h), (x + w // 2, H - h - 14), (x + w, H - h)], hexc("6a3448"))   # двускатная крыша склада
        if rnd.random() < 0.6:  # труба с дымом
            cx = x + rnd.randint(8, w - 8)
            rect(d, cx, H - h - 50, cx + 6, H - h, hexc("5a2a3c"))
            for k in range(6):
                r = 4 + k * 2
                d.ellipse([cx + 3 - r + k * 5, H - h - 58 - k * 9 - r, cx + 3 + r + k * 5, H - h - 58 - k * 9 + r], fill=(150, 110, 120, 110 - k * 15))
        x += w + rnd.randint(6, 20)
    d = ImageDraw.Draw(near)
    for cx in (60, 300):    # портовые краны
        rect(d, cx, H - 150, cx + 6, H, hexc("2e1626"))
        rect(d, cx - 40, H - 150, cx + 90, H - 144, hexc("2e1626"))
        rect(d, cx + 70, H - 144, cx + 71, H - 100, hexc("2e1626"))
        rect(d, cx + 66, H - 100, cx + 76, H - 94, hexc("2e1626"))
    x = 0
    while x < W:
        w = rnd.randint(50, 90)
        rect(d, x, H - 30, x + w, H, hexc("2e1626"))
        x += w + rnd.randint(20, 50)
    return s, far, near


# ---------------- PORT ----------------
def port():
    s = sky("f0a35c", "6a3a5c", stars=0, moon=(120, 150, 26, "ffd37a"), seed=7)
    far, near = layer(), layer()
    rnd = random.Random(8)
    d = ImageDraw.Draw(far)
    rect(d, 0, H - 80, W, H, hexc("4a5a8a"))               # море
    for y in range(H - 78, H, 6):
        for x in range(rnd.randint(0, 20), W, 30):
            rect(d, x, y, x + 8, y, hexc("7f92c4"))
    for sx in (70, 330):                                   # корабли на горизонте
        poly(d, [(sx, H - 84), (sx + 90, H - 84), (sx + 80, H - 74), (sx + 8, H - 74)], hexc("3a2a4a"))
        rect(d, sx + 30, H - 100, sx + 55, H - 84, hexc("3a2a4a"))
    d = ImageDraw.Draw(near)
    cols = ["8c3b3b", "3b6a8c", "c9873a", "4f7a45", "6b4f8c"]
    x = 0
    while x < W:   # штабели контейнеров
        stack = rnd.randint(1, 3)
        w = 44
        for k in range(stack):
            c = hexc(rnd.choice(cols))
            rect(d, x, H - 22 * (k + 1), x + w, H - 22 * k - 2, c)
            for rx in range(x + 4, x + w - 2, 5):
                rect(d, rx, H - 22 * (k + 1) + 3, rx, H - 22 * k - 5, tuple(max(0, v - 40) for v in c[:3]) + (255,))
        x += w + rnd.randint(4, 30)
    return s, far, near


# ---------------- BASE ----------------
def base():
    s = sky("3a0f1c", "0d0610", stars=40, seed=9)
    far, near = layer(), layer()
    rnd = random.Random(10)
    d = ImageDraw.Draw(far)
    for bx in (40, 200, 360):      # лучи прожекторов
        poly(d, [(bx, H - 90), (bx - 70, 0), (bx - 30, 0)], (255, 230, 170, 40))
    rect(d, 0, H - 60, W, H, hexc("2a1218"))
    x = 0
    while x < W:   # ангары
        w = rnd.randint(50, 80)
        d.pieslice([x, H - 100, x + w, H - 20], 180, 360, fill=hexc("2a1218"))
        x += w + rnd.randint(10, 30)
    d = ImageDraw.Draw(near)
    for tx in (40, 200, 360):      # вышки
        rect(d, tx - 2, H - 120, tx + 2, H, hexc("150a0e"))
        rect(d, tx - 14, H - 130, tx + 14, H - 112, hexc("150a0e"))
        rect(d, tx - 4, H - 124, tx + 4, H - 120, hexc("ffe38a"))
    for x in range(0, W, 12):      # забор с колючей проволокой
        rect(d, x, H - 40, x + 1, H, hexc("150a0e"))
    rect(d, 0, H - 38, W, H - 37, hexc("150a0e"))
    rect(d, 0, H - 26, W, H - 25, hexc("150a0e"))
    for x in range(0, W, 4):
        rect(d, x, H - 42 + (x // 4) % 2 * 2, x + 1, H - 41 + (x // 4) % 2 * 2, hexc("150a0e"))
    return s, far, near


for name, fn in (("city", city), ("forest", forest), ("industry", industry), ("port", port), ("base", base)):
    s, f, n = fn()
    s.save(os.path.join(OUT, f"sky_{name}.png"))
    f.save(os.path.join(OUT, f"far_{name}.png"))
    n.save(os.path.join(OUT, f"near_{name}.png"))
print("backgrounds saved to", os.path.abspath(OUT))
