# -*- coding: utf-8 -*-
"""对比 ISO 的 UDF 结构：VRS(16..32) 中的 BEA01/NSR0x/TEA01，以及 AVDP/LVID。"""
import sys

for path in sys.argv[1:]:
    print("=" * 20, path)
    with open(path, "rb") as f:
        for sec in range(16, 40):
            f.seek(sec * 2048)
            b = f.read(2048)
            tag = b[1:6]
            if tag in (b"BEA01", b"NSR02", b"NSR03", b"TEA01"):
                print("  sector %d: %s  udf_rev=%d.%02d" % (sec, tag.decode(), b[7], b[8]))
        for sec in (256,):
            f.seek(sec * 2048)
            b = f.read(2048)
            print("  sector %d 首 16 字节: %s" % (sec, b[:16].hex()))
        # 找 LVID (tag 0x0006) 与 AVDP (0x0002)
        size = f.seek(0, 2)
        print("  文件大小: %d 字节 = %.2f MB" % (size, size / 1048576.0))
        for sec in [size // 2048 - 1, size // 2048 - 257]:
            if sec < 0:
                continue
            f.seek(sec * 2048)
            b = f.read(16)
            print("  末尾 sector %d tag=%02X id=%s" % (sec, b[0], b[1:6]))