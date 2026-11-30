"""Генератор пиксельных спрайтов игры «Фиолетовый отряд».

Каждый спрайт описан текстовой картой: один символ = один пиксель,
символ переводится в цвет по палитре. Затем картинка увеличивается
в SCALE раз без сглаживания (nearest) и сохраняется в assets/.
"""
import os
from PIL import Image

SCALE = 4
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

BASE = {
    ".": None, "K": "1a1028", "S": "f2c9a0", "s": "d39e78", "E": "1a1028",
    "B": "2b1d3d", "G": "5d6470", "g": "9aa3ad", "Y": "e8c547", "F": "ffd34d", "f": "ff8a3d",
    "W": "ffffff", "R": "e04848", "r": "9c2a3a",
}
PURPLE = dict(BASE, P="7a4fc0", p="553494", L="a37ce6", H="5b3a8f", h="8a63c7")
OLIVE = dict(BASE, P="6b7d3c", p="4b5a28", L="8fa457", H="3f5426", h="61793a")


def img(rows, pal):
    h, w = len(rows), max(len(r) for r in rows)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            c = pal.get(ch)
            if c:
                im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    return im


def save(im, name):
    im = im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)
    im.save(os.path.join(OUT, name))


# ---------- soldier (16 x 18), facing right ----------
TOP = [
    "....KKKKKK......",
    "...KhHHHHHK.....",
    "..KhHHHHHHHK....",
    "..KHHHHHHHHHK...",
    "..KKKKKKKKKKKK..",
    "...KSSSSESSK....",
    "...KSSSSSSsK....",
    "....KsSSSsK.....",
    "...KKPPPPPKK....",
    "..KLPPPPPPPKGGG.",
    "..KLPPPPPKKgggK.",
    "..KPPPPPPPKGGG..",
    "...KpYYppppK....",
    "...KppppppK.....",
]
LEGS = {
    "stand": ["...KpK..KpK.....", "...KpK..KpK.....", "..KBBK..KBBK....", "..KKKK..KKKK...."],
    "walkA": ["..KpK....KpK....", ".KpK......KpK...", ".KBBK.....KBBK..", ".KKKK.....KKKK.."],
    "walkB": ["....KppK........", "....KppK........", "...KBBBK........", "...KKKKK........"],
    "walkC": ["...KpK...KpK....", "..KpK.....KpK...", "..KBBK....KBBK..", "..KKKK....KKKK.."],
    "jump":  ["..KpppppK.......", ".KBBK.KBBK......", ".KKKK.KKKK......", "................"],
}


def soldier(legs, pal, flash=False, bob=0):
    rows = TOP + LEGS[legs]
    if bob:
        rows = rows[1:] + ["................"]
    rows = [list(r) for r in rows]
    if flash:
        for y, x in ((9, 15), (10, 15), (11, 15), (10, 14)):
            rows[y][x] = "F" if (y, x) != (10, 15) else "f"
    return img(["".join(r) for r in rows], pal)


for tag, pal in (("player", PURPLE), ("enemy_soldier", OLIVE)):
    save(soldier("stand", pal), f"{tag}_idle.png")
    for i, (lg, bob) in enumerate((("walkA", 0), ("walkB", 1), ("walkC", 0), ("walkB", 1))):
        save(soldier(lg, pal, bob=bob), f"{tag}_walk{i}.png")
    save(soldier("jump", pal), f"{tag}_jump.png")
    save(soldier("stand", pal, flash=True), f"{tag}_shoot.png")

# ---------- patrol robot-bug (16 x 12), 2 frames ----------
BUG = [
    "....KKKKKKKK....",
    "...KGGGGGGGGK...",
    "..KGgggggggGGK..",
    "..KGgRRKKggGGK..",
    "..KGgRrKKggGGK..",
    "..KGGGGGGGGGGK..",
    ".KKKKKKKKKKKKKK.",
    ".KBBBBBBBBBBBBK.",
    "..KKKKKKKKKKKK..",
]
BUG_LEGS = [
    ["..K.K..K..K.K...", ".K..K..K..K..K..", "K...K..K..K...K."],
    ["...K.K..K.K.K...", "...K.K..K.K.K...", "..K..K..K..K.K.."],
]
for i, lg in enumerate(BUG_LEGS):
    save(img(BUG + lg, BASE), f"bug_walk{i}.png")

# ---------- flying drone chaser (16 x 12), 2 frames ----------
PROP = [["KKKKKK....KKKKKK", "...KK......KK..."], ["..KKK......KKK..", "...KK......KK..."]]
DRONE = [
    "..KKKKKKKKKKKK..",
    ".KGGGGGGGGGGGGK.",
    "KGgggKKKKKKgggGK",
    "KGggKRRRRRRKggGK",
    "KGggKRrWWrRKggGK",
    "KGggKRRRRRRKggGK",
    ".KGGGKKKKKKGGGK.",
    "..KKKK....KKKK..",
    "...K........K...",
]
for i, pr in enumerate(PROP):
    save(img(pr + DRONE, BASE), f"drone{i}.png")

# ---------- tiles 16x16 ----------
TILE_PAL = dict(BASE, a="3a2a55", b="4e3a70", c="6a54a0", d="8f7bd0", m="56c271", n="3b9b55",
                w="8a5a35", x="b07a48", y="5c3a22", t="c9c3d6", u="8d86a0")
GROUND = ["mmmmmmmmmmmmmmmm", "mnmmmnmmmmnmmmnm", "nbnnnbnnnnbnnnbn", "bbbbbbbbbbbbbbbb"] + \
         ["bbabbbbbbabbbbbb" if i % 4 == 0 else ("bbbbbbabbbbbbbab" if i % 4 == 2 else "bbbbbbbbbbbbbbbb") for i in range(12)]
DIRT = ["bbabbbbbbabbbbbb" if i % 4 == 0 else ("bbbbbbabbbbbbbab" if i % 4 == 2 else "bbbbbbbbbbbbbbbb") for i in range(16)]
PLAT = ["KKKKKKKKKKKKKKKK", "KxxxxxxxxxxxxxxK", "KwwwwwwwwwwwwwwK", "KwywwwwwwywwwwwK", "KKKKKKKKKKKKKKKK"] + ["................"] * 11
CRATE = ["KKKKKKKKKKKKKKKK"] + ["KxwwwwwwwwwwwwxK" if i in (0, 13) else ("KwxwwwwwwwwwwxwK" if i in (1, 12) else "KwwxwwwwwwwwxwwK".replace("x", "x")) for i in range(14)] + ["KKKKKKKKKKKKKKKK"]
SPIKES = ["................"] * 8 + ["..t...t...t...t.", ".tut.tut.tut.tut", ".tut.tut.tut.tut", "tuuttuuttuuttuut", "tuuttuuttuuttuut", "KKKKKKKKKKKKKKKK", "KuuuuuuuuuuuuuuK", "KKKKKKKKKKKKKKKK"]
for name, m in (("tile_ground", GROUND), ("tile_dirt", DIRT), ("tile_platform", PLAT), ("tile_crate", CRATE), ("tile_spikes", SPIKES)):
    save(img(m, TILE_PAL), name + ".png")

# ---------- items ----------
STAR = [
    "......KK......",
    ".....KYYK.....",
    "KKKKKKYYKKKKKK",
    "KYYYYYYWYYYYYK",
    ".KYYYYYYYYYYK.",
    "..KYYYYYYYYK..",
    "..KYYYKKYYYK..",
    ".KYYK....KYYK.",
    ".KKK......KKK.",
]
save(img(STAR, BASE), "item_medal0.png")
save(img([r.replace("W", "Y") for r in STAR], BASE), "item_medal1.png")
AMMO = ["KKKKKKKKKKKK", "KggggggggggK", "KGYGYGYGYGGK", "KGYGYGYGYGGK", "KGGGGGGGGGGK", "KGGKKKKKKGGK", "KKKKKKKKKKKK"]
save(img(AMMO, BASE), "item_ammo.png")
HEART = [".KK...KK.", "KRRK.KRRK", "KRWRKRRRK", "KRRRRRRRK", ".KRRRRRK.", "..KRRRK..", "...KRK...", "....K...."]
save(img(HEART, BASE), "item_heart.png")
FLAG = ["KK..........", "KKKKKKKKKK..", "KKdddddddK..", "KKdcdddcdK..", "KKddddddddK.", "KKdcdddcdK..", "KKdddddddK..", "KKKKKKKKKK.."] + ["KK.........."] * 20 + ["KKKK........", "KKKKKK......"]
save(img(FLAG, TILE_PAL), "flag.png")
save(img([r.replace("d", "R").replace("c", "r") for r in FLAG], dict(TILE_PAL, R="c84a4a", r="7a2430")), "flag_locked.png")
save(img(["KKKKKK", "KFFFFf", "KKKKKK"], BASE), "bullet_player.png")
save(img(["KKKKKK", "KRRRRr", "KKKKKK"], BASE), "bullet_enemy.png")

# ---------- background 480x270 (scaled x3 at runtime) ----------
bg = Image.new("RGB", (480, 270))
for y in range(270):
    t = y / 269
    c0, c1 = (0x8a, 0x5a, 0xa0), (0x2a, 0x1c, 0x45)
    col = tuple(int(c0[i] * (1 - t) + c1[i] * t) for i in range(3))
    for x in range(480):
        bg.putpixel((x, y), col)
import random
rnd = random.Random(7)
for _ in range(60):  # stars
    bg.putpixel((rnd.randrange(480), rnd.randrange(120)), (230, 220, 255))
# far city silhouette
x = 0
while x < 480:
    w, h = rnd.randint(14, 34), rnd.randint(40, 110)
    for xx in range(x, min(480, x + w)):
        for yy in range(270 - h, 270):
            bg.putpixel((xx, yy), (0x40, 0x2c, 0x63))
    for wy in range(270 - h + 6, 262, 8):
        for wx in range(x + 3, x + w - 3, 6):
            if rnd.random() < 0.35 and wx < 480:
                bg.putpixel((wx, wy), (0xf2, 0xd2, 0x7a))
    x += w + rnd.randint(2, 8)
bg.save(os.path.join(OUT, "background.png"))
print("sprites saved to", os.path.abspath(OUT))
