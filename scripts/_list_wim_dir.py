# -*- coding: utf-8 -*-
"""列出 WIM 内指定前缀的路径（UTF-8 输出到文件，避免控制台编码问题）。"""
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIMLIB = os.path.join(ROOT, "tools", "wimlib", "wimlib-imagex.exe")
WIM = sys.argv[1]
NEEDLE = sys.argv[2] if len(sys.argv) > 2 else "Desktop"
OUT = os.path.join(os.environ.get("TEMP", ROOT), "wimdir_filtered.txt")

p = subprocess.Popen([WIMLIB, "dir", WIM, "1"], stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT)
raw = p.stdout.read().decode("utf-8", "replace")
p.wait()

hits = [l.strip() for l in raw.splitlines() if NEEDLE.lower() in l.lower()]
io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(hits) + "\n")
print("hits=%d -> %s" % (len(hits), OUT))