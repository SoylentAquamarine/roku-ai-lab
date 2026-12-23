"""A tiny 3D renderer for making Doom sprites: models are lists of balls and limbs, lit, turned to any angle and
reduced to Doom's 256 colours. Units are Doom pixels; x right, y up, z toward the viewer; models face +z."""
import struct
import numpy as np

SS = 3
_rng = np.random.default_rng(7)
GRAIN = _rng.normal(0, 1, (900, 1300))


def hx(c):
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def rot(ax=0, ay=0, az=0):
    a, b, c = np.radians([ax, ay, az])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def ball(c, r, col, R=None, pat=None, glow=0):
    r = np.array([r] * 3 if np.isscalar(r) else r, float)
    return {"k": "e", "c": np.array(c, float), "r": r, "R": np.eye(3) if R is None else R, "col": hx(col), "pat": pat, "glow": glow}


def limb(a, b, ra, rb, col, pat=None, glow=0):
    return {"k": "l", "a": np.array(a, float), "b": np.array(b, float), "ra": ra, "rb": rb, "col": hx(col), "pat": pat, "glow": glow}


def move(prims, R=np.eye(3), t=(0, 0, 0), s=1.0, about=(0, 0, 0)):
    t, about = np.array(t, float), np.array(about, float)
    out = []
    for p in prims:
        p = dict(p)
        f = lambda v: R @ ((v - about) * s) + about + t
        if p["k"] == "e":
            p["c"], p["R"], p["r"] = f(p["c"]), R @ p["R"], p["r"] * s
        else:
            p["a"], p["b"], p["ra"], p["rb"] = f(p["a"]), f(p["b"]), p["ra"] * s, p["rb"] * s
        out.append(p)
    return out


def _spots(q, n):                                    # cow hide
    return (np.sin(q[0] * .42 + n) + np.sin(q[1] * .37 + 1.7 * n) + np.sin(q[2] * .4 + .6 * n)) > .75


def _paint(p, X, Y, Z, off):
    col = np.broadcast_to(p["col"], X.shape + (3,)).copy()
    pat = p["pat"]
    if pat is None:
        return col
    o = p["c"] if p["k"] == "e" else p["a"]
    q = (p["R"].T @ np.stack([X - o[0], Y - o[1], Z - o[2]]).reshape(3, -1)).reshape((3,) + X.shape) if p["k"] == "e" \
        else np.stack([X - o[0], Y - o[1], Z - o[2]])
    kind, c2 = pat[0], hx(pat[1])
    size = pat[2] if len(pat) > 2 else 3
    if kind == "spots":
        m = _spots(q, size)
    elif kind == "plaid":
        m = (np.floor(q[0] / size) + np.floor(q[1] / size)) % 2 == 0
        col[(np.floor(q[0] / size) % 2 == 0)] *= .72
    elif kind == "rows":
        m = np.floor((q[0] + q[1] * .2) / size) % 2 == 0
    elif kind == "kernels":
        m = (np.mod(q[2] + q[0] * .1, size) < size * .28) | (np.mod(np.arctan2(q[1], q[0]) * 3.2, 1.0) < .24)
    elif kind == "bands":
        m = np.mod(q[2] if p["k"] == "e" else q[1] + q[2], size) < size * .3
    elif kind == "ribs":                             # pumpkin
        m = np.mod(np.arctan2(q[0], q[2]) * 3, 1.0) < .2
    else:                                            # straw
        m = (np.sin(q[0] * 3.1 + q[1] * .9) + np.sin(q[1] * 2.3 - q[0] * 1.7)) > .3
    col[m] = c2
    return col


def render(prims, box, spin=0, light=(-.5, .75, .75)):
    """box = (x0, y0, x1, y1) in units -> float RGB and mask, one pixel per unit"""
    if spin:
        prims = move(prims, rot(0, spin))
    x0, y0, x1, y1 = box
    w, h = int(round((x1 - x0) * SS)), int(round((y1 - y0) * SS))
    xs, ys = x0 + (np.arange(w) + .5) / SS, y1 - (np.arange(h) + .5) / SS
    depth = np.full((h, w), -1e9)
    img = np.zeros((h, w, 3))
    L = np.array(light) / np.linalg.norm(light)

    def put(p, cx, cy, ex, ey, solve):
        i0, i1 = max(0, int((cx - ex - x0) * SS)), min(w, int((cx + ex - x0) * SS) + 2)
        j0, j1 = max(0, int((y1 - cy - ey) * SS)), min(h, int((y1 - cy + ey) * SS) + 2)
        if i0 >= i1 or j0 >= j1:
            return
        X, Y = np.meshgrid(xs[i0:i1], ys[j0:j1])
        ok, Z, N = solve(X, Y)
        d = depth[j0:j1, i0:i1]
        ok = ok & (Z > d)
        if not ok.any():
            return
        d[ok] = Z[ok]
        lam = np.clip(N[0] * L[0] + N[1] * L[1] + N[2] * L[2], 0, 1)
        sh = .34 + .82 * lam + .25 * np.clip(N[2], 0, 1) ** 24 * 0 - .12 * (1 - np.clip(N[2], 0, 1)) ** 2
        sh = sh + GRAIN[j0:j1, i0:i1] * .035
        sh = sh * (1 - p["glow"]) + 1.05 * p["glow"]
        c = _paint(p, X, Y, Z, None) * sh[..., None]
        img[j0:j1, i0:i1][ok] = c[ok]

    for p in prims:
        if p["k"] == "e":
            A = p["R"] @ np.diag(1 / p["r"] ** 2) @ p["R"].T
            ext = np.sqrt(np.diag(p["R"] @ np.diag(p["r"] ** 2) @ p["R"].T))
            c = p["c"]

            def solve(X, Y, A=A, c=c):
                dx, dy = X - c[0], Y - c[1]
                a = A[2, 2]
                b = A[0, 2] * dx + A[1, 2] * dy
                k = A[0, 0] * dx * dx + 2 * A[0, 1] * dx * dy + A[1, 1] * dy * dy - 1
                D = b * b - a * k
                dz = (-b + np.sqrt(np.maximum(D, 0))) / a
                q = np.stack([dx, dy, dz])
                N = np.tensordot(A, q, 1)
                return D > 0, dz + c[2], N / (np.linalg.norm(N, axis=0) + 1e-9)
            put(p, c[0], c[1], ext[0], ext[1], solve)
        else:
            a, b, ra, rb = p["a"], p["b"], p["ra"], p["rb"]
            n = int(np.clip(np.linalg.norm(b - a) / max(.25, min(ra, rb) * .16), 2, 90))
            for t in np.linspace(0, 1, n):
                c, r = a + (b - a) * t, ra + (rb - ra) * t

                def solve(X, Y, c=c, r=r):
                    dx, dy = X - c[0], Y - c[1]
                    D = r * r - dx * dx - dy * dy
                    dz = np.sqrt(np.maximum(D, 0))
                    return D > 0, dz + c[2], np.stack([dx, dy, dz]) / r
                put(p, c[0], c[1], r, r, solve)
    hit = (depth > -1e8).astype(float)
    H, W = h // SS, w // SS
    f = lambda a: a[:H * SS, :W * SS].reshape(H, SS, W, SS, -1).mean((1, 3))
    cov = f(hit)[..., 0]
    rgb = f(img * hit[..., None]) / np.maximum(cov, 1e-6)[..., None]
    return np.clip(rgb, 0, 255), cov > .42


class Palette:
    def __init__(self, raw):
        self.p = np.frombuffer(raw[:768], np.uint8).reshape(256, 3).astype(float)
        g = (np.arange(32) * 8 + 4).astype(float)
        c = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
        w = np.array([.7, 1.0, .55])
        self.lut = np.concatenate([(((q[:, None] - self.p[None]) * w) ** 2).sum(-1).argmin(1) for q in np.array_split(c, 64)]).astype(np.uint8)

    def index(self, rgb):
        q = np.clip(rgb, 0, 255).astype(int) >> 3
        return self.lut[q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]]


def patch(idx, mask, left, top):
    """Doom's picture format: columns made of posts"""
    h, w = idx.shape
    cols, body = [], bytearray()
    for x in range(w):
        cols.append(8 + 4 * w + len(body))
        y, m, prev = 0, mask[:, x], -1
        while y < h:
            if not m[y]:
                y += 1
                continue
            e = y
            while e < h and m[e] and e - y < 128:
                e += 1
            body += bytes([y, e - y, 0]) + idx[y:e, x].tobytes() + b"\0"
            y = e
        body += b"\xff"
    return struct.pack("<hhhh", w, h, int(left), int(top)) + struct.pack(f"<{w}i", *cols) + bytes(body)


def sprite(pal, prims, spin=0, reach=(80, 10, 130), floor=0):
    """prims -> cropped (idx, mask, left, top); the model's origin stands on the floor"""
    wide, below, high = reach
    rgb, m = render(prims, (-wide, -below, wide, high), spin)
    if not m.any():
        m[high, wide] = True
    ys, xs = np.where(m)
    a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return pal.index(rgb[a:b, c:d]), m[a:b, c:d], wide - c, high - a + floor
