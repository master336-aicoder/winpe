# -*- coding: utf-8 -*-
"""列出 FAT12/FAT16 软盘镜像内的文件（8.3 目录项），用于核对 efisys 内容。"""
import struct
import sys

path = sys.argv[1]

with open(path, "rb") as f:
    img = f.read()

bytes_per_sec = struct.unpack("<H", img[11:13])[0]
sec_per_clus = img[13]
reserved = struct.unpack("<H", img[14:16])[0]
num_fats = img[16]
root_entries = struct.unpack("<H", img[17:19])[0]
total_sec = struct.unpack("<H", img[19:21])[0] or struct.unpack("<I", img[32:36])[0]
fat_size = struct.unpack("<H", img[22:24])[0]

root_start = (reserved + num_fats * fat_size) * bytes_per_sec
data_start = root_start + root_entries * 32

print("%s: bps=%d spc=%d reserved=%d fats=%d root_entries=%d total_sec=%d fat_size=%d"
      % (path, bytes_per_sec, sec_per_clus, reserved, num_fats, root_entries, total_sec, fat_size))

for i in range(root_entries):
    e = img[root_start + i * 32: root_start + (i + 1) * 32]
    if len(e) < 32 or e[0] == 0:
        break
    if e[0] == 0xE5:
        continue
    attr = e[11]
    if attr == 0x0F:
        continue
    name = e[0:8].decode("ascii", "replace").rstrip()
    ext = e[8:11].decode("ascii", "replace").rstrip()
    size = struct.unpack("<I", e[28:32])[0]
    clus = struct.unpack("<H", e[26:28])[0]
    kind = "DIR" if attr & 0x10 else "FILE"
    print("  %-8s %-3s %-4s size=%-8d cluster=%d" % (name, ext, kind, size, clus))
