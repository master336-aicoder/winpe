# -*- coding: utf-8 -*-
"""在宿主机干跑 selftest.cmd：把盘符循环指到 payload 下的工具/驱动目录。"""
import io
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "payload", "NexPE", "selftest.cmd")
TESTTOOLS = os.path.join(ROOT, "payload", "NexPE_ext", "Tools")
TESTDRV = os.path.join(ROOT, "payload", "NexPE", "Drivers")
TMP = os.path.join(os.environ["TEMP"], "selftest_run.cmd")
LOG = os.path.join(os.environ["TEMP"], "selftest_test.log")

s = io.open(SRC, encoding="gbk").read()
s = s.replace('for %%D in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (',
              'for %%D in (X) do (')
s = s.replace('if exist "%%D:\\NexPE\\Tools\\" (', 'if exist "%TESTTOOLS%\\" (')
s = s.replace('call :scan "%%D:\\NexPE\\Tools"', 'call :scan "%TESTTOOLS%"')
s = s.replace('if exist "%%D:\\NexPE\\Drivers\\" (', 'if exist "%TESTDRV%\\" (')
s = s.replace('dir /s /b "%%D:\\NexPE\\Drivers\\*.inf" 2^>nul',
              'dir /s /b "%TESTDRV%\\*.inf" 2^>nul')
s = s.replace('set "LOG=X:\\NexPE\\selftest.log"', 'set "LOG=%s"' % LOG)
s = s.replace('if not exist "X:\\NexPE\\" set "LOG=%TEMP%\\selftest.log"',
              'set "TESTTOOLS=%s"\r\nset "TESTDRV=%s"' % (TESTTOOLS, TESTDRV))
s = s.replace('pause >nul', 'rem skip pause')
io.open(TMP, "w", encoding="gbk", newline="").write(s.replace("\n", "\r\n"))

r = subprocess.run(["cmd.exe", "/c", TMP], capture_output=True, timeout=180)
print(r.stdout.decode("gbk", "replace"))
print("exit=%d" % r.returncode)