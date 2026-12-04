import hashlib
import os
import sys

ROOTS = [
    r"D:\cework\winpe\winpe\payload\NexPE_ext",
    r"D:\cework\winpe\winpe\payload\NexPE",
]
MIN = 200 * 1024
agg = {}
for root in ROOTS:
    for dp, dn, fn in os.walk(root):
        for name in fn:
            p = os.path.join(dp, name)
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            if size < MIN:
                continue
            h = hashlib.sha1()
            with open(p, "rb") as f:
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    h.update(b)
            agg.setdefault((h.hexdigest(), size), []).append(p)

total = 0
for (digest, size), paths in sorted(agg.items(), key=lambda kv: -kv[0][1]):
    if len(paths) < 2:
        continue
    keep = size * (len(paths) - 1)
    total += keep
    print("%8.2f MB x%d  -> save %.2f MB" % (size / 1048576.0, len(paths), keep / 1048576.0))
    for p in paths:
        print("     ", p)
print("---- 可省合计: %.2f MB" % (total / 1048576.0))
