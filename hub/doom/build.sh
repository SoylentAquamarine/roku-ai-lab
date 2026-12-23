#!/bin/bash
# Builds Doom for the hub and fetches the free Freedoom levels.   bash hub/doom/build.sh <HUB_BASE>/doom
# Needs gcc, git, curl, python3 with numpy. The engine is GPL-2.0 (doomgeneric), Freedoom is BSD; neither is copied into this repo.
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd)
OUT=${1:?where to put it, e.g. /srv/roku-ai-hub/doom}
ENGINE=e257a09527062bfb986b6e5e0780839b6cbd5b71
STB=https://raw.githubusercontent.com/nothings/stb/master/stb_image_write.h
STB_SHA=5d89edc8bffd848f3e138b2a1dbec67aadbed591894bde16ade7c83dc233af9b
FD=0.13.0
mkdir -p "$OUT"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
git clone -q https://github.com/ozkl/doomgeneric "$T/dg"
git -C "$T/dg" checkout -q "$ENGINE"
D="$T/dg/doomgeneric"
curl -sfL "$STB" -o "$D/stb_image_write.h"
echo "$STB_SHA  $D/stb_image_write.h" | sha256sum -c --quiet
cp "$SRC/barn_doom.c" "$D/"
# Freedoom's levels are bigger than 1993's limits: raise them
sed -i 's/^#define MAXVISPLANES.*/#define MAXVISPLANES 2048/; s/^#define MAXOPENINGS.*/#define MAXOPENINGS (SCREENWIDTH*512)/' "$D/r_plane.c"
sed -i 's/^#define MAXDRAWSEGS.*/#define MAXDRAWSEGS 4096/' "$D"/r_defs.h "$D"/r_bsp.h 2>/dev/null || true
sed -i 's/^#define MAXVISSPRITES.*/#define MAXVISSPRITES 1024/' "$D/r_things.h"
sed -i 's/^#define MAXSEGS.*/#define MAXSEGS 512/' "$D/r_bsp.c"
sed -i 's/^#include <SDL_mixer.h>.*//; s/&DG_sound_module,/\&DG_sound_module,/; s/music_module = &DG_music_module;/;/' "$D/i_sound.c"
cd "$D"
files=$(ls *.c | grep -vE '^(doomgeneric_|i_sdl|i_allegro|mus2mid|i_main|gusconf|icon)')
gcc -O2 -w -DFEATURE_SOUND -DNORMALUNIX -DLINUX -D_DEFAULT_SOURCE $files -o "$OUT/barn_doom" -lm -lpthread
if [ ! -f "$OUT/freedoom1.wad" ]; then
  curl -sfL "https://github.com/freedoom/freedoom/releases/download/v$FD/freedoom-$FD.zip" -o "$T/fd.zip"
  python3 - "$T/fd.zip" "$OUT" <<'P'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    for n in z.namelist():
        base = n.rsplit("/", 1)[-1]
        if base in ("freedoom1.wad", "COPYING.txt", "CREDITS.txt"):
            open(f"{sys.argv[2]}/{base if base.endswith('.wad') else 'FREEDOOM-' + base}", "wb").write(z.read(n))
P
fi
echo "7323bcc168c5a45ff10749b339960e98314740a734c30d4b9f3337001f9e703d  $OUT/freedoom1.wad" | sha256sum -c --quiet
# our own pictures: drawn here, then put into Freedoom's file
python3 "$SRC/make_barn_art.py" "$OUT/freedoom1.wad" "$T/barn.wad"
mkdir -p "$OUT/barn"
python3 "$SRC/merge_wad.py" "$OUT/freedoom1.wad" "$T/barn.wad" "$T/new.wad"
mv "$T/new.wad" "$OUT/barn/freedoom1.wad"
# sounds, as WAV files the hub hands to the TVs
python3 "$SRC/../../tools/make_sounds.py" "" "$T/voices"
python3 "$SRC/make_sounds_wad.py" "$OUT/freedoom1.wad" "$T/voices" "$OUT/../www/sounds/doom"
echo "Doom is ready in $OUT"
