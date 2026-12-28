#!/usr/bin/env python3
"""Turn the hoop's STL 45 degrees flat on the bed, so its 250 mm fit a 235 mm bed diagonally. Licence: CC BY-NC 4.0.
usage: turn_hoop.py <in.stl> <out.stl>      (binary STL, as partchain.sh writes it)"""
import math, struct, sys
d = open(sys.argv[1], "rb").read(); n = struct.unpack_from("<I", d, 80)[0]
if len(d) != 84 + 50 * n: sys.exit("not a binary STL")
k = math.sqrt(0.5); out = bytearray(d); lo, hi = [1e9] * 3, [-1e9] * 3
for i in range(n):
    f = list(struct.unpack_from("<12f", d, 84 + 50 * i))
    for j in range(0, 12, 3):
        f[j], f[j + 1] = k * (f[j] - f[j + 1]), k * (f[j] + f[j + 1])
        if j: lo = [min(a, b) for a, b in zip(lo, f[j:j + 3])]; hi = [max(a, b) for a, b in zip(hi, f[j:j + 3])]
    struct.pack_into("<12f", out, 84 + 50 * i, *f)
open(sys.argv[2], "wb").write(out)
size = [b - a for a, b in zip(lo, hi)]; print("turned hoop: %.1f x %.1f x %.1f mm" % tuple(size))
if max(size[:2]) > 225: sys.exit("too big for a 235 mm bed with 5 mm to spare")
