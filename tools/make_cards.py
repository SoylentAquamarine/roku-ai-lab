#!/usr/bin/env python3
"""Draws the decks of cards the hub serves at /cards/<deck>/<card>.png (AS, 10H, KD ... and back).

  python3 tools/make_cards.py <Vector-Playing-Cards/cards-svg> channels/roku-ai-ui/images hub/web/cards

classic    Byron Knoll's public domain vector cards (https://github.com/notpeter/Vector-Playing-Cards), needs resvg-py
barnyard   our own: farm animals for jacks, queens and kings
bigprint   our own: one huge number and suit, easy to read from the couch
fourcolor  bigprint with a colour per suit
Needs Pillow and the free DejaVu Sans font.
"""
import io, os, sys
from PIL import Image, ImageDraw, ImageFont

W, H, BIG = 210, 300, 3
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = "SHDC"
RED, INK, FACE = "#c9281f", "#15181f", "#fbf9f3"
L, C, R = 0.30, 0.5, 0.70
PIPS = {1: [(C, .5)], 2: [(C, .2), (C, .8)], 3: [(C, .2), (C, .5), (C, .8)], 4: [(L, .2), (R, .2), (L, .8), (R, .8)],
        5: [(L, .2), (R, .2), (C, .5), (L, .8), (R, .8)], 6: [(L, .2), (R, .2), (L, .5), (R, .5), (L, .8), (R, .8)],
        7: [(L, .2), (R, .2), (C, .35), (L, .5), (R, .5), (L, .8), (R, .8)],
        8: [(L, .2), (R, .2), (C, .35), (L, .5), (R, .5), (C, .65), (L, .8), (R, .8)],
        9: [(L, .2), (R, .2), (L, .4), (R, .4), (C, .5), (L, .6), (R, .6), (L, .8), (R, .8)],
        10: [(L, .2), (R, .2), (C, .3), (L, .4), (R, .4), (L, .6), (R, .6), (C, .7), (L, .8), (R, .8)]}


def blank(fill=FACE, edge="#8d8878"):
    im = Image.new("RGBA", (W * BIG, H * BIG), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((2, 2, W * BIG - 3, H * BIG - 3), 16 * BIG, fill=fill, outline=edge, width=2 * BIG)
    return im


def suit(images, s, size, color):
    a = Image.open(os.path.join(images, f"suit-{SUITS.index(s)}.png")).getchannel("A").crop()
    a = a.crop(a.getbbox())
    w = max(1, round(size * a.width / a.height))
    a = a.resize((w * BIG, size * BIG), Image.LANCZOS)
    im = Image.new("RGBA", a.size, color)
    im.putalpha(a)
    return im


def put(im, pic, cx, cy):
    im.alpha_composite(pic, (round(cx * BIG - pic.width / 2), round(cy * BIG - pic.height / 2)))


def text(im, t, cx, cy, size, color):
    f = ImageFont.truetype(BOLD, size * BIG)
    ImageDraw.Draw(im).text((cx * BIG, cy * BIG), t, font=f, fill=color, anchor="mm")


def save(im, out, name):
    im = im.resize((W, H), Image.LANCZOS)
    im.quantize(96, method=Image.Quantize.FASTOCTREE).save(os.path.join(out, name + ".png"), optimize=True)


def corners(im, images, rank, s, color):
    for _ in range(2):
        text(im, rank, 27, 30, 40 if rank != "10" else 34, color)
        put(im, suit(images, s, 28, color), 27, 66)
        im = im.rotate(180)
    return im


def barnyard(images, out):
    who = {"J": "farm-9", "Q": "farm-0", "K": "farm-1"}
    tone = {"S": "#dfe7ee", "H": "#f7dfd8", "D": "#f7eacb", "C": "#dcebd6"}
    for s in SUITS:
        color = RED if s in "HD" else INK
        for i, rank in enumerate(RANKS):
            im = blank()
            if rank in who:
                ImageDraw.Draw(im).rounded_rectangle((50 * BIG, 40 * BIG, 160 * BIG, 260 * BIG), 10 * BIG, fill=tone[s])
                a = Image.open(os.path.join(images, who[rank] + ".png")).convert("RGBA")
                a = a.resize((112 * BIG, 101 * BIG), Image.LANCZOS)
                put(im, a, 105, 98)
                put(im, a.rotate(180), 105, 202)
            elif rank == "A":
                put(im, suit(images, s, 120, color), 105, 150)
            else:
                for x, y in PIPS[i + 1]:
                    p = suit(images, s, 40, color)
                    put(im, p if y <= 0.5 else p.rotate(180), x * W, y * H)
            save(corners(im, images, rank, s, color), out, rank + s)
    im = blank("#a83a30", "#f7efe2")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14 * BIG, 14 * BIG, (W - 14) * BIG, (H - 14) * BIG), 9 * BIG, outline="#f7efe2", width=3 * BIG)
    egg = Image.open(os.path.join(images, "egg.png")).getchannel("A").resize((21 * BIG, 25 * BIG), Image.LANCZOS)
    pic = Image.new("RGBA", egg.size, "#c4574c")
    pic.putalpha(egg)
    for r in range(8):
        for c in range(5):
            put(im, pic, 41 + c * 32, 38 + r * 32)
    d.ellipse((45 * BIG, 90 * BIG, 165 * BIG, 210 * BIG), fill="#f7efe2")
    put(im, Image.open(os.path.join(images, "hen.png")).convert("RGBA").resize((92 * BIG, 83 * BIG), Image.LANCZOS), 105, 150)
    save(im, out, "back")


def bigprint(images, out, colors, back):
    for s in SUITS:
        for rank in RANKS:
            im = blank()
            text(im, rank, 105, 92, 150 if rank != "10" else 128, colors[s])
            put(im, suit(images, s, 112, colors[s]), 105, 218)
            save(im, out, rank + s)
    im = blank(back, "#f7efe2")
    d = ImageDraw.Draw(im)
    for k in range(4):
        g = (20 + k * 22) * BIG
        d.rounded_rectangle((g, g, W * BIG - g, H * BIG - g), 8 * BIG, outline="#f7efe2", width=4 * BIG)
    save(im, out, "back")


def classic(svgs, out):
    import resvg_py
    for s in SUITS:
        for rank in RANKS:
            svg = open(os.path.join(svgs, f"{rank}{s}.svg"), encoding="utf-8").read().replace("pt\"", "\"", 2)   # resvg wants no units
            png = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=W * BIG))
            art = Image.open(io.BytesIO(png)).convert("RGBA").resize(((W - 6) * BIG, (H - 6) * BIG), Image.LANCZOS)
            im = blank("#ffffff")
            mask = Image.new("L", art.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, art.width - 1, art.height - 1), 14 * BIG, fill=255)
            a = Image.composite(art, Image.new("RGBA", art.size, "#ffffff"), art.getchannel("A"))
            im.paste(a, (3 * BIG, 3 * BIG), mask)
            save(im, out, rank + s)
    im = blank("#f7f5ee")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12 * BIG, 12 * BIG, (W - 12) * BIG, (H - 12) * BIG), 9 * BIG, fill="#23508f")
    for k in range(-H, W + H, 14):
        d.line((k * BIG, 0, (k + H) * BIG, H * BIG), fill="#7fa3d1", width=2 * BIG)
        d.line((k * BIG, H * BIG, (k + H) * BIG, 0), fill="#7fa3d1", width=2 * BIG)
    frame = blank("#f7f5ee")
    hole = Image.new("L", im.size, 255)
    ImageDraw.Draw(hole).rounded_rectangle((12 * BIG, 12 * BIG, (W - 12) * BIG, (H - 12) * BIG), 9 * BIG, fill=0)
    im.paste(frame, (0, 0), hole)
    im.putalpha(frame.getchannel("A"))
    save(im, out, "back")


if __name__ == "__main__":
    svgs, images, out = sys.argv[1:4]
    for deck in ("classic", "barnyard", "bigprint", "fourcolor"):
        os.makedirs(os.path.join(out, deck), exist_ok=True)
    barnyard(images, os.path.join(out, "barnyard"))
    bigprint(images, os.path.join(out, "bigprint"), {"S": INK, "C": INK, "H": RED, "D": RED}, "#2f5a2e")
    bigprint(images, os.path.join(out, "fourcolor"), {"S": INK, "C": "#1f7a34", "H": RED, "D": "#1d5fbf"}, "#4a3524")
    classic(svgs, os.path.join(out, "classic"))
    print("decks written to", out)
