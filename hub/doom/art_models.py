"""The barnyard cast. Every function returns a list of parts for one pose."""
import numpy as np
from art_render import ball, limb, move, rot

WHITE, BLACK, SKIN = "F2EEE2", "2A2420", "C98F6B"
sn = lambda d: float(np.sin(np.radians(d)))


def walk(step):                 # step 0..3 -> left / right foot forward and up
    a = [1, 0, -1, 0][step]
    return a


def flash(b, d, r, a="FFC040", c="FFFFE0", seed=1, b2="FF8020"):   # a burst of light with points
    g = np.random.default_rng(seed)
    b, d = np.array(b, float), np.array(d, float)
    out = [ball(b, r * .62, c, glow=1)]
    for k in range(9):
        t = k * .698 + g.random() * .5
        v = np.array([np.cos(t), np.sin(t), 0]) * r * (1.1 + g.random() * .7)
        out.append(limb(b - d, b - d + v, r * .5, .5, a if k % 2 else b2, glow=1))
    return out


def fork(a, b, glow=0):         # a pitchfork from a to b (tines at b)
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.cross(d, [0, 0, 1.0])
    if np.linalg.norm(side) < .3:
        side = np.array([1.0, 0, 0])
    side /= np.linalg.norm(side)
    n = b - d * 9
    out = [limb(a, n, .9, .9, "9A6A35"), limb(n - side * 4, n + side * 4, .8, .8, "9AA0A8")]
    for k in (-4, 0, 4):
        out.append(limb(n + side * k, b + side * k, .75, .4, "C8CED6" if not glow else "FFD060", glow=glow))
    if glow:
        out += flash(b, d, 5)
    return out


def gun(a, b, glow=0):          # a double-barrelled shotgun
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    m = a + d * 9
    out = [limb(a, m, 2, 1.5, "7A4A22"), limb(m, b, 1.5, 1.4, "6A7078"), limb(m + [0, 1.4, 0], b + [0, 1.4, 0], .9, .9, "8A9098")]
    if glow:
        out += flash(b + d * 3, d, 6)
    return out


def person(step=0, hands=None, lean=0, skin=SKIN, shirt=("B03028", ("plaid", "E8D8C0", 2.2)), pants="2A34C8", boots="3A2A1C",
           head=None, mouth=0, bib=True, stuffed=False):
    a = walk(step)
    out = []
    for s in (-1, 1):
        f = a * s
        foot = np.array([s * 5, 2.2 + max(0, f) * 1.5, f * 7.0])
        knee = np.array([s * 5.2, 14, f * 4 + 2.0])
        hip = np.array([s * 4, 25.0, 0])
        out += [limb(hip, knee, 4.4, 3.6, pants), limb(knee, foot + [0, 5, 0], 3.6, 3.2, pants),
                ball(foot + [0, .6, 2], (3.6, 3, 5.6), boots)]
        if stuffed:
            out += [ball(foot + [0, 4, 0], (4.6, 2, 4.6), "E8C860", pat=("straw", "A88030"))]
    col, pat = shirt
    out += [ball((0, 27, 0), (8, 5.5, 6), pants), ball((0, 36, 0), (8.8, 9.5, 6.4), col, pat=pat)]
    if bib:
        out += [ball((0, 33, 2), (6.4, 7.5, 5.4), pants), limb((-5, 38, 5), (-6, 45, 1), 1.1, 1.1, pants), limb((5, 38, 5), (6, 45, 1), 1.1, 1.1, pants),
                ball((-4.6, 38, 6.4), 1, "F0C840"), ball((4.6, 38, 6.4), 1, "F0C840")]
    hands = hands or [(-11, 25, 4), (11, 25, 4)]
    for s, h in zip((-1, 1), hands):
        sh, h = np.array([s * 8.5, 42.0, 0]), np.array(h, float)
        el = (sh + h) / 2 + np.array([s * 3.0, -3, -2])
        out += [limb(sh, el, 3.5, 3, col, pat=pat), limb(el, h, 3, 2.5, col, pat=pat), ball(h, 2.7, skin)]
        if stuffed:
            out += [ball(h, (3.4, 3.4, 3.4), "E8C860", pat=("straw", "A88030"))]
    out += head(mouth)
    return move(out, rot(lean), about=(0, 0, 0)) if lean else out


def hat(y, col="E2BE62", band="A02820", tilt=0):
    h = [ball((0, y, 0), (10.5, 1.5, 10), col, pat=("straw", "B88C38")), ball((0, y + 3, 0), (5.6, 5, 5.6), col, pat=("straw", "C89C44")),
         ball((0, y + 1.4, 0), (6, 1.4, 6), band)]
    return move(h, rot(tilt, 0, 4), about=(0, y, 0))


def farmer_head(m):
    h = [ball((0, 51, 0), (5.4, 6.2, 5.6), "A9A878"), ball((0, 47.2, 1.8), (4.4, 3 + m, 4.2), "D8D0C0"), ball((0, 50.6, 5.6), (1.5, 1.5, 1.6), "B88868"),
         ball((-2.3, 52.2, 4.8), 1.25, "FF3018", glow=1), ball((2.3, 52.2, 4.8), 1.25, "FF3018", glow=1), limb((0, 44, 0), (0, 48, 0), 3, 3, "A9A878")]
    if m:
        h.append(ball((0, 47.4, 5), (2, 1 + m * .6, 1.6), "401008"))
    return h + hat(55.5)


def farmer(step=0, act="", fire=0):
    if act == "aim":
        p = person(step, [(-3, 33, 10), (6, 36, 6)], head=farmer_head, mouth=1 + fire)
        return p + fork((9, 38, -4), (-3, 34, 25), fire)
    if act == "pain":
        return person(0, [(-13, 36, 5), (13, 40, 3)], lean=-14, head=farmer_head, mouth=2.4) + fork((14, 20, 4), (13, 58, 0))
    return person(step, [(-11, 26, 4), (11, 30, 6)], head=farmer_head) + fork((11, 8, 6), (12, 60, 5))


def sack_head(m):
    h = [ball((0, 51, 0), (6, 6.6, 6), "C8A468", pat=("straw", "B08C50")), ball((0, 44.6, 0), (5.6, 1.8, 5.2), "E8C860", pat=("straw", "A88030")),
         ball((-2.4, 52, 5.2), (1.7, 1.9, 1.3), "181008"), ball((2.4, 52, 5.2), (1.7, 1.9, 1.3), "181008"),
         ball((-2.4, 52, 6.3), .8, "FFB020", glow=1), ball((2.4, 52, 6.3), .8, "FFB020", glow=1)]
    for k in range(-3, 4):
        h.append(ball((k * 1.2, 47.6 + abs(k) * .45 - m * .4, 5.2 - abs(k) * .25), (.45, 1.1 + m * .5, .6), "201008"))
    return h + hat(56, "6A4A2A", "2A1A10")


SCARE = dict(shirt=("4A6A38", ("plaid", "8A9A50", 2.6)), pants="6A4A30", stuffed=True, bib=False, head=sack_head, skin="E8C860")


def scarecrow(step=0, act="", fire=0):
    if act == "aim":
        return person(step, [(-3, 35, 11), (5, 36, 5)], mouth=1, **SCARE) + gun((7, 38, -3), (-2, 35, 23), fire)
    if act == "pain":
        return person(0, [(-15, 42, 2), (15, 44, 2)], lean=-14, mouth=2.5, **SCARE)
    return person(step, [(-5, 30, 9), (9, 27, 5)], **SCARE) + gun((12, 24, 3), (-9, 36, 11))


def chicken(step=0, act="", t=0, col=WHITE, pat=None):
    a = walk(step)
    out = []
    for s in (-1, 1):
        f = a * s
        foot = np.array([s * 6, 1.4 + max(0, f) * 3, 1 + f * 7.0])
        out += [limb((s * 5, 22, 0), (s * 6.2, 12, -2 + f * 3), 4, 1.8, col), limb((s * 6.2, 12, -2 + f * 3), foot, 1.5, 1.3, "E8A020")]
        for k in (-3.4, 0, 3.4):
            out.append(limb(foot, foot + [k, -.4, 6 - abs(k) * .4], 1.2, .6, "E8A020"))
        out.append(limb(foot, foot + [0, 0, -3], 1, .6, "E8A020"))
    out += [ball((0, 29, -1), (12, 12, 13), col, pat=pat), ball((0, 33, 4), (9.5, 10, 9), col, pat=pat), limb((0, 38, 3), (0, 49, 4), 7, 5.4, col)]
    for k in range(-2, 3):
        out.append(limb((k * 2, 34, -11), (k * 4.4, 46 - abs(k) * 2, -20), 2.6, 1.2, ["C8C0B0", "8A3018"][k % 2]))
    y = 53
    out += [ball((0, y, 5), (5.8, 6, 5.8), col), limb((0, y - .5, 9), (0, y - 1.6, 16), 2.6, .5, "F0A820")]
    op = 3.2 if act in ("throw", "pain") else 0
    if op:
        out += [limb((0, y - 3, 8.6), (0, y - 3.4 - op, 14), 2, .5, "D88810"), ball((0, y - 3, 9.5), (1.7, 1.6, 2), "501008")]
    out += [ball((-1.4, y - 6.5, 10), (1.5, 2.8, 1.4), "D02018"), ball((1.4, y - 6.5, 10), (1.5, 2.8, 1.4), "D02018")]
    for k, r in ((0, 2.4), (3, 2.9), (6, 2.6), (-3, 1.8)):
        out.append(ball((0, y + 6 - abs(k - 2) * .3, 4 - k + 2), (1.3, r + .8, r), "D82018"))
    for s in (-1, 1):
        out += [ball((s * 4.4, y + 1.4, 8), 1.7, "FF2810", glow=1), ball((s * 4.6, y + 1.4, 9.5), .7, "FFF090", glow=1),
                limb((s * 1.8, y + 3, 10), (s * 5.8, y + 4.6, 7), .9, .9, "A01810")]
    up = {"": 0, "pain": 60, "throw": [70, 115, 20][int(t)]}[act]
    for s in (-1, 1):
        lift = up if (act != "throw" or s == 1) else 25
        w = [ball((s * 14, 28, 0), (3, 10, 8), col, R=rot(0, 0, s * 6), pat=pat)]
        for k in range(4):
            w.append(limb((s * 14.6, 24, -5 + k * 3.2), (s * 15.4, 15.5 + k, -7 + k * 3.4), 2.1, 1, "D0C8B8"))
        out += move(w, rot(0, 0, s * lift), about=(s * 10, 37, 0))
    if act == "throw" and t < 2:
        out += move(fire_egg(), t=(17 + t * 3, 52 + t * 8, 4), s=1)
    return out


def fire_egg(flip=0):
    r = np.random.default_rng(3 + flip)
    out = [ball((0, 0, 0), (3.6, 4.6, 3.6), "FFF4D8", glow=.6)]
    for _ in range(9):
        v = r.normal(0, 1, 3)
        v /= np.linalg.norm(v)
        out.append(limb(v * 3, v * 4.2 + [0, 3 + r.random() * 3, 0], 1.9, .5, ["FF9018", "FFD040", "F05010"][r.integers(3)], glow=1))
    return out


def hog(step=0, act="", t=0):
    a = walk(step)
    pink, dark = "D88078", "A85850"
    out = [ball((0, 27, -6), (15, 14.5, 17), pink, pat=("spots", "B86860", 1)), ball((0, 32, 4), (14.5, 14, 13), pink)]
    for s in (-1, 1):
        for z, f in ((9, a * s), (-14, -a * s)):
            foot = np.array([s * 9.5, 2.0 + max(0, f) * 2.5, z + f * 7])
            out += [limb((s * 9, 20, z), foot + [0, 4, 0], 6, 3.6, pink), ball(foot, (3.8, 2.8, 4.2), "3A2A22")]
    r = np.random.default_rng(2)
    for k in range(11):                                       # bristles
        out.append(limb((r.normal(0, 1.5), 41 - k * .5, 6 - k * 2.6), (r.normal(0, 3), 49 - k * .6, 3 - k * 2.8), 1.2, .4, "5A2A20"))
    out.append(limb((0, 32, -22), (4, 36, -26), 1.4, .8, pink))
    jaw = {"": 1, "bite": [4, 9, 2][int(t)], "pain": 6}[act]
    zf = {"": 0, "bite": [1, 5, 7][int(t)], "pain": -4}[act]
    hd = [ball((0, 36, 15), (11, 10.5, 9.5), pink), limb((0, 34, 20), (0, 33.5, 27), 6.4, 5.4, pink), ball((0, 33.6, 31), (5.6, 4.6, 2.2), "E8A098"),
          ball((-2, 33.8, 33), (1.1, 1.6, .7), "501818"), ball((2, 33.8, 33), (1.1, 1.6, .7), "501818"),
          limb((0, 28 - jaw * .4, 17), (0, 27 - jaw, 27), 5.4, 3.6, dark), ball((0, 29.4 - jaw * .4, 24), (4.8, 1 + jaw * .35, 5.4), "4A0C0C")]
    for s in (-1, 1):
        hd += [limb((s * 5, 28 - jaw * .6, 26), (s * 8, 37 - jaw * .3, 29), 1.7, .5, "F4ECD0"), ball((s * 5.4, 40, 22), 2, "FFE020", glow=1),
               ball((s * 5.5, 40, 23.6), .9, "C01000", glow=1), limb((s * 2, 41.6, 24), (s * 8.4, 44, 19), 1.3, 1.3, dark),
               ball((s * 9.4, 45, 12), (3.4, 6.2, 2), dark, R=rot(20, 0, -s * 30))]
        for k in range(3):
            hd.append(ball((s * (1 + k * 1.4), 29.8 - jaw, 27.5 - k), (.7, 1.5, .7), "F4ECD0"))
    return out + move(hd, rot(-8 if act == "bite" else 0), t=(0, 0, zf), about=(0, 34, 6))


def pumpkin(act="", t=0):
    c = "F07810"
    op = {"": 2 + t, "bite": 5, "pain": 3}[act]
    out = [ball((0, 0, 0), (13, 11, 12.5), c, pat=("ribs", "C05008")), limb((0, 10, 0), (2, 15.5, -1), 1.9, 1.3, "4A7A28"),
           ball((0, -3.4, 9.6), (7.6, op, 4), "FFD030", glow=1), ball((0, .4, 11.6), (1.3, 1.6, 1.6), "FFD030", glow=1)]
    for s in (-1, 1):
        out += [ball((s * 5.2, 3.6, 9.6), (3, 2.4, 2.8), "FFE040", R=rot(0, 0, s * 24), glow=1), limb((s * 1.8, 5.2, 11.5), (s * 8.6, 8.2, 8), 1.3, 1.1, "A04008")]
    for k, y in ((-4, 1), (0, 1), (4, 1), (-2, -1), (2, -1)):
        out.append(ball((k, -3.4 + y * op * .75, 12.4 - abs(k) * .3), (1.2, 1.4, 1), c))
    r = np.random.default_rng(int(t) + 5)
    for _ in range(26):
        a = r.random() * 360
        b = r.random() * 12
        out.append(limb((sn(a) * b, 5 - b * .2, -8 + r.random() * 4), (sn(a) * b * 1.1, 15 + r.random() * 13 - b * .5, -13 - r.random() * 6), 3.4, .7,
                        ["FF8018", "FFC830", "F04810", "FFE880"][r.integers(4)], glow=1))
    return out


def cowhead(act="", t=0):
    w = WHITE
    op = {"": 1.5, "spit": [3, 8, 12][int(t)], "pain": 6}[act]
    out = [ball((0, 0, 0), (26, 27, 24), w, pat=("spots", BLACK, 2.2)), ball((0, -11, 17), (19, 12.5, 13), "E0A098"),
           ball((0, -17 - op * .5, 16), (15, 6 + op * .4, 11), "C88880"), ball((0, -14 - op * .3, 24), (12, op, 6), "3A0808")]
    for s in (-1, 1):
        out += [ball((s * 7, -7, 29), (3, 2.6, 2), "502020"), ball((s * 11, 8, 19.5), (6.2, 6.6, 5), "FFF0C0", glow=.5),
                ball((s * 10.6, 7.4, 24), (2.8, 3.8, 1.6), "D01808", glow=1), ball((s * 10.6, 7.4, 25.4), (1.1, 2.8, .8), "200000"),
                limb((s * 4, 13, 24), (s * 18, 18, 17), 2.4, 2, BLACK), limb((s * 14, 20, 0), (s * 27, 27, 2), 5, 4, "E8DCB8"),
                limb((s * 27, 27, 2), (s * 30, 40, 8), 4, .8, "D8C898"), ball((s * 29, 10, -2), (8.5, 4.6, 3), BLACK, R=rot(0, 0, -s * 22)),
                ball((s * 5, -10 - op * .1, 28), (1.6, 2.4, 1), "F8F0D8")]
    for k in range(-2, 3):
        out.append(limb((k * 2.5, 24, 6), (k * 3.6, 30 - abs(k), 14), 2.6, 1, BLACK))
    if act == "spit" and t >= 1:
        out += [ball((0, -14, 30), 4 + 3 * (t - 1), "B8FF60", glow=1), ball((0, -14, 33), 2 + 2 * (t - 1), "F8FFE0", glow=1)]
    r = np.random.default_rng(3)
    for k in range(7):                                       # ragged neck
        out.append(limb(((k - 3) * 5, -20, -6), ((k - 3) * 5.6 + r.normal(), -30 - r.random() * 5, -8), 3.4, 1, "B02018"))
    return out


def bull(step=0, act="", t=0, hide="7A3A20", cyber=False):
    a = walk(step)
    out = []
    for s in (-1, 1):
        f = a * s
        foot = np.array([s * 8.5, 2.6 + max(0, f) * 2, f * 9.0])
        knee = np.array([s * 9.5, 18, 5 + f * 4])
        hock = np.array([s * 8.5, 10, -3 + f * 7])
        if cyber and s == 1:
            out += [limb((s * 6, 32, 0), knee, 5, 4, "808890"), limb(knee, foot + [0, 4, 0], 3, 3, "A8B0B8"), limb(knee + [2.6, 0, -2], foot + [3, 5, -3], 1.2, 1.2, "C83020"),
                    ball(foot, (6, 3.4, 7.5), "606870")]
        else:
            out += [limb((s * 6, 32, 0), knee, 8, 5.4, "5A2A18"), limb(knee, hock, 5, 3.4, "5A2A18"), limb(hock, foot, 3.4, 3.6, "5A2A18"), ball(foot, (4.8, 3.2, 5.6), "1C1612")]
    out += [ball((0, 34, 0), (10, 7, 8), "5A2A18"), ball((0, 45, 0), (12.5, 13, 9), hide), ball((-6, 50, 5), (7, 5.6, 5), hide), ball((6, 50, 5), (7, 5.6, 5), hide),
            limb((-12, 56, -2), (12, 56, -2), 6.4, 6.4, hide)]
    pose = {"": [(-19, 33, 6), (19, 33, 6)], "throw": [[(-18, 36, 4), (20, 74, -2)], [(-18, 34, 0), (20, 66, 10)], [(-16, 34, 2), (8, 36, 18)]][int(t)],
            "pain": [(-22, 58, 6), (22, 60, 6)]}[act]
    for s, h in zip((-1, 1), pose):
        sh, h = np.array([s * 14.0, 56, 0]), np.array(h, float)
        el = (sh + h) / 2 + np.array([s * 5.0, -2, -4])
        if cyber and s == -1:
            b = np.array([-17, 44, 26.0])
            out += [limb(sh, (-19, 46, -2), 5, 5, hide), limb((-19, 46, -4), b, 5, 5.4, "808890", pat=("bands", "505860", 6)), ball(b, (4, 4, 2), "101010")]
            if act == "throw":
                out += flash(b + [0, 0, 3], [0, 0, 1], 8)
            continue
        out += [limb(sh, el, 5.6, 4.6, hide), limb(el, h, 4.8, 3.6, hide), ball(h, 4.4, "2A1A14")]
        if act == "throw" and s == 1 and t < 2:
            out += [ball(h + [0, 5, 2], 5.4, "70E030", glow=1), ball(h + [0, 5, 5], 3.4, "E8FFB0", glow=1)]
    y = 65 if act != "pain" else 67
    out += [ball((0, y, 4), (7.4, 7.6, 7), hide), limb((0, y - 2, 8), (0, y - 5, 14), 5.4, 4.6, "4A2014"), ball((0, y - 5, 17), (4.6, 3.6, 2.4), "C89080"),
            ball((0, y - 8.6, 17.6), (2.2, 2.2, .7), "F0C840"), ball((0, y - 8.2, 17.4), (1.2, 1.2, 1.4), "4A2014"),
            ball((0, y + 6, 5), (5, 3, 5), "2A140C")]
    for s in (-1, 1):
        out += [limb((s * 5, y + 5, 3), (s * 14, y + 8, 4), 2.8, 2.2, "E8DCB8"), limb((s * 14, y + 8, 4), (s * 16, y + 17, 9), 2.2, .5, "F4ECD0"),
                ball((s * 3.6, y + 1, 10.4), 1.6, "FFD010", glow=1), limb((s * 1, y + 2, 12), (s * 6, y + 4.6, 9), 1.1, 1.1, "2A140C"),
                ball((s * 10, y + 2, 1), (4.4, 2.2, 1.6), hide, R=rot(0, 0, -s * 20)), ball((s * 1.8, y - 5, 19), (.9, 1, .6), "300808")]
    return out


def henspider(step=0, act="", t=0):
    out = []
    for i, (x, z) in enumerate([(-1, 1), (1, 1), (-1, -1), (1, -1), (-1, 0), (1, 0)]):
        up = 5 if (i + step) % 3 == 0 and act == "" else 0
        hip, knee, foot = np.array([x * 20, 34, z * 12.0]), np.array([x * 48, 52 + up, z * 26.0]), np.array([x * 62, 3 + up, z * 36.0])
        out += [limb(hip, knee, 5, 4, "707880"), limb(knee, foot, 4, 2.4, "98A0A8"), ball(knee, 6, "C83020"), ball(foot, (5, 3, 6), "404850")]
    out += [ball((0, 34, 0), (30, 9, 24), "606870", pat=("bands", "484E56", 8))]
    out += move([p for p in chicken(0, "pain" if act else "", 0)[14:]], t=(0, 24, 0), s=1.45, about=(0, 26, 0))
    b = np.array([0, 30, 34.0])
    out += [limb((0, 32, 10), b, 6, 5, "505860", pat=("bands", "888E96", 5)), ball(b, (3.4, 3.4, 1.6), "101010")]
    if act == "fire":
        out += flash(b + [0, 0, 3], [0, 0, 1], 9 + 3 * t, seed=t + 1)
    return out


def cow(step=0, act="", t=0):          # the hero
    def head(m):
        h = [ball((0, 51, 0), (6.2, 6.4, 6), WHITE, pat=("spots", BLACK, 2)), ball((0, 48, 5), (4.8, 3.6, 4), "E8A8A0"), hat(56)[0]] + hat(56)
        for s in (-1, 1):
            h += [ball((s * 2.6, 52.6, 5), 1.2, "181010"), ball((s * 8, 52, 0), (3.6, 1.8, 1.4), BLACK, R=rot(0, 0, -s * 20)), ball((s * 1.7, 48.6, 8.6), (.7, .9, .5), "602828"),
                  limb((s * 5, 55, 0), (s * 9, 60, 1), 1.5, .5, "E8DCB8")]
        return h
    hands = [(-3, 34, 11), (4, 34, 8)] if act != "pain" else [(-14, 42, 2), (14, 44, 2)]
    p = person(step, hands, skin=BLACK, shirt=(WHITE, ("spots", BLACK, 1.2)), pants="2A34C8", boots=BLACK, head=head, lean=-14 if act == "pain" else 0)
    return p + ([] if act == "pain" else gun((6, 34, 0), (-2, 35, 20), act == "fire"))


def fall(prims, t, up=0, seed=1, fluff=None, side=1):
    """dying: tips over sideways and settles; fluff = colours of what flies off (feathers, straw)"""
    out = move(prims, rot(0, 0, -86 * side * min(1, t * 1.15) ** 1.3))
    lo = min(min(p["c"][1] - p["r"].min() if p["k"] == "e" else min(p["a"][1], p["b"][1]) for p in out), 99)
    out = move(out, t=(-side * 26 * t, -lo * .9 * min(1, t * 1.4), 0))
    if t > .6:                                               # flatter on the ground
        q = 1 - .5 * (t - .6) / .4
        for p in out:
            for k in ("c", "a", "b"):
                if k in p and hasattr(p[k], "__len__") and k != "col":
                    p[k] = p[k] * np.array([1, q, 1])
    return out + puff(t, fluff, seed, up + 34)


def puff(t, cols, seed, y, n=22, wide=30):
    if not cols:
        return []
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a, d = r.random() * 6.28, (.3 + r.random()) * wide * min(1, t * 1.6)
        yy = max(1.2, y + r.random() * 26 * t * 2 - 70 * t * t * (1 + r.random()))
        c = np.array([np.cos(a) * d, yy, np.sin(a) * d * .5 + 8])
        v = r.normal(0, 2.4, 3) * [1, .35 if yy < 2 else 1, .5]
        out.append(limb(c - v, c + v, 1.3, .6, cols[r.integers(len(cols))]))
    return out


def burst(prims, t, cols, seed=4):
    """comes apart: every piece flies out, then lies in a heap"""
    r = np.random.default_rng(seed)
    out = []
    for p in prims:
        p = dict(p)
        c = p["c"] if p["k"] == "e" else (p["a"] + p["b"]) / 2
        v = np.array([r.normal(0, 1), r.random() * 1.2, r.normal(0, .4)])
        d = v * [34, 0, 16] * min(1, t * 1.3)
        y = max(1.5 + r.random() * 5, c[1] + v[1] * 60 * t - 95 * t * t)
        new = np.array([c[0] * (1 - .3 * t), 0, c[2]]) + d
        new[1] = y
        p = move([p], rot(r.random() * 200 * t, 0, r.random() * 300 * t), t=new - c, about=c, s=1 - .35 * t)[0]
        out.append(p)
    return out + puff(min(1, t), cols, seed + 1, 34, 40, 34)
