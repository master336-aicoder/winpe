# -*- coding: utf-8 -*-
"""逐字节打印 El Torito 引导目录（32 字节一组），用于精确核对 UEFI 条目。"""
import struct
import sys

ISO = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\dist\NexPE_M0_slim.iso"

with open(ISO, "rb") as f:
    br = None
    for i in range(16, 32):
        f.seek(i * 2048)
        sec = f.read(2048)
        if sec[0:1] == b"\x00" and sec[1:6] == b"CD001" and sec[6:7] == b"\x01":
            br = sec
            break
    cat_lba = struct.unpack("<I", br[0x47:0x4B])[0]
    print("catalog LBA = %d" % cat_lba)
    f.seek(cat_lba * 2048)
    cat = f.read(2048)

for n in range(0, 8):
    e = cat[n * 32:(n + 1) * 32]
    if not e or e[0] == 0:
        print("entry[%d] = 结束" % n)
        break
    print("entry[%d] ind=0x%02X plat=0x%02X n=%d  hex=%s"
          % (n, e[0], e[1], e[2], e[:20].hex(" ")))
    if e[0] in (0x88, 0x91):
        if e[0] == 0x91:
            lba = struct.unpack("<I", e[4:8])[0]
            nsec = struct.unpack("<I", e[8:12])[0]
        else:
            nsec = struct.unpack("<H", e[6:8])[0]
            lba = struct.unpack("<I", e[8:12])[0]
        print("        -> LBA=%d 扇区=%d (%d KB)" % (lba, nsec, nsec * 512 // 1024))
