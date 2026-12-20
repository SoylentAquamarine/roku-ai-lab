#!/usr/bin/env python3
"""Draws the TV app's interface images (standard library only, no Pillow needed).

  python3 tools/make_images.py channels/roku-ai-ui/images

  tile.9.png    white rounded rectangle, a 9-patch: Roku stretches its middle to any size and keeps the corners
                round. The app tints it with blendColor, so one image serves every tile color.
  glow.9.png    the soft halo drawn behind the highlighted tile (also tinted with blendColor)
  bg.png        background: a dark blue vertical gradient, stretched to full screen
  header.png    the header band: a faint light wash that fades out downward
  rule.png      the line under the header: bright in the middle, fading out at both ends
"""
import math, os, struct, sys, zlib


def png(path, w, h, px):
    """px(x, y) -> (r, g, b, a). Writes an RGBA PNG."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(px(x, y))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def rr_dist(x, y, w, h, r):
    """Signed distance from (x, y) to a rounded rectangle at (0, 0, w, h) with corner radius r (<0 inside)."""
    qx = abs(x - w / 2) - (w / 2 - r)
    qy = abs(y - h / 2) - (h / 2 - r)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


def nine_patch(path, size, stretch, body):
    """size x size image plus the 1-pixel 9-patch border; the middle `stretch` pixels are stretchable."""
    full = size + 2
    lo = (size - stretch) // 2 + 1
    hi = lo + stretch
    def px(x, y):
        if y == 0:
            return (0, 0, 0, 255) if lo <= x < hi else (0, 0, 0, 0)
        if x == 0:
            return (0, 0, 0, 255) if lo <= y < hi else (0, 0, 0, 0)
        if x == full - 1 or y == full - 1:
            return (0, 0, 0, 0)
        return body(x - 1 + 0.5, y - 1 + 0.5)
    png(path, full, full, px)


def main(out):
    os.makedirs(out, exist_ok=True)
    R = 18
    def tile(x, y):
        a = max(0.0, min(1.0, 0.5 - rr_dist(x, y, 64, 64, R)))   # 1-pixel antialiased edge
        return (255, 255, 255, round(a * 255))
    nine_patch(os.path.join(out, "tile.9.png"), 64, 8, tile)

    G = 16   # halo reach outside the tile
    def glow(x, y):
        d = rr_dist(x - G, y - G, 64, 64, R)
        if d <= 3:
            a = 1.0 if d <= 2.5 else max(0.0, 3 - d) * 2   # crisp 3 px ring right at the tile edge
        else:
            a = 0.55 * (1 - (d - 3) / (G - 3)) ** 2 if d < G else 0.0
        return (255, 255, 255, round(max(0.0, min(1.0, a)) * 255))
    nine_patch(os.path.join(out, "glow.9.png"), 64 + 2 * G, 8, glow)

    top, mid, bot = (24, 40, 62), (13, 23, 37), (7, 11, 19)
    def bg(x, y):
        t = y / 539
        a, b, k = (top, mid, t / 0.45) if t < 0.45 else (mid, bot, (t - 0.45) / 0.55)
        return tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3)) + (255,)
    png(os.path.join(out, "bg.png"), 4, 540, bg)

    png(os.path.join(out, "header.png"), 4, 103,
        lambda x, y: (255, 255, 255, round(18 * (1 - y / 102) + 6)))

    png(os.path.join(out, "rule.png"), 256, 2,
        lambda x, y: (255, 255, 255, round(255 * math.sin(math.pi * (x + 0.5) / 256) ** 0.6)))
    print("wrote", sorted(os.listdir(out)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "images")
