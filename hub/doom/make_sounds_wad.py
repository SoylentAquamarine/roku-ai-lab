#!/usr/bin/env python3
"""Turns Freedoom's sounds into WAV files a Roku can play, and puts our barnyard voices (sounds/) over them.
python3 make_sounds_wad.py freedoom1.wad <our sounds> <output folder>      Needs numpy."""
import glob, os, shutil, struct, sys, wave
import numpy as np

src, ours, out = sys.argv[1:4]
d = open(src, "rb").read()
n, o = struct.unpack("<ii", d[4:12])
os.makedirs(out, exist_ok=True)
count = 0
for i in range(n):
    p, s, nm = struct.unpack("<ii8s", d[o + i * 16:o + i * 16 + 16])
    nm = nm.split(b"\0")[0].decode()
    if nm[:2] != "DS" or s < 40:
        continue
    _, rate, length = struct.unpack("<HHI", d[p:p + 8])
    x = np.frombuffer(d[p + 24:p + 8 + min(length, s - 8) - 16], np.uint8).astype(float) - 128
    if len(x) < 2:
        continue
    m = int(len(x) * 44100 / rate)
    y = np.interp(np.arange(m) * rate / 44100, np.arange(len(x)), x) * 200
    with wave.open(os.path.join(out, nm[2:].lower() + ".wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
        w.writeframes(np.repeat(y[:, None], 2, 1).astype("<i2").tobytes())
    count += 1
mine = glob.glob(os.path.join(ours, "*.wav"))
for f in mine:
    shutil.copy(f, out)
print(count, "Freedoom sounds,", len(mine), "of them replaced or added by ours")
