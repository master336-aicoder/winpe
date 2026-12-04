# -*- coding: utf-8 -*-
"""把 scripts 下的 UTF-8 源文件转成 payload 里的 GBK + CRLF 文件。"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = [
    ("selftest_src.cmd", os.path.join("payload", "NexPE", "selftest.cmd")),
    ("loaddrv_src.cmd", os.path.join("payload", "NexPE", "loaddrv.cmd")),
    ("rescan_src.vbs", os.path.join("payload", "NexPE", "rescan.vbs")),
    ("wallpaper_src.cmd", os.path.join("payload", "NexPE", "wallpaper.cmd")),
    ("scan_src.cmd", os.path.join("payload", "NexPE", "scan.cmd")),
]

for src_rel, dst_rel in PAIRS:
    src = os.path.join(ROOT, "scripts", src_rel)
    dst = os.path.join(ROOT, dst_rel)
    if not os.path.isfile(src):
        print("跳过（不存在）: %s" % src_rel)
        continue
    s = io.open(src, encoding="utf-8").read().replace("\r\n", "\n").replace("\n", "\r\n")
    io.open(dst, "w", encoding="gbk", newline="").write(s)
    print("[ok] %s -> %s (%d 字节)" % (src_rel, dst_rel, len(s)))