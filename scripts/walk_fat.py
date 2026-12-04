# -*- coding: utf-8 -*-
"""递归列出 FAT12 软盘镜像内的文件含 EFI 子目录，并输出 BOOTX64.EFI 大小/哈希。"""
import hashlib
import struct
import sys

path = sys.argv[1]

with open(path, "rb") as f:
    img = f.read()

bps = struct.unpack("<H", img[11:13])[0]
spc = img[13]
reserved = struct.unpack("<H", img[14:16])[0]
nfats = img[16]
root_entries = struct.unpack("<H", img[17:19])[0]
fat_size = struct.unpack("<H", img[22:24])[0]

fat_off = reserved * bps
root_off = (reserved + nfats * fat_size) * bps
data_off = root_off + root_entries * 32


def fat_next(clus):
    off = fat_off + clus * 3 // 2
    v = struct.unpack("<H", img[off:off + 2])[0]
    return (v >> 4) if clus & 1 else (v & 0x0FFF)


def read_chain(clus):
    out = b""
    guard = 0
    while 2 <= clus < 0xFF8 and guard < 10000:
        start = data_off + (clus - 2) * spc * bps
        out += img[start:start + spc * bps]
        clus = fat_next(clus)
        guard += 1
    return out


def walk(entries_bytes, prefix):
    for i in range(0, len(entries_bytes), 32):
        e = entries_bytes[i:i + 32]
        if len(e) < 32 or e[0] == 0:
            break
        if e[0] == 0xE5 or e[11] == 0x0F:
            continue
        if e[0:1] in (b".", b"\x00"):
            continue
        raw = e[0:11]
        if raw.startswith(b".") or raw.startswith(b".."):
            continue
        name = e[0:8].decode("ascii", "replace").rstrip()
        ext = e[8:11].decode("ascii", "replace").rstrip()
        full = prefix + (name + ("." + ext if ext else ""))
        clus = struct.unpack("<H", e[26:28])[0]
        size = struct.unpack("<I", e[28:32])[0]
        if e[11] & 0x10:
            sub = read_chain(clus)
            walk(sub, full + "/")
        else:
            data = read_chain(clus)[:size]
            h = hashlib.sha256(data).hexdigest()[:16]
            print("  %-28s size=%-8d sha256=%s" % (full, size, h))


walk(img[root_off:root_off + root_entries * 32], "/")
