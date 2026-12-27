#!/usr/bin/env python3
"""Put the hoop and its break-off support in one STL, turned 45 degrees flat on the bed, so its 250 mm fit a 235 mm bed diagonally.
Licence: CC BY-NC 4.0.
usage: turn_hoop.py <in.stl> [<more.stl> ...] <out.stl>      (binary STLs that share one place, as partchain.sh and terrarium_stand_fc.py write them)"""
import math, struct, sys
if len(sys.argv) < 3: sys.exit(__doc__)
k = math.sqrt(0.5); tris = bytearray(); lo, hi = [1e9] * 3, [-1e9] * 3
for name in sys.argv[1:-1]:
    d = open(name, "rb").read(); n = struct.unpack_from("<I", d, 80)[0] if len(d) >= 84 else 0
    if not n or len(d) != 84 + 50 * n: sys.exit(f"{name}: not a binary STL")
    out = bytearray(d[84:])
    for i in range(n):
        f = list(struct.unpack_from("<12f", out, 50 * i))
        for j in range(0, 12, 3):
            f[j], f[j + 1] = k * (f[j] - f[j + 1]), k * (f[j] + f[j + 1])
            if j: lo = [min(a, b) for a, b in zip(lo, f[j:j + 3])]; hi = [max(a, b) for a, b in zip(hi, f[j:j + 3])]
        struct.pack_into("<12f", out, 50 * i, *f)
    tris += out
open(sys.argv[-1], "wb").write(b"terrarium stand hoop, turned 45 degrees".ljust(80) + struct.pack("<I", len(tris) // 50) + tris)
size = [b - a for a, b in zip(lo, hi)]; print("turned hoop: %.1f x %.1f x %.1f mm" % tuple(size))
if max(size[:2]) > 225: sys.exit("too big for a 235 mm bed with 5 mm to spare")
