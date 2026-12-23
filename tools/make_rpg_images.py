#!/usr/bin/env python3
"""The adventure's rooms and monsters, from Dungeon Crawl Stone Soup's tiles (CC0: https://github.com/crawl/tiles).

  python3 tools/make_rpg_images.py <tiles>/releases/Nov-2015 channels/roku-ai-ui/images

foe-<name>.png   a 32 x 32 monster made 4 times bigger with sharp pixels
room-<theme>.jpg a strip of wall and floor, 1062 x 150
Tiles on the project's "unknown license" list are refused.
"""
import os, random, sys
from PIL import Image, ImageEnhance

FOES = {"rat": "mon/animals/quokka", "wolf": "mon/animals/wolf", "bee": "mon/animals/killer_bee", "yak": "mon/animals/death_yak",
        "bat": "mon/animals/bat", "skeleton": "mon/undead/skeletal_warrior", "ghoul": "mon/undead/ghoul", "imp": "mon/demons/iron_imp",
        "troll": "mon/deep_troll", "lich": "mon/undead/ancient_lich", "orb": "mon/nonliving/battlesphere", "blob": "mon/aberration/abomination_small",
        "golem": "mon/nonliving/electric_golem", "leech": "mon/animals/giant_leech", "iron": "mon/nonliving/iron_golem",
        "crystal": "mon/nonliving/crystal_guardian", "skull": "mon/undead/flying_skull", "ghost": "mon/undead/phantom",
        "moth": "mon/animals/ghost_moth", "maid": "mon/undead/lost_soul", "armor": "mon/undead/phantasmal_warrior",
        "vampire": "mon/undead/vampire_mage", "wisp": "mon/nonliving/ball_lightning", "bug": "mon/animals/soldier_ant",
        "spam": "mon/nonliving/flesh_golem", "worm": "mon/animals/worm", "bomb": "mon/nonliving/orb_of_fire", "blue": "mon/demons/blue_devil"}
ROOMS = {"fox": ("dngn/wall/brick_brown-vines", "dngn/floor/dirt"), "dungeon": ("dngn/wall/catacombs", "dngn/floor/rect_gray"),
         "space": ("dngn/wall/lab-metal", "dngn/floor/mesh"), "manor": ("dngn/wall/brick_gray", "dngn/floor/pebble_brown"),
         "network": ("dngn/wall/crystal_wall_blue", "dngn/floor/crystal_floor")}


def main(tiles, out):
    bad = set(open(os.path.join(tiles, "..", "..", "TILES_UNDER_UNKNOWN_LICENSE.md")).read().split())
    def tile(path):
        if os.path.basename(path) in bad:
            raise SystemExit(f"{path}: unknown licence")
        return Image.open(path).convert("RGBA")
    def find(name):
        for root, _d, files in os.walk(os.path.join(tiles, "mon")):
            if os.path.basename(name) + ".png" in files:
                return os.path.join(root, os.path.basename(name) + ".png")
        raise SystemExit(f"no tile {name}")
    for name, path in FOES.items():
        tile(find(path)).resize((128, 128), Image.NEAREST).save(os.path.join(out, f"foe-{name}.png"), optimize=True)
    for theme, (wall, floor) in ROOMS.items():
        rnd = random.Random(theme)
        def family(p):
            d, b = os.path.split(os.path.join(tiles, p))
            names = sorted(f for f in os.listdir(d) if f.startswith(b) and (f == b + ".png" or f[len(b):-4].strip("_").isdigit()))
            if not names:
                raise SystemExit(f"no tiles {p}")
            return [tile(os.path.join(d, n)) for n in names]
        walls, floors, S = family(wall), family(floor), 50
        im = Image.new("RGB", (1100, 150))
        for x in range(22):
            for y in range(3):
                t = rnd.choice(walls if y == 0 else floors).resize((S, S), Image.NEAREST)
                im.paste(t, (x * S, y * S), t)
        im = ImageEnhance.Brightness(im.crop((0, 0, 1062, 150))).enhance(1.35 if theme == "dungeon" else 1.05)
        im.save(os.path.join(out, f"room-{theme}.jpg"), quality=85)
    print("rooms and monsters written to", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
