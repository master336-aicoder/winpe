# -*- coding: utf-8 -*-
"""列出 ISO9660 目录中的指定文件，确认引导链文件是否存在。"""
import struct
import sys

ISO = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\dist\NexPE_M0_slim.iso"

WANT = ("BOOTMGR", "BCD", "BOOT.SDI", "BOOT.WIM", "BOOTFIX.BIN",
        "ETFSBOOT.COM", "EFISYS.BIN", "BOOTX64.EFI")


def read_sec(f, lba, size=2048):
    f.seek(lba * size)
    return f.read(size)


def parse_dir(f, lba, size):
    data = b""
    off = 0
    while off < size:
        sec = read_sec(f, lba + off // 2048)
        data += sec
        off += 2048
    data = data[:size]
    entries = []
    i = 0
    while i < len(data):
        ln = data[i]
        if ln == 0:
            i = (i // 2048 + 1) * 2048
            continue
        rec = data[i:i + ln]
        if len(rec) < 33:
            break
        ext_lba = struct.unpack("<I", rec[2:6])[0]
        data_len = struct.unpack("<I", rec[10:14])[0]
        flags = rec[25]
        name_len = rec[32]
        raw = rec[33:33 + name_len]
        try:
            name = raw.decode("ascii", "replace")
        except Exception:
            name = ""
        entries.append((name, ext_lba, data_len, flags))
        i += ln
    return entries


def main():
    f = open(ISO, "rb")
    pvd = None
    for i in range(16, 40):
        s = read_sec(f, i)
        if s[1:6] == b"CD001" and s[0] == 1:
            pvd = s
            break
    if pvd is None:
        print("未找到 PVD")
        return 1

    root = pvd[156:190]
    root_lba = struct.unpack("<I", root[2:6])[0]
    root_len = struct.unpack("<I", root[10:14])[0]
    print("根目录 LBA=%d 长度=%d" % (root_lba, root_len))

    top = parse_dir(f, root_lba, root_len)
    print("\n== 根目录条目 ==")
    for name, lba, ln, flags in top:
        if name in (".", ".."):
            continue
        kind = "DIR " if flags & 2 else "FILE"
        print("  %s %-20s LBA=%-7d %d" % (kind, name, lba, ln))

    targets = {"BOOT", "SOURCES", "EFI"}
    for name, lba, ln, flags in top:
        base = name.split(";")[0]
        if base in targets and flags & 2:
            print("\n== %s 目录 ==" % base)
            for n2, l2, len2, f2 in parse_dir(f, lba, ln):
                if n2 in (".", ".."):
                    continue
                kind = "DIR " if f2 & 2 else "FILE"
                mark = ""
                b2 = n2.split(";")[0]
                if b2 in WANT:
                    mark = "  <== 关注"
                print("  %s %-20s LBA=%-7d %d%s" % (kind, n2, l2, len2, mark))
    f.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())