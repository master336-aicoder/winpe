# -*- coding: utf-8 -*-
"""解析 wimlib dir --detailed 输出，列出最大的文件与目录占用（输出纯 ASCII + UTF-8 文件）。"""
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIMLIB = os.path.join(ROOT, "tools", "wimlib", "wimlib-imagex.exe")
WIM = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "Kernel.slim4.wim")
DUMP = os.path.join(os.environ.get("TEMP", ROOT), "wimdir.txt")
REPORT = os.path.join(ROOT, "build", "wim_size_report.txt")

with io.open(DUMP, "wb") as f:
    p = subprocess.Popen([WIMLIB, "dir", WIM, "1", "--detailed"], stdout=f,
                         stderr=subprocess.STDOUT)
    p.wait()

raw = io.open(DUMP, "rb").read().decode("utf-8", "replace")

files = []
cur = None
for line in raw.splitlines():
    s = line.strip()
    if s.startswith("Full Path"):
        cur = s.split("=", 1)[1].strip().strip('"')
    elif s.startswith("Uncompressed size") and cur is not None:
        try:
            n = int(s.split("=", 1)[1].strip().split()[0])
        except ValueError:
            cur = None
            continue
        files.append((n, cur))
        cur = None

files.sort(key=lambda x: -x[0])
total = sum(n for n, _ in files)

lines = []
lines.append("files=%d total=%.1f MB" % (len(files), total / 1048576.0))
lines.append("")
lines.append("== top 40 files ==")
for n, path in files[:40]:
    lines.append("%9.2f MB  %s" % (n / 1048576.0, path))

agg = {}
for n, path in files:
    parts = path.strip("\\").split("\\")
    key = parts[0] if len(parts) > 1 else "(root)"
    low = key.lower()
    if low in ("windows", "program files", "program files (x86)") and len(parts) > 2:
        key = parts[0] + "\\" + parts[1]
    agg[key] = agg.get(key, 0) + n
lines.append("")
lines.append("== top 25 dirs ==")
for k, v in sorted(agg.items(), key=lambda x: -x[1])[:25]:
    lines.append("%9.2f MB  %s" % (v / 1048576.0, k))

io.open(REPORT, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("report: %s (%d chars)" % (REPORT, len(raw)))
print(lines[0])
