import os
import shutil
import subprocess
import sys

BASE = os.path.join(os.environ["TEMP"], "nextest1")
SRC = r"D:\cework\winpe\winpe\payload\NexPE\scan.cmd"


def build_tree():
    if os.path.isdir(BASE):
        shutil.rmtree(BASE)
    t = os.path.join(BASE, "NexPE", "Tools")
    # 分类1：两个工具，一个带 tool.ini，一个免配置（取第一个 exe）
    d1 = os.path.join(t, "01-测试分类")
    a = os.path.join(d1, "工具甲")
    os.makedirs(a)
    with open(os.path.join(a, "tool.ini"), "w", encoding="gbk") as f:
        f.write("[Tool]\nName=工具甲\nType=exe\nExec=Jia.exe\nArgs=/x 1\nDesc=测试\n")
    b = os.path.join(d1, "工具乙")
    os.makedirs(b)
    open(os.path.join(b, "Yi.exe"), "wb").write(b"MZ")
    # 分类2：分类目录本身就是工具（含 tool.ini）
    c = os.path.join(t, "02-单文件工具")
    os.makedirs(c)
    with open(os.path.join(c, "tool.ini"), "w", encoding="gbk") as f:
        f.write("[Tool]\nName=单文件\nType=cmd\nExec=run.bat\nArgs=\n")
    # 分类3：内置工具，应被跳过
    os.makedirs(os.path.join(t, "00-内置工具", "X"))


def patch_script():
    with open(SRC, "rb") as f:
        s = f.read().decode("gbk")
    s = s.replace("X:\\NexPE\\Tools", os.path.join(BASE, "NexPE", "Tools"))
    s = s.replace("X:\\NexPE", os.path.join(BASE, "NexPE"))
    s = s.replace("X:\\Users\\Default\\Desktop", os.path.join(BASE, "Desktop1"))
    s = s.replace("X:\\Windows\\System32\\config\\systemprofile\\Desktop",
                  os.path.join(BASE, "Desktop2"))
    s = s.replace("X:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs",
                  os.path.join(BASE, "PF"))
    s = s.replace('for %%D in (X C D E F G H I J K L M N O P Q R S T U V W Y Z) do (',
                  'for %%D in (Q) do (')
    tp = os.path.join(BASE, "NexPE", "Tools")
    s = s.replace('if exist "%%D:\\NexPE\\Tools\\" (', 'if exist "' + tp + '" (')
    s = s.replace('for /d %%C in ("%%D:\\NexPE\\Tools\\*") do (',
                  'for /d %%C in ("' + tp + '\\*") do (')
    out = os.path.join(BASE, "scan_test.cmd")
    with open(out, "wb") as f:
        f.write(s.replace("\r\n", "\n").replace("\n", "\r\n").encode("gbk"))
    return out


def run(path):
    p = subprocess.run(["cmd", "/c", path], capture_output=True)
    print("rc =", p.returncode)
    print("OUT:", p.stdout.decode("gbk", "replace"))
    print("ERR:", p.stderr.decode("gbk", "replace"))
    log = os.path.join(BASE, "NexPE", "scan.log")
    if os.path.isfile(log):
        print(open(log, "rb").read().decode("gbk", "replace"))
    for root in ("Desktop1", "Desktop2", "PF"):
        base = os.path.join(BASE, root)
        print("==", root)
        for dirpath, dirnames, filenames in os.walk(base):
            rel = os.path.relpath(dirpath, base)
            print("  ", rel, "|", dirnames, "|", filenames)


build_tree()
script = patch_script()
run(script)
