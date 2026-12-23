"""Barn boards, hay, field stone, tin roofing, dirt: walls and floors painted by rule, the same size as the ones they
replace. All tile sideways; the shade follows the original, so the levels keep their light and dark places."""
import re
import zlib
import numpy as np


def rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()))


def hx(c):
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def smooth(r, h, w, sy, sx):                          # tiling noise -1..1
    f = np.fft.fft2(r.normal(0, 1, (h, w)))
    ky, kx = np.meshgrid(np.fft.fftfreq(h), np.fft.fftfreq(w), indexing="ij")
    n = np.real(np.fft.ifft2(f * np.exp(-2 * np.pi ** 2 * ((ky * sy) ** 2 + (kx * sx) ** 2))))
    return n / (np.abs(n).max() + 1e-9)


def boards(r, w, h, col, pw=16, across=False, nails=True, paint=0.0):
    if across:
        return boards(r, h, w, col, pw, False, nails, paint).transpose(1, 0, 2)
    pw = next((p for p in (pw, pw // 2, 8, 4, 2) if p and w % p == 0), w)
    base = np.zeros((h, w, 3))
    n = w // pw
    for i in range(n):
        g = smooth(r, h, pw, 14, .7) * 26 + smooth(r, h, pw, 30, 2) * 16 + r.normal(0, 4, (h, pw))
        c = hx(col) * (1 + r.normal(0, .09))
        b = np.repeat(c[None, None], h, 0).repeat(pw, 1) + g[..., None]
        if paint:                                     # worn paint showing wood
            m = smooth(r, h, pw, 9, 1.2) > .5 - paint
            b[m] = hx("8A6A44") + g[m][:, None]
        if pw >= 8 and r.random() < .5:               # a knot
            ky, kx = r.integers(8, max(9, h - 8)), r.integers(3, pw - 3)
            Y, X = np.ogrid[:h, :pw]
            q = ((Y - ky) / 2.0) ** 2 + (X - kx) ** 2
            b[q < 5] *= .62
            b[(q >= 5) & (q < 9)] *= .82
        b[:, 0] *= .32
        if pw > 4:
            b[:, 1] *= 1.18
            b[:, -1] *= .72
        if nails and pw >= 8:
            for y in (6, h - 7):
                if 0 < y < h - 1:
                    b[y, pw // 2] = 40
                    b[y - 1, pw // 2] = 190
        base[:, i * pw:(i + 1) * pw] = b
    return base


def beam(img, y0, y1, r, col="6A4524", nails=16):
    h, w = img.shape[:2]
    y0, y1 = max(0, y0), min(h, y1)
    if y1 - y0 < 2:
        return img
    img[y0:y1] = boards(r, w, y1 - y0, col, y1 - y0, True, False)
    img[y0] = img[y0] * 0 + hx(col) * 1.35
    img[y1 - 1] *= .45
    if y1 < h:
        img[y1] *= .5
    for x in range(nails // 2, w, nails):
        if y1 - y0 > 5:
            img[(y0 + y1) // 2, x] = 30
            img[(y0 + y1) // 2 - 1, x] = 170
    return img


def post(img, x0, x1, r, col="6A4524"):
    img[:, x0:x1] = boards(r, x1 - x0, img.shape[0], col, x1 - x0, False, False)
    img[:, x0] = np.minimum(255, hx(col) * 1.35)
    img[:, x1 - 1] *= .4
    return img


def stones(r, w, h, col, size=14, mortar="4A4238"):
    nx, ny = max(1, w // (size + 4)), max(1, h // size)
    P = [((i + .5 * (j % 2) + r.uniform(-.22, .22)) * w / nx, (j + .5 + r.uniform(-.2, .2)) * h / ny) for j in range(ny) for i in range(nx)]
    Y, X = np.mgrid[:h, :w].astype(float)
    D = []
    for x, y in P:
        dx = (X - x + w / 2) % w - w / 2
        dy = (Y - y + h / 2) % h - h / 2
        D.append(np.hypot(dx * .82, dy * 1.05))
    D = np.array(D)
    o = np.argsort(D, 0) if len(P) > 1 else np.zeros((1,) + D.shape[1:], int)
    a = np.take_along_axis(D, o[:1], 0)[0]
    b = np.take_along_axis(D, o[1:2], 0)[0] if len(P) > 1 else a + 9
    e = b - a
    tone = r.normal(1, .13, len(P))[o[0]]
    img = hx(col) * tone[..., None]
    img = img + (smooth(r, h, w, 2, 2) * 18 + r.normal(0, 5, (h, w)))[..., None]
    up = np.roll(e, 1, 0) - e
    img *= (1 + np.clip(-up * .22, -.28, .28))[..., None]
    img[e < 3] *= .72
    img[e < 1.6] = hx(mortar)
    return img


def bricks(r, w, h, col, bw=16, bh=8, mortar="6A6056"):
    img = np.zeros((h, w, 3))
    for j in range(0, h, bh):
        off = (j // bh % 2) * bw // 2
        for i in range(0, w, bw):
            c = hx(col) * r.normal(1, .12)
            xs = (np.arange(bw) + i + off) % w
            img[j:j + bh][:, xs] = c
            img[j:j + 1][:, xs] = c * 1.25
            img[j:j + bh][:, xs[0]] = hx(mortar) * .8
        img[min(h, j + bh) - 1] = hx(mortar)
    return img + r.normal(0, 6, (h, w))[..., None]


def hay(r, w, h, bw=32, bh=16):
    n = smooth(r, h, w, .6, 5) * 60 + r.normal(0, 13, (h, w))
    img = hx("CFA038") + n[..., None] * np.array([1, .9, .5])
    for _ in range(w * h // 26):
        x, y, l = r.integers(w), r.integers(h), r.integers(3, 9)
        s = r.uniform(-.5, .5)
        for k in range(l):
            img[int(y + k * s) % h, (x + k) % w] = hx("F4D878") if r.random() < .7 else hx("7A5814")
    for j in range(0, h, bh):
        off = (j // bh % 2) * bw // 2
        img[min(h - 1, j + bh - 1)] *= .35
        img[j] = np.minimum(255, img[j] * 1.15)
        for i in range(0, w, bw):
            x = (i + off) % w
            img[j:j + bh, x] *= .4
            for t in (bw // 4, 3 * bw // 4):
                img[j:j + bh, (x + t) % w] = hx("7A3A1C")
    return img


def tin(r, w, h, col="8A9098", rust=.35, pitch=8):
    x = np.arange(w)
    s = 1 + .28 * np.sin(x * 2 * np.pi / pitch)
    img = hx(col)[None, None] * s[None, :, None] * np.ones((h, 1, 1))
    m = smooth(r, h, w, 12, 3) + np.linspace(-.25, .25, h)[:, None] > .55 - rust
    img[m] = (hx("8A4A22") * s[None, :, None] * np.ones((h, 1, 1)))[m]
    img = img + r.normal(0, 5, (h, w))[..., None]
    for y in range(0, h, 64):
        img[y] *= .45
        img[(y + 4) % h, pitch // 4::pitch * 2] = 215
    return img


def dirt(r, w, h, col, straw=0, rough=22, pebbles=0):
    img = hx(col) + (smooth(r, h, w, 6, 6) * rough + smooth(r, h, w, 1.5, 1.5) * rough * .7 + r.normal(0, 5, (h, w)))[..., None]
    for _ in range(pebbles):
        x, y = r.integers(w), r.integers(h)
        img[y, x] *= 1.5
        img[(y + 1) % h, x] *= .5
    for _ in range(straw):
        x, y, a, l = r.integers(w), r.integers(h), r.uniform(0, 6.3), r.integers(3, 9)
        c = hx("E0BC58") * r.uniform(.7, 1.15)
        for k in range(l):
            img[int(y + k * np.sin(a)) % h, int(x + k * np.cos(a)) % w] = c
    return img


def grass(r, w, h, col="4E7A2C"):
    img = dirt(r, w, h, col, 0, 20)
    for _ in range(w * h // 9):
        x, y = r.integers(w), r.integers(h)
        c = hx("7AA840") * r.uniform(.5, 1.1)
        for k in range(r.integers(2, 5)):
            img[(y - k) % h, x] = c * (1 + k * .08)
    return img


def lamp(img, cx, cy, s=1.0):                         # a lit lantern and its glow
    h, w = img.shape[:2]
    Y, X = np.mgrid[:h, :w]
    d = np.hypot((X - cx + w / 2) % w - w / 2, Y - cy)
    img = img + (np.clip(1 - d / (22 * s), 0, 1) ** 1.5 * 150)[..., None] * np.array([1, .75, .3])
    q = np.hypot(X - cx, (Y - cy) * .8)
    img[q < 5 * s] = hx("FFD050")
    img[q < 3 * s] = hx("FFFCE0")
    img[(np.abs(X - cx) < 4 * s) & (np.abs(Y - cy + 7.5 * s) < 1.4 * s)] = 40
    img[(np.abs(X - cx) < 4 * s) & (np.abs(Y - cy - 7.5 * s) < 1.4 * s)] = 40
    return img


def strip(r, w, h):                                   # what used to be strip lights: a row of glowing windows
    img = np.zeros((h, w, 3)) + hx("FFE890")
    img = img + (smooth(r, h, w, 8, 2) * 12)[..., None]
    img[:, 0] = hx("6A4524")
    img[:, -1] = hx("6A4524")
    if w >= 16:
        img[:, w // 2] = hx("6A4524")
    for y in range(0, h, 16):
        img[y] = hx("6A4524")
    return img


def line(img, x0, y0, x1, y1, t, col):
    h, w = img.shape[:2]
    Y, X = np.mgrid[:h, :w]
    dx, dy = x1 - x0, y1 - y0
    d = ((X - x0) * dy - (Y - y0) * dx) / np.hypot(dx, dy)
    m = np.abs(d) < t
    img[m] = hx(col)
    img[(np.abs(d - t * .8) < .8)] = hx(col) * .6
    img[(np.abs(d + t * .8) < .6)] = np.minimum(255, hx(col) * 1.15)
    return img


def barn_door(r, w, h, col="9C2A20", trim="E8E0CC", leaves=1):
    img = boards(r, w, h, col, 8, paint=.05)
    t = 5 if h >= 64 and w >= 64 else 3
    lw = w // leaves
    for i in range(leaves):
        s = np.s_[:, i * lw:(i + 1) * lw]
        p = img[s]
        mids = [(0, h)] if h < 110 else [(0, h // 2), (h // 2, h)]
        for a, b in mids:
            q = p[a:b]
            line(q, 0, 0, lw, b - a, t * .55, trim)
            line(q, 0, b - a, lw, 0, t * .55, trim)
            for y in (0, b - a - t):
                beam(q, y, y + t, r, trim)
        post(p, 0, t, r, trim)
        post(p, lw - t, lw, r, trim)
    return img


def crate(r, w, h, col="A8743A"):
    img = np.zeros((h, w, 3))
    c = 64 if w % 64 == 0 and h % 64 == 0 else min(w, h)
    for y in range(0, h, c):
        for x in range(0, w, c):
            b = boards(r, c, c, col, 8, True)
            line(b, 0, 0, c, c, 4, "8A5828")
            for k in (0, c - 7):
                beam(b, k, k + 7, r, "8A5828")
                post(b, k, k + 7, r, "8A5828")
            b[0] *= .4
            b[:, 0] *= .4
            hh, ww = img[y:y + c, x:x + c].shape[:2]
            img[y:y + c, x:x + c] = b[:hh, :ww]
    return img


def shelf(r, w, h):                                   # tool and jar shelves: what used to be computers
    img = boards(r, w, h, "5A3C22", 16)
    step = 32 if h >= 64 else max(16, h // 2)
    for y in range(step - 4, h, step):
        x = 3
        while x < w - 9:
            k = r.integers(4)
            jw, jh = int(r.integers(6, 11)), int(r.integers(9, min(20, step - 8) + 1))
            if x + jw > w - 2:
                break
            c = hx(["C83820", "E0A830", "58902C", "D8D8D0", "8A5A2A", "4060B0"][r.integers(6)])
            s = np.sin(np.linspace(.35, 2.8, jw))[None, :, None]
            y0 = max(0, y - jh)
            img[y0:y, x:x + jw] = c * (.45 + .7 * s)
            img[y0:y0 + 2, x:x + jw] = hx("B0B4B8") * (.5 + .6 * s[0])
            if k == 0:
                img[y - jh // 2:y - jh // 2 + 3, x + 1:x + jw - 1] = hx("F0E8D0")
            x += jw + int(r.integers(2, 7))
        beam(img, y, y + 4, r, "A8743A", 32)
    return img


RED, GREY, BROWN, DARK, WHITEW = "A83026", "9A9284", "84603A", "5C4228", "CFC8B4"
WALLS = [
    (r"^(BIGDOOR)", lambda r, w, h, n: barn_door(r, w, h, *[("9C2A20", "E8E0CC"), ("6A4A2A", "B89058"), ("4A6A34", "E0D8C0"), ("7A2018", "D8B878")][int(n[-1:] or 0) % 4], 2 if w >= 128 else 1)),
    (r"^(DOORBLU)", lambda r, w, h, n: beam(boards(r, w, h, "2840E0", 8), h // 2 - 4, h // 2 + 4, r, "6078FF")),
    (r"^(DOORRED)", lambda r, w, h, n: beam(boards(r, w, h, "D81810", 8), h // 2 - 4, h // 2 + 4, r, "FF6050")),
    (r"^(DOORYEL)", lambda r, w, h, n: beam(boards(r, w, h, "F0D020", 8), h // 2 - 4, h // 2 + 4, r, "FFF080")),
    (r"^(DOORTRAK|DOORSTOP|DOORHI)", lambda r, w, h, n: boards(r, w, h, "5A3C22", 8, nails=False)),
    (r"^(DOOR|SPCDOOR|WOODMET[2-4])", lambda r, w, h, n: barn_door(r, w, h, *[("9C2A20", "E8E0CC"), ("7A5A34", "C8A468")][len(n) % 2])),
    (r"^(CRAT)", lambda r, w, h, n: crate(r, w, h, "A8743A" if "2" not in n else "8E8274")),
    (r"^(COMPSPAN|COMPWERD|COMPOHSO|COMPTILE|TEKWALL|TEKGREN|TEKBRON|SILVER|SPACEW|COMPSTA)", lambda r, w, h, n: tin(r, w, h, "8A9098", .1 + .3 * r.random())),
    (r"^(COMP)", lambda r, w, h, n: shelf(r, w, h)),
    (r"^(LITEBLU)", lambda r, w, h, n: lamp(boards(r, w, h, "4A5A78", 8), w // 2, h // 2, max(.4, min(w, h) / 40))),
    (r"^(LITE|SLADRIP)", lambda r, w, h, n: strip(r, w, h)),
    (r"^(SUPPORT|BRNPOIS2|SHAWN|EGSUPRT|AQSUPP|AQTRIM)", lambda r, w, h, n: post(boards(r, w, h, "7A5430", w, nails=False), 0, max(2, w // 8), r)),
    (r"^(STEP|PLAT|STAIR|TREAD)", lambda r, w, h, n: boards(r, w, h, "9A7446", 8 if h <= 16 else 16, True)),
    (r"^(METAL|PIPE|BRONZE|AQMETL|AQRUST|NUKE24|SLAD|NUKESLAD|SHAWN)", lambda r, w, h, n: tin(r, w, h, "96866E" if n[0] in "BMA" else "8A9098", .3 + .35 * r.random())),
    (r"^(STONE|GSTONE|GSTVINE|GSTLION|GSTSATYR|GSTGARG|GRAY|ROCKRED|SP_ROCK|ASHWALL|ICKWALL|CEMENT|MARB|BLAKWAL|BSTONE|TANROCK|ZIMMER|ROCK)",
     lambda r, w, h, n: stones(r, w, h, {"R": "A0583C", "M": "9A9484", "I": "B0AA9C", "C": "B4AC9A", "B": "565250", "A": "6E665C"}.get(n[0], "8E867A" if n[:2] != "GS" else "76805C"), 14 + 4 * int(r.integers(3)))),
    (r"^(BRICK|BIGBRIK|BRICKLIT|REDWALL|A-.*BRK|A-DBRI|MC|PANBOOK|PANEL)", lambda r, w, h, n: bricks(r, w, h, ["A04A34", "8A5040", "A87858"][r.integers(3)])),
    (r"^(SKIN|SKSNAKE|SKSPINE|SKULWALL|SP_HOT|SP_FACE|SP_DUDE|FIREBLU|FIREWALA|GSTFONT)", lambda r, w, h, n: hay(r, w, h)),
    (r"^(STARTAN|STARG|STARBR|STARGR)", lambda r, w, h, n: trim(boards(r, w, h, {"3": RED, "2": WHITEW, "1": "A06A3A"}.get(n[-1], RED), 16, paint=.12), r)),
    (r"^(BROWN96|BROWN1$|BROWN144|BROWNPIP|BROWNHUG)", lambda r, w, h, n: trim(boards(r, w, h, "B4322A" if n != "BROWN144" else BROWN, 16, paint=.1), r, "E8E0CC" if n != "BROWN144" else "5A3A1E")),
    (r"^(BROVINE|GRAYVINE|BROWNGRN|SLAD)", lambda r, w, h, n: trim(boards(r, w, h, "6A7848" if "GRN" in n else GREY, 16, paint=.2), r)),
    (r"^(WOOD|BROWN|NUKEDGE|NUKEPOIS|BRNSM|BRNBIG|BRNPOIS|BRNBOIS|SHAWN|WOODMET1)", lambda r, w, h, n: boards(r, w, h, BROWN if n != "NUKEDGE1" else DARK, 16)),
]
KEEP = re.compile(r"^(SKY|.*FALL|EXIT|AQWALL|DBRAIN|ZZ|FIRE|ROCKRED[23]|SW[12]|WARP|BLODRIP|BLODGR|AASHITTY|AASTINKY|.*(FACE|SATYR|LION|GARG|DEMON|FAC\d))")


def trim(img, r, col="5A3A1E"):                       # a beam along the top and the foot of a tall wall
    if img.shape[0] >= 96:
        beam(img, 0, 8, r, col)
        beam(img, img.shape[0] - 8, img.shape[0], r, col)
    return img


def shade(new, old, amount=.36):
    a, b = new.mean(), max(12, old.mean())
    return np.clip(new * (1 - amount + amount * np.clip(b / a, .42, 1.25) * 1.12), 0, 255)


def wall(name, old, solid):
    """the new picture for a wall, or None to keep the old one"""
    h, w = old.shape[:2]
    if KEEP.match(name) or solid < .985:
        return None
    r = rng(name)
    for pat, fn in WALLS:
        if re.match(pat, name):
            return shade(fn(r, w, h, name), old, 0 if name.startswith(("DOORBLU", "DOORRED", "DOORYEL", "LITE")) else .36)
    col = ["B4322A", "B4322A", GREY, BROWN, WHITEW][r.integers(5)]
    return shade(trim(boards(r, w, h, col, 16, paint=.1 if col != BROWN else 0), r, "E8E0CC" if col[0] == "B" else "5A3A1E"), old)


def switch(name, base, box, on):
    """boards with a lever where the old switch was"""
    r = rng(name[3:])
    h, w = base.shape[:2]
    img = shade(boards(r, w, h, RED if r.random() < .4 else BROWN, 16), base)
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    s = 13
    a, b, c, d = max(0, cy - s), min(h, cy + s), max(0, cx - s), min(w, cx + s)
    img[a:b, c:d] = hx("4A4E54")
    img[a:a + 2, c:d] = hx("9AA0A8")
    img[b - 2:b, c:d] = 20
    img[a:b, d - 2:d] = 28
    img[a:b, c:c + 2] = hx("9AA0A8")
    Y, X = np.mgrid[:h, :w]
    tip = cy + (7 if on else -7)
    stick = (np.abs(X - cx) < 2) & (Y >= min(cy, tip)) & (Y <= max(cy, tip))
    img[(np.abs(X - cx) < 3) & (np.abs(Y - cy) < 10)] = 18
    img[stick] = hx("C8CED6")
    q = np.hypot(X - cx, Y - tip)
    img[q < 4.6] = hx("40E030" if on else "F02010")
    img[np.hypot(X - cx + 1.4, Y - tip + 1.4) < 1.5] = hx("FFE8D0")
    return img


def mud(k, r):
    img = dirt(r, 64, 64, "5E4426", 0, 26)
    Y, X = np.mgrid[:64, :64]
    for i in range(7):
        x, y, z = r.integers(64), r.integers(64), 2 + (i + k) % 3 * 1.7
        d = np.hypot((X - x + 32) % 64 - 32, ((Y - y + 32) % 64 - 32))
        img[np.abs(d - z) < .8] = hx("A8885A")
    return np.roll(img, k * 3, 0)


def pond(k, r):
    q = r.normal(0, 1, (64, 64))
    a = smooth(np.random.default_rng(1), 64, 64, 2, 6)
    b = smooth(np.random.default_rng(2), 64, 64, 2, 6)
    n = np.roll(a, k * 16, 1) + np.roll(b, -k * 16, 1)
    img = hx("2E5A6A") + (n * 26 + q * 2)[..., None]
    img[np.abs(n - .35) < .05] = hx("8FB8B8")
    return img


def rafters(r, col="6E4E2C", pitch=32):
    img = boards(r, 64, 64, col, 8, True, False)
    for x in range(0, 64, pitch):
        post(img, x, x + 7, r, "4E341C")
    return img


def flat(name, old):
    r = rng(name)
    m = lambda p: re.match(p, name)
    if m(r"^(F_SKY|LAVA|BLOOD|GATE|DUMMY|COMP|CONS|SFLR5|SFLR4)"):
        return None
    if m(r"^(NUKAGE|SLIME0)"):
        return mud(int(name[-1]) % 4, rng(name[:-1]))
    if m("^[FS]WATER"):
        return pond(int(name[-1]) - 1, rng(name[:-1]))
    if m("^GRASS"):
        return grass(r, 64, 64)
    if m("^TLITE"):
        img = rafters(r)
        for x, y in ((16, 16), (48, 48)):
            img = lamp(img, x, y, .8)
        return img
    if m("^CEIL1_2|^CEIL1_3|^GRNLITE|^FLAT17|^FLAT22|^FLAT2$|^FLOOR1_7|^CEIL3_[46]|^FLAT18"):
        return lamp(rafters(r), 32, 32, 1.5)
    if m("^CRATOP"):
        return crate(r, 64, 64, "A8743A" if name[-1] == "1" else "8E8274")
    if m("^(CEIL)"):
        return shade(rafters(r, ["6E4E2C", "80603A", "7A3A24"][r.integers(3)]), old)
    if m("^(FLAT14|FLOOR1_1)"):
        return boards(r, 64, 64, "3A4C98", 8)
    if m("^(STEP|FLAT20|FLAT23|FLAT5$|FLAT5_[1245]|FLOOR0|FLOOR3|FLAT4|FLAT3|FLOOR4_[1568])"):
        g = boards(r, 64, 64, ["8E6A40", "7E7468", "6E4E2E"][r.integers(3)], 16 if r.random() < .5 else 8, r.random() < .5)
        for _ in range(14):
            x, y = r.integers(58), r.integers(63)
            for k in range(r.integers(3, 6)):
                g[y + k % 2, x + k] = hx("D8B450")
        return shade(g, old)
    if m("^(FLAT19|FLOOR5|FLAT1$|FLAT8|FLAT9|DEM1|SFLR6|FLOOR6)"):
        return shade(dirt(r, 64, 64, "9A7638", 230, 20), old, .35)
    if m("^(RROCK0[1-9]|RROCK1[0-9]|FLAT10|MFLR|FLAT5_[3678]|SLIME1)"):
        return shade(dirt(r, 64, 64, "7E5C38", 12, 28, 40), old)
    if m("^(RROCK20|FLAT1_|SFLR7)"):
        return shade(stones(r, 64, 64, "8A8274", 14), old)
    if r.random() < .5:
        return shade(boards(r, 64, 64, "8E6A40", 16, r.random() < .5), old)
    return shade(dirt(r, 64, 64, "86623C", 60, 22, 16), old)


def fence(name, h, w, old):
    """see-through fence instead of steel bars"""
    r = rng(name)
    img, m = np.zeros((h, w, 3)), np.zeros((h, w), bool)
    top = int(np.argmax(old.any(1)))
    foot = h - int(np.argmax(old.any(1)[::-1]))
    for x in range(1, w - 5, 12):
        img[top:foot, x:x + 7] = boards(r, 7, foot - top, "A8845A", 7, nails=False)
        m[top:foot, x:x + 7] = True
        if not top:
            continue
        m[top, x:x + 2] = m[top, x + 5:x + 7] = False
    for y in range(top + 8, foot - 6, 40):
        beam(img, y, y + 6, r, "8A6238", 12)
        m[y:y + 6] = True
    return img, m


def sky(k, w=256, h=128):
    """evening on the farm; k = episode"""
    r = np.random.default_rng(40 + k)
    top, low, sun, land = [("5A2C38", "F09040", "FFE8A0", "20301A"), ("301C28", "B04C28", "F0C080", "1C1A14"), ("401008", "F04818", "FFE060", "1A0C08"), ("48405C", "E0A090", "FFF4D8", "1C2C24")][k]
    Y, X = np.mgrid[:h, :w].astype(float)
    t = np.clip(Y / 100, 0, 1) ** 1.5
    img = hx(top) * (1 - t)[..., None] + hx(low) * t[..., None]
    c = smooth(r, h, w, 3, 22) * .7 + smooth(r, h, w, 1.5, 7) * .5
    img = img + (np.clip(c - .12, 0, 1) * 150 * (.4 + t))[..., None] * np.array([1, .72, .6])
    d = np.hypot(X - 178, Y - 70)
    img = img + (np.clip(1 - d / 60, 0, 1) ** 2 * 120)[..., None] * np.array([1, .8, .4])
    img[d < 13] = hx(sun)
    x = X[0]
    f = lambda a, p, q, s: a + s * np.sin(x * 2 * np.pi * p / w + q) + s * .5 * np.sin(x * 2 * np.pi * (p * 2 + 1) / w + q * 2)
    for y0, p, q, s, mix in ((84, 2, 1, 5, .55), (96, 3, 3, 4, .3), (108, 2, 5, 3, .05)):
        m = Y > f(y0, p, q, s)
        img[m] = hx(land) * (1 - mix) + hx(low) * mix * .8
        if y0 == 96:
            D = hx(land) * .55
            box = lambda a, b, c, e, col=D: img.__setitem__(np.s_[int(b):int(e), int(a):int(c)], col)
            box(52, 72, 92, 100)                      # barn
            for i in range(20):
                box(48 + (i if i < 8 else 8 + (i - 8) * 1.1), 72 - (i * 1.4 if i < 8 else 11 + (i - 8) * .5), 96 - (i if i < 8 else 8 + (i - 8) * 1.1), 73)
            box(66, 84, 78, 100, hx("FFC850"))
            box(71, 84, 73, 100)
            box(69, 62, 75, 68, hx("FFC850"))
            box(98, 52, 110, 100)                     # silo
            for i in range(6):
                box(98 + i, 52 - i, 110 - i, 53)
            for i in range(44):                       # windmill tower
                a = i * .13
                img[56 + i, int(222 - a)] = D
                img[56 + i, int(222 + a)] = D
                if i % 8 == 0:
                    box(222 - a, 56 + i, 223 + a, 57 + i)
            for a in np.arange(12) * np.pi / 6:
                for q2 in np.arange(2, 13, .4):
                    img[int(56 + np.sin(a) * q2), int(222 + np.cos(a) * q2)] = D
    for i in range(0, w, 16):                         # fence
        img[104:116, i:i + 2] = hx(land) * .35
    img[107:108] = hx(land) * .35
    img[111:112] = hx(land) * .35
    img = img + r.normal(0, 5, (h, w))[..., None]
    return np.clip(img, 0, 255)
