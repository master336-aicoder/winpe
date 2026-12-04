# -*- coding: utf-8 -*-
"""列出 ISO9660 目录树（递归），用于确认 -u1 桥接是否写入真实目录。"""
import struct
import sys

ISO = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\dist\NexPE_M0_slim.iso"

with open(ISO, "rb") as f:
    pvd = None
    for i in range(16, 32):
        f.seek(i * 2048)
        sec = f.read(2048)
        if sec[1:6] == b"CD001" and sec[0] == 1:
            pvd = sec
            break
    if pvd is None:
        print("无 PVD（纯 UDF 镜像）")
        sys.exit(0)

    root = pvd[156:156 + 34]
    root_lba = struct.unpack("<I", root[2:6])[0]
    root_len = struct.unpack("<I", root[10:14])[0]


def walk(f, lba, length, prefix, depth=0):
    if depth > 4:
        return
    data = b""
    secs = (length + 2047) // 2048
    for i in range(secs):
        f.seek((lba + i) * 2048)
        data += f.read(2048)
    pos = 0
    while pos < len(data):
        ln = data[pos]
        if ln == 0:
            pos = (pos // 2048 + 1) * 2048
            if pos >= len(data):
                break
            continue
        rec = data[pos:pos + ln]
        ext = struct.unpack("<I", rec[2:6])[0]
        size = struct.unpack("<I", rec[10:14])[0]
        flags = rec[25]
        nlen = rec[32]
        name = rec[33:33 + nlen]
        if name in (b"\x00", b"\x01"):
            pos += ln
            continue
        nm = name.decode("ascii", "replace").split(";")[0]
        isdir = bool(flags & 0x02)
        print("  " * depth + ("[D] " if isdir else "    ") + nm + ("" if isdir else "  %d" % size))
        if isdir:
            walk(f, ext, size, prefix + nm + "/", depth + 1)
        pos += ln


with open(ISO, "rb") as f:
    walk(f, root_lba, root_len, "/")
