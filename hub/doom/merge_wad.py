#!/usr/bin/env python3
"""Puts barn.wad (our pictures) into Freedoom's file.   python3 merge_wad.py freedoom1.wad barn.wad out.wad"""
import struct
import sys


def read(path):
    d = open(path, "rb").read()
    n, o = struct.unpack("<ii", d[4:12])
    out = []
    for i in range(n):
        p, s, nm = struct.unpack("<ii8s", d[o + i * 16:o + i * 16 + 16])
        out.append([nm.split(b"\0")[0].decode(), d[p:p + s]])
    return out


base, barn = read(sys.argv[1]), read(sys.argv[2])
kinds = barn.pop()[1].decode()
new = {k: {} for k in "SPFG"}
for k, (nm, d) in zip(kinds, barn):
    new[k][nm] = d
walls = {nm: i for i, nm in enumerate(new["G"].pop("BARNTEX").decode().split("\n"))}
at = {nm: i for i, (nm, _) in enumerate(base)}

pn = base[at["PNAMES"]][1]
count = struct.unpack("<i", pn[:4])[0]
base[at["PNAMES"]][1] = struct.pack("<i", count + len(walls)) + pn[4:4 + count * 8] + b"".join(nm.encode().ljust(8, b"\0") for nm in new["P"])
tl = base[at["TEXTURE1"]][1]
n = struct.unpack("<i", tl[:4])[0]
heads, body = [], b""
for off in struct.unpack(f"<{n}i", tl[4:4 + 4 * n]):
    k = struct.unpack("<h", tl[off + 20:off + 22])[0]
    t = tl[off:off + 22 + 10 * k]
    nm = t[:8].split(b"\0")[0].decode().upper()
    if nm in walls:                                    # one picture covers the whole wall
        t = t[:20] + struct.pack("<hhhhhh", 1, 0, 0, count + walls[nm], 1, 0)
    heads.append(4 + 4 * n + len(body))
    body += t
base[at["TEXTURE1"]][1] = struct.pack(f"<{n + 1}i", n, *heads) + body

out, zone = [], ""
for nm, d in base:
    if nm.endswith("_START") and nm[0] in "SFP":
        zone = nm[0]
    elif nm.endswith("_END") and nm[0] in "SFP":
        if nm == "P_END":
            out += list(new["P"].items())
        zone = ""
    elif zone in ("S", "F") and nm in new[zone]:
        d = new[zone][nm]
    elif not zone and nm in new["G"]:
        d = new["G"][nm]
    out.append((nm, d))
body, table = bytearray(), b""
for nm, d in out:
    table += struct.pack("<ii8s", 12 + len(body), len(d), nm.encode())
    body += d
open(sys.argv[3], "wb").write(struct.pack("<4sii", b"IWAD", len(out), 12 + len(body)) + bytes(body) + table)
