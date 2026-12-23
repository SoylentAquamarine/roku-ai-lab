"""What you hold in front of you, and what lies around to pick up."""
import numpy as np
from art_render import ball, limb, move, rot
from art_models import WHITE, BLACK, bull, flash, pumpkin, fire_egg, farmer, person

HOOF = "2A2420"


def persp(prims, f=150.0):
    out = []
    for p in prims:
        p = dict(p)
        g = lambda v: f / (f - v[2])
        if p["k"] == "e":
            k = g(p["c"])
            p["c"] = p["c"] * [k, k, 1]
            p["r"] = p["r"] * k
        else:
            a, b = g(p["a"]), g(p["b"])
            p["a"], p["b"], p["ra"], p["rb"] = p["a"] * [a, a, 1], p["b"] * [b, b, 1], p["ra"] * a, p["rb"] * b
        out.append(p)
    return out


def along(a, b):                                      # turns local z onto a -> b
    d = (np.array(b, float) - a) / np.linalg.norm(np.array(b, float) - a)
    x = np.cross([0, 1.0, 0], d)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


def arm(frm, to, r=11):
    frm, to = np.array(frm, float), np.array(to, float)
    m = frm + (to - frm) * .72
    return [limb(frm, m, r * 1.15, r, WHITE, pat=("spots", BLACK, 1.4)), limb(m, to, r * .98, r * .92, HOOF), ball(to, (r * .95, r * .85, r * .95), HOOF),
            limb(to + [0, r * .5, r * .3], to + [0, r * .2, -r], 1.6, 1.2, "0C0806")]


def cob(a, b, r, husk=True, spin=0):
    a, b = np.array(a, float), np.array(b, float)
    R = along(a, b) @ rot(0, 0, spin)
    out = [ball((a + b) / 2, (r, r, np.linalg.norm(b - a) / 2 * 1.08), "F4C020", R=R, pat=("kernels", "B87808", r * .62))]
    if husk:
        d = (b - a) / np.linalg.norm(b - a)
        n = np.linalg.norm(b - a)
        for k in range(6):
            o = R @ np.array([np.cos(k * 1.05), np.sin(k * 1.05), 0])
            out += [limb(a - d * 5, a + d * n * .06 + o * r * .95, r * .6, r * .42, "58902C"), limb(a + d * n * .06 + o * r * .95, a + d * n * .12 + o * r * 1.7 - [0, r * .5, 0], r * .42, r * .1, "88B848")]
    return out


def bob(p, dx=0, dy=0, ax=0, az=0):
    return move(p, rot(ax, 0, az), t=(dx, dy, 0))


def w_pistol(f):
    p = arm((40, -40, 40), (5, 24, 6), 12) + cob((0, 34, 14), (0, 88, -80), 13)
    return bob(p, 0, [0, 6, 9, 5, 2][f], [0, 9, 14, 8, 3][f])


def w_shotgun(f):
    p = [limb((0, 2, 40), (0, 22, 4), 9, 7, "8A5428", pat=("rows", "6A3E1C", 2)), limb((0, 22, 6), (0, 26, -14), 7.5, 7, "50565E")]
    for s in (-1, 1):
        p.append(limb((s * 4.4, 28, -8), (s * 4.4, 47, -110), 4.6, 4.6, "787E88"))
    p += [limb((0, 24, -34), (0, 32, -66), 7.4, 6, "8A5428", pat=("rows", "6A3E1C", 2)), limb((0, 34, -20), (0, 52, -108), 1.3, 1.3, "B0B6C0")]
    p += arm((44, -40, 40), (9, 14, 16)) + arm((-62, -46, 20), (-7, 22, -42), 10)
    return bob(p, *[(0, 0), (-26, -8), (-40, -4), (-26, -8)][f], [0, 4, 12, 4][f], [0, 14, 24, 14][f])


def w_chain(f):
    p = [limb((0, 8, 34), (0, 22, 0), 15, 17, "B03020"), limb((0, 21, 2), (0, 24, -12), 18, 18, "5A6068"), ball((0, 30, 16), (5, 9, 9), "D8C030")]
    for k in range(6):
        t = np.radians(k * 60 + f * 30)
        o = np.array([np.cos(t) * 10, np.sin(t) * 10, 0])
        p += cob(o + [0, 24, -8], o + [0, 40, -86], 5.4, False, k * 40)
    p += [limb((0, 24, -12), (0, 40, -84), 5, 5, "404448")]
    return bob(p + arm((60, -46, 30), (19, 14, 10)) + arm((-60, -46, 30), (-19, 14, 10)), 0, f * 2)


def w_rocket(f):
    p = [limb((0, 14, 34), (0, 40, -60), 18, 18, "6A7038"), limb((0, 38, -54), (0, 41, -66), 21, 21, "8A9048"), limb((0, 15, 30), (0, 17, 22), 20, 20, "8A9048"),
         limb((0, 36, 6), (0, 62, -60), 2, 2, "303420")]
    if not f:
        p += move(pumpkin(), s=1.3, t=(0, 50, -70))[:2]
    return bob(p + arm((66, -46, 30), (20, 10, 6)) + arm((-66, -46, 30), (-20, 10, 6)), 0, -10 - 8 * f, -4 * f)


def w_saw(f):
    j = [(0, 6), (2, 9), (0, 0), (1, 1)][f]
    p = [ball((8, 12, 20), (24, 17, 22), "E86818"), limb((-12, 26, 24), (24, 28, 10), 3.4, 3.4, "282420"), ball((14, 20, 8), (9, 7, 7), "303030"),
         ball((-3, 27, -42), (3, 11, 52), "B8C0C8", R=rot(-14))]
    for k in range(15):
        z = 2 - k * 6 + (f % 2) * 3
        p.append(ball((-3, 27 + 11 + (10 - z) * .24 - abs(k - 7) * .3, z), (2.4, 2.6, 1.7), "50565E"))
    return bob(p + arm((56, -46, 40), (24, 16, 22)) + arm((-56, -46, 30), (-12, 20, 26)), *j)


def w_milk(f):
    p = [limb((0, 4, 30), (0, 20, 4), 20, 20, "C0C8D0", pat=("bands", "9098A0", 11)), limb((0, 20, 4), (0, 28, -14), 20, 12, "D8E0E8"), limb((0, 28, -14), (0, 40, -70), 9, 7, "9098A0", pat=("bands", "686E76", 9)),
         limb((0, 39, -66), (0, 41, -74), 9.6, 9.6, "D02820"), ball((0, 30, 16), (9, 6, 9), "4060E0", glow=.35)]
    return bob(p + arm((60, -46, 30), (21, 12, 10)) + arm((-60, -46, 30), (-21, 12, 10)), 0, 3 * f, 4 * f)


def w_bell(f):
    p = [limb((0, 8, 30), (0, 30, -34), 13, 30, "D8A020"), limb((0, 29, -31), (0, 31, -38), 33, 33, "F0C848"), ball((0, 34, 22), (15, 5, 5), "8A5A10"), ball((0, 14, 26), (9, 6, 5), "B02818")]
    for k in range(5):
        p.append(ball((np.sin(k * 1.25) * 21, 34 + np.cos(k * 1.25) * 21, -4), 2.6, "80FF40", glow=1))
    return bob(p + arm((74, -46, 30), (30, 6, 4)) + arm((-74, -46, 30), (-30, 6, 4)), 0, -6 + 4 * f, 3 * f)


def w_hoof(f):
    if f == 0:
        return arm((74, -50, 30), (38, 16, 0), 14) + arm((-74, -50, 30), (-38, 16, 0), 14)
    e = [0, (24, 24, -16), (4, 46, -50), (10, 34, -30)][f]
    return arm((84, -50, 40), e, 15) + arm((-80, -52, 30), (-46, 4, 0), 14)


WEAPONS = {"PISG": (w_pistol, 5), "SHTG": (w_shotgun, 4), "CHGG": (w_chain, 2), "MISG": (w_rocket, 2), "SAWG": (w_saw, 4), "PLSG": (w_milk, 2),
           "BFGG": (w_bell, 3), "PUNG": (w_hoof, 4)}
FLASHES = {"PISF": [((0, 150, -86), 19)], "SHTF": [((0, 66, -112), 17), ((0, 66, -112), 26)], "CHGF": [((6, 56, -88), 15), ((-5, 52, -88), 17)],
           "MISF": [((0, 40, -60), 16), ((0, 42, -60), 24), ((0, 44, -60), 30), ((0, 46, -60), 22)]}
COOL = {"PLSF": [((0, 44, -76), 14), ((0, 44, -76), 18)], "BFGF": [((0, 30, -30), 22), ((0, 30, -30), 36)]}


def bell(col, lit):
    return [limb((0, 3, 0), (0, 12, 0), 7, 3.6, col, glow=.35 * lit), limb((0, 2.4, 0), (0, 3.4, 0), 7.8, 7.6, col, glow=.5 * lit), limb((-2.4, 14, 0), (2.4, 14, 0), 1.6, 1.6, "8A5A20"),
            ball((0, 1.6, 2), 2.2, "F0E8D0")]


def shoe(col, lit):
    out = []
    pts = [(np.cos(np.radians(a)) * 6.5, 8 + np.sin(np.radians(a)) * 7.5, 0) for a in range(-55, 236, 22)]
    for a, b in zip(pts, pts[1:]):
        out.append(limb(a, b, 2.1, 2.1, col, glow=.35 * lit))
    return out


def sack(col="C8A468"):
    return [ball((0, 6, 0), (8, 6.6, 6), col, pat=("straw", "A88850")), limb((0, 11, 0), (0, 14.6, 0), 2.6, 4, col), ball((0, 12, 0), (3.2, 1, 3), "8A2018")]


def crate(top, w=13):
    out = [limb((s * w * .5, y, 5), (-s * w * .5, y, 5), 1.9, 1.9, ["B07838", "96602A"][y // 3 % 2]) for s in (1,) for y in (2, 5, 8)]
    for s in (-1, 1):
        out += [limb((s * w * .55, 1.5, 5.6), (s * w * .55, 10, 5.6), 1.7, 1.7, "7A4A20"), limb((s * w * .55, 9, 5), (s * w * .55, 9, -5), 1.6, 1.6, "96602A")]
    return out + move(top, t=(0, 9, -1))


def can(col, s=1.0, band="8890A0"):
    return move([limb((0, 5, 0), (0, 14, 0), 6.4, 6.4, col, pat=("bands", band, 6)), limb((0, 14, 0), (0, 20, 0), 6, 3.4, col), limb((0, 20, 0), (0, 22, 0), 4.4, 4.4, col)], s=s)


def bottle(k):
    return [limb((0, 2.8, 0), (0, 8, 0), 3, 3, "F8F8F4"), limb((0, 8, 0), (0, 12.5, 0), 2.8, 1.5, "F8F8F4"), limb((0, 13, 0), (0, 13.6, 0), 1.9, 1.9, "D02820"), limb((-1.4 + k * .7, 4, 2.6), (-1.4 + k * .7, 9, 2.4), .7, .5, "FFFFFF", glow=1)]


def egg(k, col="F0C040"):
    return [ball((0, 5.4, 0), (4.4, 5.6, 4.4), col), ball((-1.6 + k, 7.6, 3), (1.1, 1.5, 1), "FFFFF0", glow=1)] + [limb((x, 1, 3), (x + 3, 1.2, 4), .9, .5, "E8D070") for x in (-6, -2, 2)]


def drum(k):
    return [limb((0, 7, 0), (0, 24, 0), 9.6, 9.6, "B82018", pat=("bands", "701008", 8)), limb((0, 24, 0), (0, 25, 0), 8, 8, "D83828"), ball((0, 15, 9.2), (4, 5 + k * .6, 1.4), "FFC020", glow=1), ball((0, 13.6, 10), (2, 2.8 + k * .5, 1.2), "FF6010", glow=1)]


def vest(col):
    return [limb((0, 4, 0), (0, 13, 0), 8, 8, "9A6430", pat=("rows", "7A4A20", 2.4)), limb((0, 4, 0), (0, 4.6, 0), 8.8, 8.8, col), limb((0, 12, 0), (0, 12.8, 0), 8.8, 8.8, col),
            limb((-5, 15, 3), (-4, 20, 0), 1.4, 1.4, col), limb((5, 15, 3), (4, 20, 0), 1.4, 1.4, col)]


def side(prims, s=.42):                               # a held weapon lying on the ground, seen from the side
    keep = [p for p in prims if not (p["k"] == "l" and (p["pat"] or [0])[0] == "spots") and tuple(p["col"]) != (42, 36, 32)]
    q = move(move(keep, rot(18)), rot(0, 90), s=s)
    lo = min((p["c"][1] - p["r"].min()) if p["k"] == "e" else min(p["a"][1] - p["ra"], p["b"][1] - p["rb"]) for p in q)
    mid = np.mean([p["c"][0] if p["k"] == "e" else (p["a"][0] + p["b"][0]) / 2 for p in q])
    return move(q, t=(-mid, -lo, 0))


def ear(s=1):
    return move(cob((-9, 3.4, 0), (10, 3.4, 1), 3.4), s=s)


def items():
    """sprite frame name -> model"""
    out = {}
    for k in range(4):
        out["BON1" + "ABCD"[k] + "0"] = bottle(k)
        out["BON2" + "ABCD"[k] + "0"] = egg(k)
        out["SOUL" + "ABCD"[k] + "0"] = move(egg(k, "60A0FF") + puff_ring(k), t=(0, 14, 0), s=1.7)
        out["PINV" + "ABCD"[k] + "0"] = move(egg(k, "50E040") + puff_ring(k, "A0FF60"), t=(0, 12, 0), s=1.6)
    out["STIMA0"] = move(bottle(1), s=1.15) + move(bottle(2), s=1.15, t=(8, 0, 1))
    out["MEDIA0"] = [limb((0, 5, 0), (0, 12, 0), 8, 9.6, "B8C0C8", pat=("bands", "8890A0", 6)), ball((0, 19, 0), (9.6, 2.6, 9), "FFFFFF"), limb((-10, 19, 0), (-6, 27, 0), .8, .8, "707880"),
                     limb((-6, 27, 0), (6, 27, 0), .8, .8, "707880"), limb((6, 27, 0), (10, 19, 0), .8, .8, "707880"), limb((-3.4, 11, 10), (3.4, 11, 10), 1.4, 1.4, "D01810"), limb((0, 7.6, 10), (0, 14.4, 10), 1.4, 1.4, "D01810")]
    out["CLIPA0"] = ear(.62)
    out["AMMOA0"] = crate(move(ear(.8), t=(0, 0, 3)) + move(ear(.8), t=(1, 3, -1)), 17)
    out["SHELA0"] = [limb((x, 2, 0), (x, 6, 0), 1.7, 1.7, "D02818") for x in (-5, -1, 3)] + [limb((x, 1, 0), (x, 1.6, 0), 1.9, 1.9, "E8C040") for x in (-5, -1, 3)]
    out["SBOXA0"] = sack()
    out["ROCKA0"] = move(pumpkin(), s=.45, t=(0, 5, 0))[:3]
    out["BROKA0"] = crate([p for k in (-7, 0, 7) for p in move(pumpkin(), s=.36, t=(k, 4, 0))[:3]], 24)
    out["CELLA0"] = can("C8D0E0", .55, "4060E0")
    out["CELPA0"] = can("C8D0E0", 1.0, "4060E0")
    out["BPAKA0"] = [limb((0, 5, 0), (0, 12, 0), 8, 10, "A8743A", pat=("bands", "7A4E22", 3))] + [ball((x, 21, z), (3.2, 3.8, 3.2), c) for x, z, c in ((-5, 3, "F8F0E0"), (0, 6, "E0B080"), (5, 3, "F8F0E0"), (1, 0, "FFFFFF"))]
    out["ARM1A0"] = out["ARM1B0"] = vest("48B028")
    out["ARM2A0"] = out["ARM2B0"] = vest("4060F0")
    for k in range(2):
        f = "AB"[k] + "0"
        for n, c in (("B", "3048F0"), ("R", "E01810"), ("Y", "F8D820")):
            out[n + "KEY" + f] = bell(c, k)
            out[n + "SKU" + f] = shoe(c, k)
        out["BAR1" + f] = drum(k)
        out["BAL1" + f] = move(fire_egg(k), t=(0, 0, 0))
        out["BAL2" + f] = [ball((0, 0, 0), 6, "A8F050", glow=1), ball((0, 0, 3), 4, "FFFFF0", glow=1)] + flash((0, 0, -6), (0, 0, 0), 7, "70D030", "A8F050", k, "38A818")
    for n, fn in (("SHOT", w_shotgun), ("MGUN", w_chain), ("LAUN", w_rocket), ("CSAW", w_saw), ("PLAS", w_milk), ("BFUG", w_bell), ("PIST", w_pistol)):
        out[n + "A0"] = side(fn(0), .42 if n != "BFUG" else .5)
    feathers = ["F8F4E8", "E8E0C8", "E8D070", "D02018"]
    for k in range(3):
        r = np.random.default_rng(k)
        out["BLUD" + "CBA"[k] + "0"] = [limb(c, c + v, 1.1, .4, feathers[r.integers(4)]) for c, v in ((r.normal(0, 2.5 + k, 3), r.normal(0, 2.6, 3)) for _ in range(4 + k * 2))]
    bale = lambda y, z=0: [limb((x, y + h, z), (x + 20, y + h, z), 5, 5, "E0B848", pat=("straw", "B08830")) for x in (-10,) for h in (5, 11)] + [limb((x, y + 2, z + 5.4), (x, y + 14, z + 5.4), .6, .6, "7A3A18") for x in (-5, 5)]
    for k in range(1, 7):
        for f in ("A0", "B0"):
            out[f"COL{k}{f}"] = bale(0) + bale(16, 1) + ([] if k in (2, 4) else bale(32, -1))
    for k in range(1, 7):
        for f in ("A0", "B0"):
            out[f"POL{k}{f}"] = [limb((0, 0, 0), (0, 44, 0), 1.6, 1.4, "8A5A2A")] + move(pumpkin(), t=(0, 42, 0), s=.8)[:14 if k % 2 else 3]
    out["ELECA0"] = [limb((0, 0, 0), (0, 110, 0), 5, 4, "7A4E26", pat=("rows", "5A3818", 2.4)), limb((-14, 96, 0), (14, 96, 0), 2.6, 2.6, "7A4E26"), ball((-13, 88, 2), (3.4, 4.6, 3.4), "FFD860", glow=1), ball((13, 88, 2), (3.4, 4.6, 3.4), "FFD860", glow=1)]
    return out


def puff_ring(k, c="C0E0FF"):
    return [limb((np.cos(a + k * .4) * 7, 6 + np.sin(a + k * .4) * 8, -3), (np.cos(a + k * .4) * 9.4, 6 + np.sin(a + k * .4) * 10.4, -3), 1.1, .3, c, glow=1) for a in np.arange(8) * .785]


def ham(k=0):                                         # hangs from the ceiling; origin at the hook
    return [limb((0, 0, 0), (0, -24, 0), .9, .9, "B89860"), limb((0, -24, 0), (0, -30, 0), 1.6, 2, "F0E8D8"), ball((sway(k), -43, 0), (8, 13, 7.4), "C05848"), ball((sway(k), -52, 1), (6, 5, 6.4), "E8A090"),
            limb((-6, -42, 6), (6, -45, 6), .7, .7, "F0E0C0"), limb((-6, -49, 6), (6, -47, 6), .7, .7, "F0E0C0")]


def sway(k):
    return [0, 1.2, -1.2][k % 3]
