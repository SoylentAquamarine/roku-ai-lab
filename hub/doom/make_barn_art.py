#!/usr/bin/env python3
"""Draws the barnyard pictures for Doom and packs them in barn.wad.   python3 make_barn_art.py freedoom1.wad barn.wad
Needs numpy. Every picture is drawn by this code; Freedoom's file is read for names, sizes, positions and the palette.
merge_wad.py then puts barn.wad into Freedoom."""
import re
import struct
import sys
import numpy as np
import art_models as M
import art_things as T
import art_walls as A
from art_render import Palette, ball, limb, move, patch, render, rot, sprite

src = open(sys.argv[1], "rb").read()
n, o = struct.unpack("<ii", src[4:12])
order = [(src[o + i * 16 + 8:o + i * 16 + 16].rstrip(b"\0").decode(),) + struct.unpack("<ii", src[o + i * 16:o + i * 16 + 8]) for i in range(n)]
lumps = {}
for nm, p, s in order:
    lumps[nm] = src[p:p + s]
pal = Palette(lumps["PLAYPAL"])
out = []                                              # (kind, name, data)


def unpatch(b):
    w, h, l, t = struct.unpack("<hhhh", b[:8])
    im, m = np.zeros((h, w), np.uint8), np.zeros((h, w), bool)
    for x, p in enumerate(struct.unpack(f"<{w}i", b[8:8 + 4 * w])):
        while b[p] != 255:
            y, k = b[p], b[p + 1]
            im[y:y + k, x] = np.frombuffer(b[p + 3:p + 3 + k], np.uint8)[:h - y]
            m[y:y + k, x] = True
            p += k + 4
    return im, m, l, t


# ---- creatures
F = {"straw": ["E8C860", "C8A040", "F0DC90"], "feather": ["F8F4E8", "E0D8C8", "D02018"], "hair": ["D88078", "5A2A20", "C04038"], "seed": ["F07810", "FFD030", "58902C"],
     "hide": ["7A3A20", "2A140C", "C03020"], "bits": ["808890", "FFC040", "C83020"], "milk": ["F2EEE2", "2A2420", "B02018"]}


def cast(name, walk, attack, pain, dead, dies, gibs="", fluff="straw", walks="ABCD", scale=1.0, lift=0, tip=1):
    """frame letters -> drawings"""
    fr = {}
    for i, c in enumerate(walks):
        fr[c] = walk(i)
    fr.update(attack)
    for c in pain:
        fr[c] = dead
    for i, c in enumerate(dies):
        fr[c] = M.fall(dead, (i + .6) / (len(dies) - .4), 0, 3, F[fluff], tip)
    for i, c in enumerate(gibs):
        fr[c] = M.burst(walk(0), (i + 1) / len(gibs), F[fluff])
    for nm in order_sprites:
        if nm[0][:4] != name or nm[0][4] not in fr:
            continue
        r = int(nm[0][5])
        pr = fr[nm[0][4]]
        if scale != 1:
            pr = move(pr, s=scale)
        idx, m, l, t = sprite(pal, pr, 0 if r == 0 else -45 * (r - 1), (140, 40, 190), lift)
        out.append(("S", nm[0], patch(idx, m, l, t)))


order_sprites, inside = [], False
for x in order:
    if x[0] in ("S_START", "S_END"):
        inside = x[0] == "S_START"
    elif inside and x[2]:
        order_sprites.append(x)

cast("POSS", M.farmer, {"E": M.farmer(0, "aim"), "F": M.farmer(0, "aim", 1)}, "G", M.farmer(0, "pain"), "HIJKL", "MNOPQRSTU")
cast("SPOS", M.scarecrow, {"E": M.scarecrow(0, "aim"), "F": M.scarecrow(0, "aim", 1)}, "G", M.scarecrow(0, "pain"), "HIJKL", "MNOPQRSTU")
cast("TROO", M.chicken, {c: M.chicken(0, "throw", i) for i, c in enumerate("EFG")}, "H", M.chicken(0, "pain"), "IJKLM", "NOPQRSTU", "feather")
cast("SARG", M.hog, {c: M.hog(0, "bite", i) for i, c in enumerate("EFG")}, "H", M.hog(0, "pain"), "IJKLMN", "", "hair")
cast("BOSS", M.bull, {c: M.bull(0, "throw", i) for i, c in enumerate("EFG")}, "H", M.bull(0, "pain"), "IJKLMNO", "", "hide", scale=.93)
cast("CYBR", lambda i: M.bull(i, hide="5A4A44", cyber=True), {"E": M.bull(0, "throw", 2, "5A4A44", True), "F": M.bull(1, "", 0, "5A4A44", True)}, "G", M.bull(0, "pain", 0, "5A4A44", True),
     "HIJKLMNOP", "", "bits", scale=1.4)
cast("SPID", M.henspider, {"G": M.henspider(0, "fire", 0), "H": M.henspider(0, "fire", 1)}, "I", M.henspider(0, "pain"), "", "JKLMNOPQRS", "bits", "ABCDEF")
cast("PLAY", M.cow, {"E": M.cow(0, "aim"), "F": M.cow(0, "fire")}, "G", M.cow(0, "pain"), "HIJKLMN", "OPQRSTUVW", "milk")
up = 28
cast("SKUL", lambda i: move(M.pumpkin("", i), t=(0, up, 0)), {"C": move(M.pumpkin("bite", 1), t=(0, up, 0)), "D": move(M.pumpkin("bite", 2), t=(0, up, 0))}, "E",
     move(M.pumpkin("pain"), t=(0, up, 0)), "", "FGHIJK", "seed", "AB", .92)
up = 32
cast("HEAD", lambda i: move(M.cowhead(), t=(0, up, 0)), {c: move(M.cowhead("spit", i), t=(0, up, 0)) for i, c in enumerate("BCD")}, "EF", move(M.cowhead("pain"), t=(0, up, 0)), "GHIJKL", "", "milk", "A", .95)

# ---- things lying about
have = {x[0] for x in order_sprites}
for nm, pr in T.items().items():
    if nm in have:
        if nm[:3] == "BAL":
            idx, m, l, t = sprite(pal, pr, 0, (40, 40, 60))
            _, _, _, t0 = struct.unpack("<hhhh", lumps[nm][:8])
            t = idx.shape[0] // 2 + (t0 - struct.unpack("<h", lumps[nm][2:4])[0] // 2)
        elif nm[:4] == "BLUD":
            idx, m, l, t = sprite(pal, pr, 0, (20, 20, 30))
        else:
            idx, m, l, t = sprite(pal, pr, 0, (60, 10, 130))
        out.append(("S", nm, patch(idx, m, l, t)))
for nm in have:
    if nm[:3] == "GOR" and nm[4:] in ("A0", "B0", "C0"):
        idx, m, l, t = sprite(pal, T.ham("ABC".index(nm[4])), 0, (30, 80, 20))
        out.append(("S", nm, patch(idx, m, l, struct.unpack("<h", lumps[nm][6:8])[0])))
    if nm[:4] == "BAL7" and nm[4] in "AB":
        idx, m, l, t = sprite(pal, [ball((0, 0, 0), 7, "70E030", glow=1), ball((0, 0, 4), 4.4, "F0FFC0", glow=1)] + M.flash((0, 0, -6), (0, 0, 0), 9, "38A818", "70E030", ord(nm[4]), "207010"), 0, (30, 30, 30))
        out.append(("S", nm, patch(idx, m, l, idx.shape[0] // 2 + 4)))
    if nm[:4] == "MISL" and nm[4] == "A":
        r = int(nm[5])
        idx, m, l, t = sprite(pal, move(M.pumpkin("bite", 1), s=.62), -45 * (r - 1) if r else 0, (30, 30, 30))
        out.append(("S", nm, patch(idx, m, l, idx.shape[0] // 2 + 4)))


# ---- held weapons: drawn on the 320 x 200 screen, x 0 = middle, y 0 = the top edge of the status bar
def held(nm, prims):
    if nm[:4] not in ("PISG", "PISF", "PUNG"):         # tip the big ones up into the picture
        prims = move(prims, rot(16), t=(0, 4, 0), s=1.4)
    rgb, m = render(T.persp(prims), (-160, -34, 160, 168))
    ys, xs = np.where(m)
    a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    out.append(("S", nm, patch(pal.index(rgb[a:b, c:d]), m[a:b, c:d], 1 - c, 16 - a)))


for k, (fn, count) in T.WEAPONS.items():
    for i in range(count):
        if f"{k}{'ABCDE'[i]}0" in have:
            held(f"{k}{'ABCDE'[i]}0", fn(i))
for tab, a, c in ((T.FLASHES, "FFC040", "FFFFE0"), (T.COOL, "60A0FF", "F0F8FF")):
    for k, v in tab.items():
        for i, (at, size) in enumerate(v):
            if f"{k}{'ABCD'[i]}0" in have:
                held(f"{k}{'ABCD'[i]}0", M.flash(at, (0, 0, 1), size, a, c, i + 3, "FF8020" if a[0] == "F" else "3040F0"))

# ---- walls: every texture becomes one picture of its own; merge_wad.py points the texture list at them
pn = lumps["PNAMES"]
pnames = [pn[4 + i * 8:12 + i * 8].split(b"\0")[0].decode().upper() for i in range(struct.unpack("<i", pn[:4])[0])]
tl = lumps["TEXTURE1"]
tex = {}
cache = {}
for off in struct.unpack(f"<{struct.unpack('<i', tl[:4])[0]}i", tl[4:4 + 4 * struct.unpack("<i", tl[:4])[0]]):
    nm = tl[off:off + 8].split(b"\0")[0].decode().upper()
    w, h = struct.unpack("<hh", tl[off + 12:off + 16])
    im, m = np.zeros((h, w), np.uint8), np.zeros((h, w), bool)
    for k in range(struct.unpack("<h", tl[off + 20:off + 22])[0]):
        x, y, p = struct.unpack("<hhh", tl[off + 22 + k * 10:off + 28 + k * 10])
        if pnames[p] not in cache:
            cache[pnames[p]] = unpatch(lumps[pnames[p]])
        a, b = cache[pnames[p]][:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + a.shape[1]), min(h, y + a.shape[0])
        if x1 > x0 and y1 > y0:
            q, g = a[y0 - y:y1 - y, x0 - x:x1 - x], b[y0 - y:y1 - y, x0 - x:x1 - x]
            im[y0:y1, x0:x1][g] = q[g]
            m[y0:y1, x0:x1] |= g
    tex[nm] = (im, m)
names = []


def put_wall(nm, rgb, mask=None):
    h, w = rgb.shape[:2]
    names.append(nm)
    out.append(("P", f"BARN{len(names):04d}", patch(pal.index(rgb), np.ones((h, w), bool) if mask is None else mask, w // 2, h - 5)))


for nm, (im, m) in tex.items():
    old = pal.p[im]
    if nm[:3] in ("SW1", "SW2") and m.mean() > .98 and "SW2" + nm[3:] in tex and "SW1" + nm[3:] in tex:
        a, b = tex["SW1" + nm[3:]][0], tex["SW2" + nm[3:]][0]
        ys, xs = np.where(a != b)
        if len(ys):
            put_wall(nm, A.switch(nm, old, (xs.min(), ys.min(), xs.max(), ys.max()), nm[2] == "2"))
        continue
    if re.match("^SKY[1-4]$", nm):
        k = int(nm[3]) - 1
        q = A.sky(k)
        h, w = im.shape
        put_wall(nm, np.tile(q, (1, (w + 255) // 256, 1))[:h, :w] if h <= 128 else np.concatenate([q[:1].repeat(h - 128, 0), q])[:, :w])
        continue
    if .2 < m.mean() < .985 and re.match("^(MID(BAR|GRAT|RAIL|SPAC|BRN|BRO|BARS)|BRNSM|FENCE)", nm):
        put_wall(nm, *A.fence(nm, *im.shape, m))
        continue
    new = A.wall(nm, old, m.mean())
    if new is not None:
        put_wall(nm, new)
inside = False
for nm, p, s in order:
    if nm in ("F_START", "F_END"):
        inside = nm == "F_START"
    elif inside and s == 4096:
        new = A.flat(nm, pal.p[np.frombuffer(lumps[nm], np.uint8).reshape(64, 64)])
        if new is not None:
            out.append(("F", nm, pal.index(np.clip(new, 0, 255)).tobytes()))

# ---- the status bar: wood instead of steel, and the hero's face
for nm in ("STBAR", "STARMS"):
    im, m, l, t = unpatch(lumps[nm])
    c = pal.p[im]
    grey = (c.max(-1) - c.min(-1)) < 24
    g = np.random.default_rng(1).normal(0, 5, c.shape[:2]) + A.smooth(np.random.default_rng(2), *c.shape[:2], .8, 14) * 16
    c[grey] = (c.mean(-1)[..., None] * np.array([1.28, .86, .5]) + g[..., None])[grey]
    out.append(("G", nm, patch(pal.index(c), m, l, t)))


def face(hurt=0, look=0, mood=""):
    w = M.WHITE
    h = [ball((0, 0, 0), (9.6, 11, 9), w, pat=("spots", M.BLACK, 2.2)), ball((0, -7, 6), (7.4, 5.4, 5.4), "E8A8A0"),
         ball((-2.7, -6, 11), (1.1, 1.4, .8), "602828"), ball((2.7, -6, 11), (1.1, 1.4, .8), "602828")]
    for s in (-1, 1):
        h += [ball((s * 12.4, 2, -2), (4.6, 2.4, 2), M.BLACK, R=rot(0, 0, -s * (14 + hurt * 7))), limb((s * 6, 9, -2), (s * 10, 14, 0), 2.2, .6, "E8DCB8")]
        if mood == "dead":
            h += [limb((s * 4 - 1.6, 1, 9.6), (s * 4 + 1.6, 4.4, 9.6), .6, .6, "181010"), limb((s * 4 + 1.6, 1, 9.6), (s * 4 - 1.6, 4.4, 9.6), .6, .6, "181010")]
        else:
            e = 3.2 if mood == "ouch" else 2.5 - hurt * .22
            h += [ball((s * 4, 2.8, 7.4), (2.6, e, 1.8), "FFFFFF" if mood != "god" else "FFE040", glow=.4), ball((s * 4 + look * 1.3, 2.6, 9.3), (1.2, 1.5, .7), "101010" if mood != "god" else "FFFFFF")]
            if mood in ("kill", "evil"):
                h.append(limb((s * 1.6, 4.4, 10), (s * 6.6, 7, 8), 1, 1, "2A2420"))
    if mood in ("ouch", "kill"):
        h.append(ball((0, -10, 9.6), (3.4, 2.4, 1.6), "501010"))
    elif mood == "evil":
        h += [limb((-4.4, -8.6, 10), (0, -10.4, 11), .7, .7, "501010"), limb((0, -10.4, 11), (4.8, -7.8, 10), .7, .7, "501010")]
    else:
        h.append(limb((-3, -9.6, 10.6), (3, -9.6, 10.6), .5, .5, "803030"))
    if mood == "dead":
        h.append(ball((3, -11.4, 10), (1.8, 3, 1), "E06070"))
    r = np.random.default_rng(6)
    for k in range(hurt * 2):
        a, b = r.uniform(-7, 7), r.uniform(-8, 6)
        h.append(limb((a, b, 9.8 - abs(a) * .4), (a + r.uniform(-1.5, 1.5), b - 2.4, 9.8 - abs(a) * .4), .9, .5, "C01810"))
    if hurt < 4 and mood != "dead":
        h += [move([p], s=.92, t=(0, 9, 0), about=(0, 56, 0))[0] for p in []] + [ball((0, 10.6, 0), (11.6, 1.6, 9), "E2BE62", pat=("straw", "B88C38")), ball((0, 13, 0), (6.4, 4.4, 6), "E2BE62", pat=("straw", "C89C44")),
              ball((0, 11.8, 0), (6.8, 1.2, 6.6), "A02820")]
    return h


for nm in lumps:
    if not re.match(r"^STF(ST|TR|TL|OUCH|EVL|KILL|GOD|DEAD)", nm):
        continue
    w, h, l, t = struct.unpack("<hhhh", lumps[nm][:8])
    g = re.match(r"^STF(ST|TR|TL|OUCH|EVL|KILL|GOD|DEAD)(\d)(\d?)", nm)
    k, d, e = g.group(1), int(g.group(2)), int(g.group(3) or 0)
    mood = {"OUCH": "ouch", "EVL": "evil", "KILL": "kill", "GOD": "god", "DEAD": "dead"}.get(k, "")
    look = {"ST": [1, 0, -1][e % 3], "TR": 1, "TL": -1}.get(k, 0)
    pr = move(face(min(d, 4) if k not in ("GOD", "DEAD") else (4 if k == "DEAD" else 0), look, mood), rot(0, look * 14), s=.93)
    rgb, m = render(pr, (-16, -13, 16, 17), 0)         # 32 x 30: anything taller leaves the screen and stops the game
    out.append(("G", nm, patch(pal.index(rgb), m, -1, -1)))


# ---- title and between-level pictures
def scene(k, people):
    q = A.sky(k)
    img = np.zeros((200, 320, 3))
    big = np.repeat(np.repeat(q, 2, 0), 2, 1)[20:220, 30:350]
    img[:] = big
    g = A.dirt(np.random.default_rng(3), 320, 70, "4A5A26", 300, 24)
    img[150:] = g[:50] * np.linspace(.5, 1, 50)[:, None, None]
    for pr, x, s, a in people:
        rgb, m = render(move(pr, s=s), (-90, -4, 90, 190), a)
        for yy in range(m.shape[0]):
            y = 186 - 190 + yy + 6
            if 0 <= y < 200:
                xs = np.where(m[yy])[0]
                xs = xs[(xs + x - 90 >= 0) & (xs + x - 90 < 320)]
                img[y, xs + x - 90] = rgb[yy, xs]
    return np.clip(img, 0, 255)


gang = [(M.bull(0, "throw", 0), 248, 1.5, -20), (M.farmer(0), 60, 1.75, 20), (M.chicken(0, "throw", 1), 118, 1.7, 14), (M.cow(0, "aim"), 178, 1.9, 0), (M.hog(0, "bite", 1), 285, 1.3, -40)]
for nm, img in (("TITLEPIC", scene(0, gang)), ("INTERPIC", scene(3, [(M.cow(), 260, 1.6, -25)]))):
    if nm in lumps:
        w, h = struct.unpack("<hh", lumps[nm][:4])
        out.append(("G", nm, patch(pal.index(img), np.ones(img.shape[:2], bool), 0, 0)))

out.append(("G", "BARNTEX", "\n".join(names).encode()))
body, table = b"", b""
for kind, nm, d in out:
    table += struct.pack("<ii8s", 12 + len(body), len(d), nm.encode())
    body += d
kinds = "".join(k for k, _, _ in out).encode()
table += struct.pack("<ii8s", 12 + len(body), len(kinds), b"KINDS")
body += kinds
open(sys.argv[2], "wb").write(struct.pack("<4sii", b"PWAD", len(out) + 1, 12 + len(body)) + body + table)
print(len(out), "pictures,", len(names), "of", len(tex), "walls,", len(body) // 1024, "KB")
