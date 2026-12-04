# -*- coding: utf-8 -*-
"""给 payload/NexPE/start.cmd 插入驱动自动加载步骤（幂等，GBK 落盘）。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "payload", "NexPE", "start.cmd")

s = io.open(P, encoding="gbk").read()
MARK = "loaddrv.cmd"
if MARK in s:
    print("[skip] 已包含驱动加载步骤")
    raise SystemExit(0)

old = 'call "%NEXPE_HOME%\\menu.cmd"'
new = ('rem 加载内置/外置驱动（网卡、存储控制器、USB、蓝牙）\n'
       'if exist "%NEXPE_HOME%\\loaddrv.cmd" call "%NEXPE_HOME%\\loaddrv.cmd" /quiet\n'
       '\n'
       'call "%NEXPE_HOME%\\menu.cmd"')

if old not in s:
    raise SystemExit("[FAIL] 未找到 menu.cmd 调用点")

s = s.replace(old, new)
s = s.replace("\r\n", "\n").replace("\n", "\r\n")
io.open(P, "w", encoding="gbk", newline="").write(s)
print("[ok] start.cmd 已插入驱动加载，长度 %d" % len(s))