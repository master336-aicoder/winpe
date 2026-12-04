# -*- coding: utf-8 -*-
"""第三轮瘦身：删除 WinSxS 中与 System32 重复的组件副本（保留 .sys）。

输入：build/winsxs_candidates.txt（上一轮统计结果）
输出：build/Kernel.slim6.wim
"""
import io
import os
import shutil
import stat
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIMLIB = os.path.join(ROOT, "tools", "wimlib", "wimlib-imagex.exe")
SRC = os.path.join(ROOT, "build", "Kernel.slim5.wim")
WORK = os.path.join(ROOT, "build", "slim6.work.wim")
DST = os.path.join(ROOT, "build", "Kernel.slim6.wim")
CAND = os.path.join(ROOT, "build", "winsxs_candidates.txt")
CMDF = os.path.join(ROOT, "build", "slim6_del.txt")

KEEP_EXT = {".sys", ".efi"}

paths = []
for line in io.open(CAND, encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("candidates="):
        continue
    p = line.split("MB", 1)[-1].strip()
    if not p.startswith("\\Windows\\WinSxS\\"):
        continue
    ext = os.path.splitext(p.lower())[1]
    if not ext or ext in KEEP_EXT:
        continue
    paths.append(p)

print("[info] 待删除 %d 个 WinSxS 副本（已排除 .sys/.efi）" % len(paths))
io.open(CMDF, "w", encoding="utf-8", newline="\n").write(
    "\n".join('delete "%s"' % p for p in paths) + "\n")

if os.path.exists(WORK):
    os.chmod(WORK, stat.S_IWRITE)
    os.remove(WORK)
shutil.copy2(SRC, WORK)
os.chmod(WORK, stat.S_IWRITE)

fin = open(CMDF, "rb")
p = subprocess.Popen([WIMLIB, "update", WORK, "1"], stdin=fin,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
out = p.stdout.read().decode("utf-8", "replace")
p.wait()
fin.close()
if p.returncode != 0:
    print(out[-3000:])
    raise SystemExit("[FAIL] update 失败 code %d" % p.returncode)
print("[ok] 删除完成，输出 %d 行" % len(out.splitlines()))

if os.path.exists(DST):
    os.chmod(DST, stat.S_IWRITE)
    os.remove(DST)
p = subprocess.Popen([WIMLIB, "export", WORK, "1", DST, "--compress=LZX", "--boot", "--check"],
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
out = p.stdout.read().decode("utf-8", "replace")
p.wait()
if p.returncode != 0:
    print(out[-3000:])
    raise SystemExit("[FAIL] export 失败")

print("[ok] Kernel.slim6.wim %.2f MB（slim5 %.2f MB，省 %.2f MB）"
      % (os.path.getsize(DST) / 1048576.0, os.path.getsize(SRC) / 1048576.0,
         (os.path.getsize(SRC) - os.path.getsize(DST)) / 1048576.0))