# -*- coding: utf-8 -*-
"""统计 WinSxS 中与 System32/System32\\drivers 同名同大小的重复文件（候选删除）。

只统计不删除；结果写入 build/winsxs_candidates.txt 与 build/slim6_del.txt
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.path.join(os.environ.get("TEMP", ROOT), "wimdir.txt")
CAND = os.path.join(ROOT, "build", "winsxs_candidates.txt")
CMDF = os.path.join(ROOT, "build", "slim6_del.txt")

# 不能删：引导/内核/驱动核心，即使 System32 有同名也不动
BLOCK_NAMES = {
    "ntoskrnl.exe", "ntkrnlmp.exe", "win32k.sys", "win32kfull.sys", "win32kbase.sys",
    "hal.dll", "ci.dll", "clfs.sys", "kd.dll", "kdcom.dll", "bootvid.dll",
    "pshed.dll", "wdfldr.sys", "wdf01000.sys", "wdfknl.sys",
    "bootmgr", "bootmgr.efi", "winload.exe", "winload.efi", "winresume.exe",
}
BLOCK_EXT = {".efi"}

files = []
cur = None
for raw in io.open(DUMP, "rb"):
    s = raw.decode("utf-8", "replace").strip()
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

sys32 = {}
for n, path in files:
    low = path.lower()
    if low.startswith("\\windows\\system32\\") and "\\winsxs\\" not in low:
        base = low.rsplit("\\", 1)[-1]
        sys32.setdefault(base, set()).add(n)

cands = []
for n, path in files:
    low = path.lower()
    if not low.startswith("\\windows\\winsxs\\"):
        continue
    base = low.rsplit("\\", 1)[-1]
    ext = os.path.splitext(base)[1]
    if base in BLOCK_NAMES or ext in BLOCK_EXT:
        continue
    sizes = sys32.get(base)
    if sizes and n in sizes:
        cands.append((n, path))

cands.sort(key=lambda x: -x[0])
total = sum(n for n, _ in cands)
lines = ["candidates=%d total=%.1f MB" % (len(cands), total / 1048576.0), ""]
lines += ["%9.2f MB  %s" % (n / 1048576.0, p) for n, p in cands]
io.open(CAND, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
io.open(CMDF, "w", encoding="utf-8", newline="\n").write(
    "\n".join('delete "%s"' % p for _, p in cands) + "\n")

print("candidates=%d total=%.1f MB" % (len(cands), total / 1048576.0))
print("list: %s" % CAND)