#!/usr/bin/env python3
"""Draws the games' pictures and the web browser's pointer. Needs Pillow and the free DejaVu Sans font (chess pieces).

  python3 tools/make_game_images.py channels/roku-ai-ui/images

The games share one theme, a barnyard, with a different animal in each game. All of it is drawn here, from circles and polygons.
Eggs, discs, flags, card suits and chess pieces are drawn white, so the app can tint them with blendColor.
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BIG = 4                                 # draw 4x too big, then shrink: smooth edges


def shape(path, w, h, draw):
    im = Image.new("L", (w * BIG, h * BIG), 0)
    draw(ImageDraw.Draw(im))
    a = im.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    out.putalpha(a)
    out.save(path)


def poly(points):
    return lambda d: d.polygon([(x * BIG, y * BIG) for x, y in points], fill=255)


class Pic:
    """A picture drawn on a w x h grid with smooth edges."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * BIG, h * BIG), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def oval(self, x, y, w, h, c):
        self.d.ellipse((x * BIG, y * BIG, (x + w) * BIG, (y + h) * BIG), fill=c)

    def rect(self, x, y, w, h, c, r=0):
        self.d.rounded_rectangle((x * BIG, y * BIG, (x + w) * BIG, (y + h) * BIG), r * BIG, fill=c)

    def poly(self, pts, c):
        self.d.polygon([(x * BIG, y * BIG) for x, y in pts], fill=c)

    def line(self, pts, c, t):
        self.d.line([(x * BIG, y * BIG) for x, y in pts], fill=c, width=int(t * BIG), joint="curve")

    def save(self, path):
        self.im.resize((self.w, self.h), Image.LANCZOS).save(path)


RED, BEAK, INK, WOOD, HAY = "#d9372c", "#f5a623", "#20242c", "#8a5a34", "#e8c04a"


def hen(path, body, wing, fly=None, comb=RED):
    """A plump hen looking right, on a 120 x 108 grid. fly = "up" / "down": wings out, no legs."""
    p = Pic(120, 108)
    if fly is None:
        for x in (52, 68):
            p.line([(x, 84), (x, 101)], BEAK, 5)
            p.line([(x - 6, 102), (x + 9, 102)], BEAK, 5)
    p.poly([(4, 18), (20, 26), (18, 12), (34, 26), (44, 60), (16, 62)], wing)          # tail
    p.oval(14, 34, 76, 54, body)
    p.poly([(56, 48), (68, 20), (98, 22), (92, 66)], body)                              # neck
    p.oval(66, 8, 34, 34, body)                                                        # head
    for x, y in ((70, 2), (79, -2), (88, 2)):
        p.oval(x, y + 2, 12, 14, comb)
    p.oval(66, 10, 34, 32, body)
    p.poly([(97, 20), (116, 27), (97, 33)], BEAK)
    p.oval(92, 33, 9, 14, comb)
    p.oval(84, 18, 8, 8, INK)
    if fly == "up":
        p.poly([(30, 56), (24, 8), (40, 20), (48, 6), (66, 56)], wing)
    elif fly == "down":
        p.poly([(30, 54), (18, 100), (36, 92), (46, 106), (66, 56)], wing)
    else:
        p.oval(28, 46, 42, 28, wing)
    p.save(path)


def chick(path):
    p = Pic(96, 96)
    for x in (40, 54):
        p.line([(x, 78), (x, 90)], BEAK, 4)
        p.line([(x - 4, 91), (x + 7, 91)], BEAK, 4)
    p.oval(12, 32, 62, 50, "#ffd94a")
    p.oval(44, 10, 40, 40, "#ffd94a")
    p.oval(22, 46, 32, 22, "#f2bd2c")
    p.poly([(82, 27), (95, 32), (82, 37)], BEAK)
    p.oval(66, 22, 8, 8, INK)
    p.save(path)


def farm(out):
    """Pictures for the Pairs cards (farm-0 ... farm-11), some used by other games too."""
    P = lambda n: os.path.join(out, n + ".png")
    chick(P("chick"))
    hen(P("hen"), "#fbf7ee", "#e3dccb")
    colors = [("#fbf7ee", "#e3dccb"), ("#b9713a", "#8f5327"), ("#f0b94a", "#cf9428"), ("#6e7684", "#50586a")]
    for i, (b, w) in enumerate(colors):
        hen(P(f"hen-{i}"), b, w, fly="up")
    # hay bale
    p = Pic(96, 96)
    p.rect(3, 8, 90, 80, HAY, 8)
    rnd = random.Random(3)
    for _ in range(60):
        x, y = rnd.uniform(8, 74), rnd.uniform(14, 82)
        p.line([(x, y), (x + rnd.uniform(6, 14), y + rnd.uniform(-3, 3))], rnd.choice(["#d1a634", "#f5d873", "#c4982c"]), 2)
    for x in (28, 64):
        p.rect(x, 8, 5, 80, "#a4482f")
    p.save(P("hay"))
    # nest (a wide one, the bat in Barn Buster)
    p = Pic(220, 44)
    p.oval(4, -26, 212, 66, "#7a4f2b")
    rnd = random.Random(5)
    for _ in range(90):
        x = rnd.uniform(14, 190)
        p.line([(x, rnd.uniform(8, 30)), (x + rnd.uniform(10, 26), rnd.uniform(8, 32))], rnd.choice(["#a87843", "#5e3b1e", "#c99a5b"]), 2)
    p.d.rectangle((0, 0, 220 * BIG, 7 * BIG), fill=(0, 0, 0, 0))
    p.save(P("nest"))
    # tractor
    p = Pic(110, 84)
    p.rect(48, 6, 34, 34, "#2f7d3b", 4)
    p.rect(54, 12, 22, 18, "#bfe3f5", 3)
    p.rect(14, 34, 72, 26, "#3a9a49", 6)
    p.rect(22, 12, 6, 24, "#4a4f58")
    p.oval(54, 34, 48, 48, INK)
    p.oval(68, 48, 20, 20, HAY)
    p.oval(8, 50, 32, 32, INK)
    p.oval(17, 59, 14, 14, HAY)
    p.save(P("tractor"))

    def card(i, draw):
        q = Pic(120, 108)
        draw(q)
        q.save(P(f"farm-{i}"))
    hen(P("farm-0"), *colors[0])
    Image.open(P("chick")).save(P("farm-2"))

    def fox(q):
        q.poly([(16, 6), (48, 34), (22, 52)], "#d9702b"); q.poly([(104, 6), (72, 34), (98, 52)], "#d9702b")
        q.poly([(14, 34), (106, 34), (94, 72), (60, 104), (26, 72)], "#e8833a")
        q.poly([(14, 40), (48, 62), (60, 104), (26, 74)], "#fff4e6"); q.poly([(106, 40), (72, 62), (60, 104), (94, 74)], "#fff4e6")
        q.oval(38, 46, 10, 12, INK); q.oval(72, 46, 10, 12, INK); q.oval(53, 90, 14, 12, INK)

    def corn(q):
        q.oval(42, 2, 36, 88, "#ffd23c")
        for y in range(10, 84, 10):
            for x in (48, 57, 66):
                q.oval(x, y, 7, 8, "#eeb51f")
        q.poly([(60, 106), (22, 62), (34, 30), (56, 78)], "#4f9e45"); q.poly([(60, 106), (98, 62), (86, 30), (64, 78)], "#63b556")

    def barn(q):
        q.poly([(10, 46), (30, 18), (60, 4), (90, 18), (110, 46), (110, 104), (10, 104)], "#b5322a")
        q.line([(8, 48), (30, 18), (60, 4), (90, 18), (112, 48)], "#f7efe2", 6)
        q.rect(38, 58, 44, 46, "#8a231d")
        q.line([(38, 58), (82, 104)], "#f7efe2", 4); q.line([(82, 58), (38, 104)], "#f7efe2", 4)
        q.rect(38, 58, 44, 4, "#f7efe2"); q.rect(50, 26, 20, 18, "#f7efe2", 2)

    def horse(q):
        q.poly([(34, 20), (42, 0), (54, 18)], "#8a5a34"); q.poly([(66, 18), (78, 0), (86, 20)], "#8a5a34")
        q.oval(30, 10, 60, 62, "#a86f42"); q.rect(38, 40, 44, 52, "#a86f42", 18); q.oval(34, 66, 52, 40, "#d9b48f")
        q.poly([(48, 6), (72, 6), (66, 44), (60, 34), (54, 46)], "#4a2d1a")
        q.oval(38, 38, 9, 12, INK); q.oval(73, 38, 9, 12, INK); q.oval(46, 80, 7, 10, "#7a5237"); q.oval(67, 80, 7, 10, "#7a5237")

    def sunflower(q):
        q.rect(57, 60, 6, 48, "#4f9e45")
        for k in range(12):
            a = k * math.pi / 6
            q.oval(48 + 28 * math.cos(a), 32 + 28 * math.sin(a), 24, 24, "#ffc928")
        q.oval(38, 22, 44, 44, "#6b4322")

    def pig(q):
        q.poly([(18, 10), (50, 20), (24, 46)], "#e88fa0"); q.poly([(102, 10), (70, 20), (96, 46)], "#e88fa0")
        q.oval(14, 12, 92, 90, "#f7aebb"); q.oval(38, 52, 44, 34, "#e88fa0")
        q.oval(48, 62, 8, 14, "#9e4b5b"); q.oval(64, 62, 8, 14, "#9e4b5b"); q.oval(34, 36, 9, 11, INK); q.oval(77, 36, 9, 11, INK)

    def sheep(q):
        for x, y in ((8, 30), (18, 10), (42, 2), (66, 10), (78, 30), (72, 54), (18, 54)):
            q.oval(x, y, 36, 36, "#fbf7ee")
        q.oval(22, 16, 76, 60, "#fbf7ee")
        q.poly([(30, 44), (12, 58), (34, 62)], "#5b5560"); q.poly([(90, 44), (108, 58), (86, 62)], "#5b5560")
        q.oval(34, 34, 52, 70, "#5b5560"); q.oval(36, 18, 48, 30, "#fbf7ee")
        q.oval(42, 54, 12, 13, "#ffffff"); q.oval(66, 54, 12, 13, "#ffffff"); q.oval(46, 57, 7, 8, INK); q.oval(68, 57, 7, 8, INK)
        q.oval(52, 86, 5, 6, INK); q.oval(63, 86, 5, 6, INK)

    def goat(q):
        q.line([(46, 24), (38, 8), (24, 2)], "#cbb58c", 8); q.line([(74, 24), (82, 8), (96, 2)], "#cbb58c", 8)
        q.poly([(36, 34), (6, 40), (34, 52)], "#b9b2a4"); q.poly([(84, 34), (114, 40), (86, 52)], "#b9b2a4")
        q.poly([(48, 84), (72, 84), (60, 108)], "#b9b2a4")
        q.oval(32, 14, 56, 56, "#e9e4d8"); q.rect(40, 38, 40, 52, "#e9e4d8", 18)
        q.oval(40, 40, 11, 11, "#f2c94c"); q.oval(69, 40, 11, 11, "#f2c94c"); q.rect(41, 44, 9, 4, INK); q.rect(70, 44, 9, 4, INK)
        q.oval(50, 72, 20, 12, "#c98f8f")

    def duck(q):
        q.line([(50, 88), (50, 100)], BEAK, 5); q.line([(66, 88), (66, 100)], BEAK, 5)
        q.rect(46, 99, 14, 5, BEAK, 2); q.rect(62, 99, 14, 5, BEAK, 2)
        q.poly([(4, 40), (34, 50), (24, 76)], "#e3dccb")
        q.oval(12, 44, 76, 46, "#fbf7ee"); q.rect(64, 26, 22, 40, "#fbf7ee", 10); q.oval(60, 6, 36, 36, "#fbf7ee")
        q.poly([(92, 18), (118, 24), (116, 32), (90, 34)], BEAK); q.oval(26, 54, 42, 24, "#e3dccb"); q.oval(80, 16, 8, 8, INK)

    def skunk(q):
        q.oval(4, 6, 34, 34, INK); q.oval(82, 6, 34, 34, INK); q.oval(12, 14, 18, 18, "#e79aa8"); q.oval(90, 14, 18, 18, "#e79aa8")
        q.oval(12, 10, 96, 92, "#2b2f38"); q.poly([(48, 12), (72, 12), (66, 60), (60, 78), (54, 60)], "#fbf7ee")
        for x in (30, 74):
            q.oval(x, 42, 16, 18, "#ffffff"); q.oval(x + 4, 47, 9, 11, INK)
        q.oval(50, 70, 20, 15, "#e79aa8")

    def owl(q):
        q.poly([(20, 4), (48, 20), (22, 40)], "#7a4f2b"); q.poly([(100, 4), (72, 20), (98, 40)], "#7a4f2b")
        q.oval(16, 10, 88, 96, "#8f6238"); q.oval(34, 52, 52, 52, "#d8b88a")
        for x in (22, 60):
            q.oval(x, 24, 38, 38, "#f7efe2"); q.oval(x + 10, 34, 18, 18, INK); q.oval(x + 20, 36, 6, 6, "#ffffff")
        q.poly([(52, 52), (68, 52), (60, 68)], BEAK)

    def flying_pig(q, up):
        q.oval(4, 34, 14, 14, "#e88fa0"); q.oval(12, 26, 80, 54, "#f7aebb")
        for x in (28, 66):
            q.rect(x, 70, 12, 18, "#e88fa0", 4)
        q.poly([(72, 26), (78, 10), (88, 24)], "#e88fa0"); q.oval(66, 16, 42, 42, "#f7aebb"); q.oval(96, 30, 18, 20, "#e88fa0")
        q.oval(103, 35, 4, 8, "#9e4b5b"); q.oval(109, 35, 3, 8, "#9e4b5b"); q.oval(84, 28, 8, 9, INK)
        if up:
            q.poly([(38, 46), (12, 4), (30, 10), (36, 0), (48, 10), (62, 46)], "#fbf7ee")
        else:
            q.poly([(38, 44), (14, 88), (32, 84), (38, 98), (50, 86), (62, 44)], "#fbf7ee")
    def angel_pig(q):
        for flip in (1, -1):                    # two spread wings
            x = lambda v: 60 + flip * (v - 60)
            q.poly([(x(78), 62), (x(98), 22), (x(104), 36), (x(116), 32), (x(112), 46), (x(120), 50), (x(108), 64), (x(82), 74)], "#fbf7ee")
        q.oval(34, 48, 52, 50, "#f7aebb")
        q.poly([(40, 38), (44, 22), (56, 32)], "#e88fa0"); q.poly([(80, 38), (76, 22), (64, 32)], "#e88fa0")
        q.oval(36, 26, 48, 42, "#f7aebb"); q.oval(49, 46, 22, 16, "#e88fa0")
        q.oval(54, 50, 4, 8, "#9e4b5b"); q.oval(62, 50, 4, 8, "#9e4b5b")
        q.line([(44, 43), (48, 39), (52, 43)], INK, 2.5); q.line([(68, 43), (72, 39), (76, 43)], INK, 2.5)   # blissful eyes
        q.d.ellipse((40 * BIG, 4 * BIG, 80 * BIG, 17 * BIG), outline="#ffd23c", width=4 * BIG)               # halo
        q.line([(46, 100), (44, 76), (52, 66), (66, 70), (74, 64)], "#e0a92e", 5)                            # harp
        q.line([(46, 100), (74, 66)], "#e0a92e", 5)
        for k in range(1, 5):
            q.line([(45 + k * 5, 70 + k * 0.5), (46 + k * 5.6, 100 - k * 6.8)], "#fff4d0", 1.4)
    for n, f in (("pig-angel", angel_pig), ("skunk", skunk), ("owl", owl), ("fly-up", lambda q: flying_pig(q, True)), ("fly-down", lambda q: flying_pig(q, False))):
        q = Pic(120, 108)
        f(q)
        q.save(P(n))

    def cow(q):
        q.poly([(4, 30), (34, 26), (30, 46)], "#4a4f58"); q.poly([(116, 30), (86, 26), (90, 46)], "#4a4f58")
        q.oval(24, 8, 72, 92, "#fbf7ee"); q.oval(24, 14, 32, 40, "#33383f"); q.oval(30, 62, 60, 42, "#f3b3b9")
        q.oval(38, 34, 9, 11, INK); q.oval(74, 34, 9, 11, INK); q.oval(36, 30, 13, 15, "#fbf7ee"); q.oval(39, 34, 8, 10, INK)
        q.oval(44, 78, 9, 9, "#a8545e"); q.oval(67, 78, 9, 9, "#a8545e")
    # 0 hen, 1 horse, 2 chick, 3 fox, 4 corn, 5 barn, 6 sheep, 7 sunflower, 8 pig, 9 goat, 10 duck, 11 cow
    card(1, horse)
    for i, f in enumerate([fox, corn, barn, sheep, sunflower, pig, goat, duck, cow]):
        card(i + 3, f)


def backdrop(path):
    """The farm at dusk behind every game: dim, so the game stands out."""
    w, h = 960, 540
    top, low = (22, 30, 58), (92, 62, 74)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        k = min(1, y / 400)
        d.line((0, y, w, y), fill=tuple(round(a + (b - a) * k) for a, b in zip(top, low)))
    rnd = random.Random(8)
    for _ in range(60):
        x, y = rnd.randrange(w), rnd.randrange(230)
        d.point((x, y), fill=(150, 150, 170))
    d.ellipse((790, 60, 850, 120), fill=(214, 205, 178))
    d.ellipse((770, 52, 832, 114), fill=(33, 37, 62))
    d.ellipse((-200, 380, 560, 800), fill=(38, 52, 40))
    d.ellipse((380, 400, 1200, 860), fill=(32, 45, 36))
    d.polygon([(60, 400), (60, 340), (78, 312), (110, 298), (142, 312), (160, 340), (160, 402)], fill=(74, 30, 32))
    d.rectangle((96, 366, 124, 402), fill=(46, 20, 24))
    d.rectangle((168, 318, 192, 402), fill=(58, 60, 72))
    d.pieslice((168, 304, 192, 332), 180, 360, fill=(58, 60, 72))
    for x in range(0, w, 48):
        d.rectangle((x + 20, 476, x + 28, 540), fill=(58, 42, 34))
    for y in (488, 512):
        d.rectangle((0, y, w, y + 7), fill=(58, 42, 34))
    im.filter(ImageFilter.GaussianBlur(0.6)).save(path, quality=88)


def posts(out):
    """When Pigs Fly: tall skinny farm things, 110 x 760. "low" ones stand on the ground (their top is the top of the
    picture), "high" ones hang from the sky (their bottom is the bottom of the picture). The game cuts off the rest."""
    H = 760
    rnd = random.Random(11)
    IRON, IRON2, ROPE, DARKW, LEAF, LEAF2 = "#8d99a6", "#66717d", "#c9a66b", "#6b4426", "#5d9b3c", "#3f7429"

    def straw(p, x, y, w, h, n):
        for _ in range(n):
            a, b = rnd.uniform(x + 3, x + w - 14), rnd.uniform(y + 4, y + h - 5)
            p.line([(a, b), (a + rnd.uniform(6, 12), b + rnd.uniform(-3, 3))], rnd.choice(["#d1a634", "#f5d873", "#c4982c"]), 2)

    def bale(p, x, y, w, h):
        p.rect(x, y, w, h, "#b98c2a", 7)
        p.rect(x + 2, y + 1, w - 4, h - 5, HAY, 7)
        straw(p, x, y, w, h, 26)
        for k in (x + w * .28, x + w * .7):
            p.line([(k, y + 1), (k, y + h - 3)], "#a03c28", 3)

    def ear(p, x, y, w=44, h=104, up=False):                 # an ear of corn, hanging or standing
        p.oval(x, y, w, h, "#f2c230")
        for r in range(9):
            for c in range(4):
                p.oval(x + 5 + c * (w - 10) / 4, y + 9 + r * (h - 18) / 9, (w - 10) / 4 - 1, (h - 18) / 9 - 1, "#ffdc5e")
        a, b = (y + h, y + h * .35) if up else (y - 4, y + h * .6)
        p.poly([(x + w / 2, a), (x - 7, (a + b) / 2), (x + 2, b), (x + w * .42, (a + b) / 2)], LEAF)
        p.poly([(x + w / 2, a), (x + w + 7, (a + b) / 2), (x + w - 2, b), (x + w * .58, (a + b) / 2)], LEAF2)

    def chain(p, x, y0, y1):
        for y in range(int(y0), int(y1), 13):
            p.rect(x - 4, y, 8, 15, IRON2, 4)
            p.rect(x - 1.5, y + 3, 3, 9, "#2a3038", 1)

    pics = {}
    # ----- standing on the ground
    p = pics["low-0"] = Pic(110, H)                          # silo
    p.rect(6, 48, 98, H, "#a93a2e")
    p.rect(6, 48, 22, H, "#c65546")
    p.rect(80, 48, 24, H, "#7f261d")
    for y in range(76, H, 44):
        p.rect(6, y, 98, 5, "#e9dfcf")
    p.d.pieslice((2 * BIG, 0, 108 * BIG, 104 * BIG), 180, 360, fill="#c9d1d9")
    p.d.pieslice((2 * BIG, 0, 50 * BIG, 104 * BIG), 180, 270, fill="#e6ebef")
    p.rect(2, 48, 106, 7, IRON2, 3)
    p.rect(48, 0, 14, 8, IRON2, 3)
    p = pics["low-1"] = Pic(110, H)                          # windmill
    for y in range(110, H, 74):
        g = min(48, 12 + (y - 60) * .06)
        q = min(48, 12 + (y + 14) * .06)
        p.line([(55 - g, y), (55 + q, y + 74)], IRON2, 4)
        p.line([(55 + g, y), (55 - q, y + 74)], IRON2, 4)
        p.line([(55 - g, y), (55 + g, y)], IRON, 5)
    p.line([(47, 60), (47 - 36, 660), (11, H)], DARKW, 9)
    p.line([(63, 60), (63 + 36, 660), (99, H)], WOOD, 9)
    for k in range(10):
        a = k * math.pi / 5
        c, s2 = math.cos(a), math.sin(a)
        p.poly([(55 + c * 12 - s2 * 3, 55 + s2 * 12 + c * 3), (55 + c * 52 - s2 * 11, 55 + s2 * 52 + c * 11), (55 + c * 52 + s2 * 7, 55 + s2 * 52 - c * 7), (55 + c * 12 + s2 * 2, 55 + s2 * 12 - c * 2)], "#e4e9ee" if k % 2 else "#b9c3cd")
    p.oval(43, 43, 24, 24, "#c23a2c")
    p = pics["low-2"] = Pic(110, H)                          # giant corn stalk
    p.rect(46, 40, 18, H, LEAF)
    p.rect(46, 40, 6, H, "#86bf58")
    for y in range(120, H, 64):
        p.rect(44, y, 22, 5, LEAF2, 2)
    for i, y in enumerate(range(60, H, 128)):
        d = 1 if i % 2 else -1
        p.poly([(55, y + 70), (55 + d * 30, y + 8), (55 + d * 54, y + 20), (55 + d * 50, y + 62), (55 + d * 34, y + 36)], LEAF2)
        p.poly([(55, y + 120), (55 - d * 26, y + 70), (55 - d * 53, y + 84), (55 - d * 48, y + 124), (55 - d * 30, y + 98)], LEAF)
        ear(p, 55 + d * 4 if d > 0 else 12, y + 40, 40, 92, True)
    for k in range(-4, 5):
        p.line([(55, 58), (55 + k * 7, 4 + abs(k) * 4)], "#d9b45a", 4)
    p = pics["low-3"] = Pic(110, H)                          # water tower
    for x0, x1 in ((22, 8), (88, 102), (55, 55)):
        p.line([(x0, 120), (x1, H)], IRON2, 8)
    for y in range(190, H, 92):
        p.line([(17, y), (93, y)], IRON, 5)
        p.line([(18, y), (92, y + 92)], IRON2, 3)
        p.line([(92, y), (18, y + 92)], IRON2, 3)
    p.oval(3, 96, 104, 44, "#8fa9bd")
    p.rect(3, 34, 104, 84, "#a9c4d8", 6)
    p.rect(3, 34, 26, 84, "#cfe0ec", 6)
    p.rect(3, 72, 104, 14, "#c23a2c")
    p.poly([(0, 38), (55, 2), (110, 38)], "#c23a2c")
    p.poly([(0, 38), (55, 2), (40, 38)], "#dd5b4b")
    p = pics["low-4"] = Pic(110, H)                          # stacked hay
    for i, y in enumerate(range(0, H, 58)):
        bale(p, 3 + (i % 3) * 3, y, 98, 58)
    p = pics["low-5"] = Pic(110, H)                          # ladder with a hen on it
    p.line([(16, 40), (16, H)], DARKW, 13)
    p.line([(94, 40), (94, H)], WOOD, 13)
    for y in range(66, H, 48):
        p.rect(12, y, 86, 12, "#b9814e", 4)
        p.rect(12, y + 9, 86, 3, DARKW, 2)
    p.oval(26, 22, 56, 44, "#fbf7ee")
    p.oval(60, 2, 28, 28, "#fbf7ee")
    p.poly([(26, 40), (14, 14), (34, 26)], "#e3dccb")
    p.oval(68, -3, 10, 12, RED)
    p.poly([(86, 13), (99, 18), (86, 22)], BEAK)
    p.oval(76, 11, 6, 6, INK)
    p.oval(36, 34, 30, 20, "#e3dccb")
    p = pics["low-6"] = Pic(110, H)                          # scarecrow on a tall post
    p.rect(47, 60, 16, H, WOOD)
    p.rect(47, 60, 5, H, "#a9744a")
    p.rect(4, 96, 102, 11, DARKW, 4)
    p.poly([(8, 92), (102, 92), (100, 118), (80, 116), (84, 190), (26, 190), (30, 116), (10, 118)], "#3f6fa8")
    p.rect(46, 92, 8, 98, "#355e90")
    p.rect(60, 136, 16, 18, "#d9a441", 2)
    for x in (4, 98):
        for k in range(4):
            p.line([(x + 4, 104), (x - 4 + k * 5, 128)], HAY, 3)
    p.oval(30, 32, 50, 56, "#e3c58d")
    p.poly([(12, 38), (98, 38), (82, 28), (72, 2), (38, 2), (28, 28)], "#7a4a24")
    p.rect(30, 26, 50, 6, "#c23a2c")
    p.oval(40, 50, 8, 10, INK)
    p.oval(62, 50, 8, 10, INK)
    p.poly([(55, 60), (50, 68), (60, 68)], "#e2762b")
    p.line([(42, 74), (50, 79), (60, 79), (68, 74)], INK, 3)
    p = pics["low-7"] = Pic(110, H)                          # sunflower
    p.rect(48, 60, 14, H, LEAF)
    p.rect(48, 60, 5, H, "#86bf58")
    for i, y in enumerate(range(130, H, 86)):
        d = 1 if i % 2 else -1
        p.poly([(55, y + 48), (55 + d * 22, y + 2), (55 + d * 53, y + 4), (55 + d * 40, y + 38)], LEAF2 if i % 3 else LEAF)
    for k in range(16):
        a = k * math.pi / 8
        c, s2 = math.cos(a), math.sin(a)
        p.poly([(55 + c * 20 - s2 * 11, 55 + s2 * 20 + c * 11), (55 + c * 54, 55 + s2 * 54), (55 + c * 20 + s2 * 11, 55 + s2 * 20 - c * 11)], "#ffcf33" if k % 2 else "#f2ae1c")
    p.oval(28, 28, 54, 54, "#5b3517")
    p.oval(36, 36, 38, 38, "#7a4a24")
    # ----- hanging from the sky
    p = pics["high-0"] = Pic(110, H)                         # hay bales on ropes
    for x in (24, 86):
        p.line([(x, 0), (x, H - 20)], ROPE, 7)
    for i, y in enumerate(range(H - 60, -60, -92)):
        bale(p, 5, y, 100, 60)
        p.line([(24, y - 2), (24, y + 58)], ROPE, 7)
        p.line([(86, y - 2), (86, y + 58)], ROPE, 7)
    p = pics["high-1"] = Pic(110, H)                         # lanterns on a chain
    chain(p, 55, 0, H - 100)
    for y in range(H - 104, -104, -150):
        p.oval(4, y + 4, 102, 100, "#ffd45e30")
        p.poly([(24, y + 24), (86, y + 24), (66, y + 2), (44, y + 2)], "#c23a2c")
        p.rect(28, y + 24, 54, 62, "#ffe48a", 8)
        p.oval(42, y + 34, 26, 44, "#fff8d8")
        for x in (28, 53, 78):
            p.rect(x, y + 24, 4, 62, "#3a2c22")
        p.rect(20, y + 84, 70, 14, "#c23a2c", 5)
    p = pics["high-2"] = Pic(110, H)                         # cowbells
    p.line([(55, 0), (55, H - 80)], ROPE, 9)
    for y in range(H - 112, -112, -124):
        p.rect(38, y - 6, 34, 18, "#a03c28", 5)
        p.poly([(34, y + 8), (76, y + 8), (104, y + 90), (6, y + 90)], "#d9a52e")
        p.poly([(38, y + 8), (50, y + 8), (34, y + 90), (14, y + 90)], "#f4cd62")
        p.rect(4, y + 86, 102, 10, "#b5811c", 4)
        p.oval(42, y + 88, 26, 22, "#7c5312")
    p = pics["high-3"] = Pic(110, H)                         # sausages
    p.line([(55, 0), (55, 40)], ROPE, 6)
    for i, y in enumerate(range(H - 118, -118, -112)):
        for x, c, c2 in ((8, "#b5483a", "#d87362"), (57, "#a23d31", "#c9604f")):
            p.rect(x, y, 45, 112, c, 22)
            p.rect(x + 8, y + 14, 9, 80, c2, 5)
        p.oval(44, y - 9, 22, 18, ROPE)
    p = pics["high-4"] = Pic(110, H)                         # corn hung up to dry
    p.line([(55, 0), (55, H - 70)], ROPE, 8)
    for y in range(H - 118, -118, -104):
        ear(p, 6, y + 6, 44, 104)
        ear(p, 60, y + 6, 44, 104)
        p.rect(34, y, 42, 12, "#a03c28", 5)
    p = pics["high-5"] = Pic(110, H)                         # milk cans on a chain
    chain(p, 55, 0, H - 90)
    for y in range(H - 128, -128, -144):
        p.d.arc((30 * BIG, (y - 8) * BIG, 80 * BIG, (y + 40) * BIG), 180, 360, fill=IRON2, width=6 * BIG)
        p.rect(28, y + 10, 54, 14, "#c9d1d9", 5)
        p.poly([(34, y + 22), (76, y + 22), (102, y + 52), (8, y + 52)], "#aab5bf")
        p.rect(8, y + 48, 94, 78, "#b7c1cb", 8)
        p.rect(14, y + 50, 16, 72, "#e3e9ee", 6)
        for q in (y + 60, y + 108):
            p.rect(8, q, 94, 6, IRON2, 2)
    p = pics["high-6"] = Pic(110, H)                         # horseshoes
    p.line([(55, 0), (55, H - 100)], ROPE, 8)
    for y in range(H - 104, -104, -112):
        p.d.arc((8 * BIG, (y - 6) * BIG, 102 * BIG, (y + 100) * BIG), -40, 220, fill="#7d8894", width=20 * BIG)
        p.d.arc((11 * BIG, (y - 3) * BIG, 99 * BIG, (y + 96) * BIG), -40, 220, fill="#a9b4bf", width=7 * BIG)
        for a in (0, 45, 90, 135, 180):
            c, s2 = math.cos(math.radians(a)), math.sin(math.radians(a))
            p.oval(52 + c * 37, y + 44 + s2 * 41, 6, 6, INK)
    p = pics["high-7"] = Pic(110, H)                         # rope with a bucket of apples
    p.line([(55, 0), (55, H - 116)], ROPE, 12)
    for y in range(6, H - 130, 22):
        p.line([(50, y + 10), (60, y)], "#8f7040", 3)
    for y in range(60, H - 260, 170):
        p.rect(30, y, 50, 40, WOOD, 6)
        p.oval(38, y + 4, 34, 32, "#c9d1d9")
        p.oval(48, y + 13, 14, 14, IRON2)
    p.d.arc((14 * BIG, (H - 134) * BIG, 96 * BIG, (H - 20) * BIG), 180, 360, fill=IRON2, width=6 * BIG)
    for x, y in ((18, 92), (40, 100), (62, 94), (30, 84), (54, 82)):
        p.oval(x, H - y, 32, 30, RED)
        p.oval(x + 7, H - y + 5, 9, 8, "#f28b7d")
    p.poly([(6, H - 76), (104, H - 76), (92, H - 1), (18, H - 1)], "#a9744a")
    for x in (28, 48, 68):
        p.line([(x, H - 74), (x + 2, H - 3)], DARKW, 2)
    p.rect(7, H - 66, 96, 8, IRON2, 2)
    p.rect(14, H - 22, 82, 8, IRON2, 2)
    for n, q in pics.items():
        q.save(os.path.join(out, f"post-{n}.png"))


def mirrored(out):
    """Coop Invaders: hens and the flying pig looking left"""
    from PIL import ImageOps
    for n in ("hen-0", "hen-1", "hen-2", "hen-3", "fly-up"):
        ImageOps.mirror(Image.open(os.path.join(out, n + ".png"))).save(os.path.join(out, n + "-l.png"))


def main(out):
    p = lambda n: os.path.join(out, n + ".png")
    shape(p("disc"), 96, 96, lambda d: d.ellipse((4, 4, 96 * BIG - 5, 96 * BIG - 5), fill=255))
    shape(p("flag"), 64, 64, lambda d: (d.rectangle((14 * BIG, 4 * BIG, 20 * BIG, 60 * BIG), fill=255), poly([(20, 6), (56, 20), (20, 34)])(d)))
    # an egg: a wide bottom and a narrow top
    egg = [(48 + 38 * math.sin(t) * (1 - 0.16 * math.cos(t)), 57 - 50 * math.cos(t)) for t in [k * math.pi / 60 for k in range(120)]]
    shape(p("egg"), 96, 112, poly(egg))
    farm(out)
    posts(out)
    mirrored(out)
    backdrop(os.path.join(out, "farm.jpg"))
    font = ImageFont.truetype(DEJAVU, 100 * BIG)
    def glyph(ch, w, h):
        def draw(d):
            l, t, r, b = d.textbbox((0, 0), ch, font=font)
            d.text(((w * BIG - (r - l)) / 2 - l, (h * BIG - (b - t)) / 2 - t), ch, font=font, fill=255)
        return draw
    for n, ch in zip("kqrbnp", "♚♛♜♝♞♟"):
        shape(p("chess-" + n), 104, 104, glyph(ch, 104, 104))
    for n, ch in enumerate("♠♥♦♣"):
        shape(p(f"suit-{n}"), 100, 110, glyph(ch, 100, 110))
    # the pointer: a white arrow with a dark edge, its tip at 4,4
    im = Image.new("RGBA", (48 * BIG, 64 * BIG), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(x * BIG, y * BIG) for x, y in [(4, 4), (4, 48), (14, 39), (21, 56), (29, 52), (22, 36), (36, 36)]]
    d.line(pts + pts[:2], fill=(10, 14, 20, 255), width=6 * BIG, joint="curve")
    d.polygon(pts, fill=(255, 255, 255, 255))
    im.resize((48, 64), Image.LANCZOS).save(p("pointer"))
    print("wrote the game pictures to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "channels/roku-ai-ui/images")
