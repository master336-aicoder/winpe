# -*- coding: utf-8 -*-
"""NexPE 第二轮内核瘦身：删除明确冗余项，重新压缩为 Kernel.slim5.wim。

删除原则：只删「另一处必有原件」或「PE 用不到」的东西，
不碰 System32 主体、不碰驱动加载链、不碰 WinXShell 依赖。
"""
import io
import os
import shutil
import stat
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIMLIB = os.path.join(ROOT, "tools", "wimlib", "wimlib-imagex.exe")
SRC = os.path.join(ROOT, "build", "Kernel.slim4.wim")
WORK = os.path.join(ROOT, "build", "slim5.work.wim")
DST = os.path.join(ROOT, "build", "Kernel.slim5.wim")

DEL = [
    # PE 不做组件维护，COMPONENTS 组件库无用
    r"\Windows\System32\config\COMPONENTS",
    # WMI 仓库缓存：启动 WinMgmt 时会自动重建
    r"\Windows\System32\wbem\Repository\OBJECTS.DATA",
    r"\Windows\Globalization\ICU\icudtl.dat",
    r"\Windows\WinSxS\amd64_microsoft-windows-f..type-microsoftyahei_31bf3856ad364e35_10.0.26100.2454_none_d699c9a8e01bea9a\msyh.ttc",
    r"\Windows\WinSxS\amd64_microsoft-windows-font-truetype-simsun_31bf3856ad364e35_10.0.26100.2454_none_96cfa6831fb17165\simsun.ttc",
    r"\Windows\SysWOW64\dbgeng.dll",
    r"\Program Files\Common Files\Microsoft Shared\ink\tabskb.dll",
]


def run(args, title, stdin_file=None):
    print("[run] %s" % title)
    fin = open(stdin_file, "rb") if stdin_file else None
    p = subprocess.Popen(args, stdin=fin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.read().decode("utf-8", "replace")
    p.wait()
    if fin:
        fin.close()
    if p.returncode != 0:
        print(out[-3000:])
        raise SystemExit("[FAIL] %s (code %d)" % (title, p.returncode))
    return out


def main():
    if not os.path.isfile(SRC):
        raise SystemExit("[FAIL] 缺少 %s" % SRC)
    if os.path.exists(WORK):
        os.chmod(WORK, stat.S_IWRITE)
        os.remove(WORK)
    shutil.copy2(SRC, WORK)
    os.chmod(WORK, stat.S_IWRITE)

    cmdfile = os.path.join(ROOT, "build", "slim5_del.txt")
    io.open(cmdfile, "w", encoding="utf-8", newline="\n").write(
        "\n".join('delete "%s"' % p for p in DEL) + "\n")
    out = run([WIMLIB, "update", WORK, "1"], "删除冗余文件", stdin_file=cmdfile)
    for line in out.splitlines():
        if "Deleting" in line or "delete" in line.lower():
            print("  " + line.strip())

    if os.path.exists(DST):
        os.chmod(DST, stat.S_IWRITE)
        os.remove(DST)
    run([WIMLIB, "export", WORK, "1", DST, "--compress=LZX", "--boot", "--check"],
        "重新压缩导出")
    w5 = os.path.getsize(DST) / 1048576.0
    w4 = os.path.getsize(SRC) / 1048576.0
    print("[ok] Kernel.slim5.wim %.2f MB（原 %.2f MB，省 %.2f MB）" % (w5, w4, w4 - w5))


if __name__ == "__main__":
    main()