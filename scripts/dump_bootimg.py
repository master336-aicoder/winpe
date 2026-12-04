# -*- coding: utf-8 -*-
"""从 ISO 指定 LBA 处取出引导镜像，算 sha256，并与给定文件比对。"""
import hashlib
import sys

ISO = sys.argv[1]
LBA = int(sys.argv[2])
SIZE = int(sys.argv[3])

with open(ISO, "rb") as f:
    f.seek(LBA * 2048)
    data = f.read(SIZE)

print("取出 %d 字节, sha256=%s" % (len(data), hashlib.sha256(data).hexdigest()))
print("首 16 字节:", data[:16].hex())
print("是否以 FAT 引导扇区开始 (0xEB/0xE9):", data[0] in (0xEB, 0xE9))
for p in sys.argv[4:]:
    with open(p, "rb") as g:
        ref = g.read()
    print("%-60s sha256=%s  %s" % (p, hashlib.sha256(ref).hexdigest(),
                                   "一致" if ref == data else "不一致"))
