# -*- coding: utf-8 -*-
"""在宿主机上干跑 menu.cmd 的扫描与两级菜单渲染（不执行工具）。

- 把盘符循环指到 payload/NexPE_ext/Tools
- 把 NEXPE_HOME 指到临时目录（索引文件要可写）
- 用 stdin 依次喂菜单选择：3 -> 进分类, 0 -> 返回, Q -> 退出
"""
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MENU = os.path.join(ROOT, "payload", "NexPE", "menu.cmd")
TESTDIR = os.path.join(ROOT, "payload", "NexPE_ext", "Tools")
HOME = os.path.join(os.environ["TEMP"], "nexpe_dry")
TMP = os.path.join(os.environ["TEMP"], "nexpe_menu_test.cmd")

os.makedirs(HOME, exist_ok=True)

with io.open(MENU, encoding="gbk") as f:
    src = f.read()

old = """for %%D in (X C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
    if exist "%%D:\\%TOOLS_DIR_NAME%\\" (
        for /d %%T in ("%%D:\\%TOOLS_DIR_NAME%\\*") do ("""
new = """for %%D in (X) do (
    if exist "%TESTTOOLS%\\" (
        for /d %%T in ("%TESTTOOLS%\\*") do ("""
if old not in src:
    print("未找到扫描段，menu.cmd 结构已变")
    sys.exit(1)
src = src.replace(old, new)
src = src.replace('mode con cols=100 lines=34 >nul 2>nul', '')
src = src.replace('set "TOOLS_DIR_NAME=NexPE\\Tools"',
                  'set "TOOLS_DIR_NAME=NexPE\\Tools"\nset "TESTTOOLS=%s"' % TESTDIR)
src = src.replace('set "NEXPE_HOME=X:\\NexPE"', 'set "NEXPE_HOME=%s"' % HOME)

# 静态模式：不依赖 stdin，把两个 set /p 换成固定值，选分类 3 后返回即退出
if "--static" in sys.argv:
    src = src.replace('set /p "SEL=  请输入分类编号后回车："', 'set "SEL=3"')
    src = src.replace('set /p "SEL=  请输入工具编号后回车："', 'set "SEL=0"')
    src = src.replace('if "%SEL%"=="0" goto menu', 'if "%SEL%"=="0" goto quit')

with io.open(TMP, "w", encoding="gbk", newline="") as f:
    f.write(src.replace("\n", "\r\n"))

seq = "3,0,Q"
if "--static" in sys.argv:
    stdin = b""
else:
    stdin = ("\r\n".join(seq.split(",")) + "\r\n").encode("gbk")

print("干跑:", TMP)
r = subprocess.run(["cmd.exe", "/c", TMP], input=stdin, capture_output=True, timeout=90)
print(r.stdout.decode("gbk", "replace"))
print("exit=%d" % r.returncode)
print("索引文件:")
print(io.open(os.path.join(HOME, ".index"), encoding="gbk", errors="replace").read())