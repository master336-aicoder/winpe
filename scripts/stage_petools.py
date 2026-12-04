#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 D:\\PEtools 下的工具按分类归档成 NexPE 外置工具树。

输出结构（两级：分类 / 工具）：
    payload/NexPE_ext/Tools/<NN-分类>/<工具名>/tool.ini + 工具文件

tool.ini 以 GBK + CRLF 落盘（WinPE cmd 默认代码页 936）。
二进制不进 git（见 .gitignore），全部由本脚本从 D:\\PEtools 可重现生成。
"""
import os
import shutil
import sys

SRC = r"D:\PEtools"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "payload", "NexPE_ext", "Tools")

# (分类, [(工具名, 源相对路径, 入口, 类型, 参数, 说明)])
PLAN = [
    ("01-系统安装", [
        ("WinNTSetup", r"系统安装\WinNTSetup_x64", "WinNTSetup_x64.exe", "exe", "", "Windows 安装器，支持 wim/esd 部署"),
        ("SetupXP", r"系统安装\SetupXP", "SetupXP.exe", "exe", "", "XP/2003 安装辅助（旧系统）"),
    ]),
    ("02-磁盘工具", [
        ("DiskGenius", r"磁盘工具\DiskGenius", "DiskGenius.exe", "exe", "", "分区管理与数据恢复（商业软件，用户自备）"),
        ("分区助手", r"磁盘工具\分区助手", "StartPartAssist64.exe", "exe", "", "无损分区调整与克隆"),
        ("Ghost", r"磁盘工具\Ghost_x64", "Ghost64.exe", "exe", "", "Symantec Ghost 镜像备份还原"),
        ("GhostExp", r"磁盘工具\Ghost_x64", "Ghostexp.exe", "exe", "", "GHO 镜像浏览器"),
        ("ImageX", r"磁盘工具\IMAGEX", "IMAGEX.EXE", "cmd", "", "WIM 镜像捕获与应用（命令行）"),
        ("低格工具", r"磁盘工具\LLFTOOL", "LLFTOOL.EXE", "exe", "", "硬盘低级格式化"),
        ("分区显示", r"磁盘工具\ShowDrivs_x64", "ShowDrivs.exe", "exe", "", "显示所有分区（含隐藏分区）"),
    ]),
    ("03-文件工具", [
        ("7-Zip", r"7-Zip", "7zFM.exe", "exe", "", "压缩包管理器，支持 7z/zip/rar 解压"),
        ("Everything", r"文件工具\Everything", "Everything.exe", "exe", "", "全盘文件名秒搜"),
        ("UltraISO", r"文件工具\UltraISO", "UltraISO.exe", "exe", "", "ISO 编辑与启动盘制作"),
        ("WimTool", r"文件工具\WimTool", "WimTool.EXE", "exe", "", "WIM 挂载与编辑（图形）"),
        ("文件校验", r"文件工具\Hash", "Hash.exe", "exe", "", "MD5/SHA1/SHA256 校验"),
        ("Recuva", r"文件工具\Recuva", "recuva64.exe", "exe", "", "误删文件恢复"),
    ]),
    ("04-引导修复", [
        ("引导修复", r"引导修复\BIOS+UEFI引导修复工具", "BIOS+UEFI引导修复工具.exe", "exe", "", "BIOS/UEFI 双引导一键修复"),
        ("NTBOOTautofix", r"引导修复\NTBOOTautofix", "NTBOOTautofix.exe", "exe", "", "NT 系列引导自动修复"),
        ("UEfix", r"引导修复\UEfix", "UEfix.exe", "exe", "", "UEFI 引导修复与 ESP 重建"),
    ]),
    ("05-硬件检测", [
        ("AIDA64", r"硬件检测\AIDA64", "aida64.exe", "exe", "", "硬件信息与稳定性测试（商业软件）"),
        ("HDTune", r"硬件检测\HDTune", "HDTune.exe", "exe", "", "硬盘健康与坏道扫描"),
        ("DisplayX", r"硬件检测\DisplayX", "DisplayX.exe", "exe", "", "显示器坏点与灰阶测试"),
        ("MemTest", r"硬件检测\MemTest", "MemTest.exe", "exe", "", "内存稳定性测试"),
        ("键盘测试", r"硬件检测\KeyboardTest", "KeyboardTest.exe", "exe", "", "键盘按键与鼠标按键检测"),
    ]),
    ("06-系统工具", [
        ("Dism++", r"系统工具\Dism++", "Dism++x64.exe", "exe", "", "系统映像维护与清理"),
        ("RunScanner", r"系统工具\RunScanner", "RunScanner.exe", "exe", "", "启动项与自启动扫描"),
        ("AutoDisplay", r"PE工具\AutoDisplay.exe", "AutoDisplay.exe", "exe", "", "自动设置屏幕分辨率"),
        ("Mouse", r"PE工具\Mouse.exe", "Mouse.exe", "exe", "", "鼠标指针方案设置"),
        ("SetPageFile", r"PE工具\SetPageFile.exe", "SetPageFile.exe", "exe", "", "设置虚拟内存页面文件"),
        ("计算器", r"系统工具\Calc.exe", "Calc.exe", "exe", "", "科学计算器"),
    ]),
    ("07-密码管理", [
        ("NTPWEdit", r"密码管理\NTPWEdit_x64", "NTPWEdit_x64.exe", "exe", "", "离线清除/修改 Windows 账户密码"),
        ("Dialupass", r"密码管理\Dialupass", "Dialupass.exe", "exe", "", "导出本机拨号与宽带账号密码"),
        ("Dialupass2003", r"密码管理\Dialupass2003", "Dialupass.exe", "exe", "", "旧系统拨号密码导出"),
    ]),
    ("08-图像工具", [
        ("ACDSee", r"图像工具\ACDSee", "ACDSee.exe", "exe", "", "看图与图片浏览"),
        ("屏幕截图", r"图像工具\SNAPSHOT", "SNAPSHOT.EXE", "exe", "", "屏幕抓图与保存"),
    ]),
]

# 单文件工具：源文件 -> (分类, 工具名, 入口, 说明)
SINGLE = [
    (r"imdisk.cpl", "02-磁盘工具", "ImDisk", "imdisk.cpl", ""),
    (r"imdisk.exe", "02-磁盘工具", "ImDisk", "imdisk.exe", ""),
]

# 只复制文件、不生成 tool.ini 的目录（缺主程序，用户可自行补齐）
RAW_ONLY = [
    ("freeime", "09-输入法", "极点五笔"),
]


def write_ini(path, name, typ, exe, args, desc):
    lines = [
        "Name=%s" % name,
        "Type=%s" % typ,
        "Exec=%s" % exe,
        "Args=%s" % args,
        "Desc=%s" % desc,
    ]
    data = ("\r\n".join(lines) + "\r\n").encode("gbk", "replace")
    with open(path, "wb") as f:
        f.write(data)


def copy_tree(src, dst):
    if not os.path.isdir(src):
        print("  [skip] 源目录不存在: %s" % src)
        return 0
    total = 0
    for base, dirs, files in os.walk(src):
        rel = os.path.relpath(base, src)
        out = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(out, exist_ok=True)
        for fn in files:
            s = os.path.join(base, fn)
            shutil.copy2(s, os.path.join(out, fn))
            total += 1
    return total


def sanitize(name):
    """目录名去掉 Windows 非法字符，保留中文。"""
    bad = '<>:"/\\|?*'
    out = "".join(c for c in name if c not in bad)
    return out.strip() or "tool"


def main():
    if not os.path.isdir(SRC):
        print("源目录不存在: %s" % SRC)
        return 1
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    os.makedirs(DST, exist_ok=True)

    count = 0
    files = 0
    manifest = []

    for cat, tools in PLAN:
        for name, rel_src, exe, typ, args, desc in tools:
            count += 1
            src = os.path.join(SRC, rel_src)
            tool_dir = os.path.join(DST, cat, sanitize(name))
            os.makedirs(tool_dir, exist_ok=True)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(tool_dir, exe))
                files += 1
            else:
                files += copy_tree(src, tool_dir)
            write_ini(os.path.join(tool_dir, "tool.ini"), name, typ, exe, args, desc)
            manifest.append((cat, name, typ, exe))
            print("  [ok] %s / %s -> %s" % (cat, name, exe))

    # ImDisk 单文件：.cpl 与 .exe 归到同一工具目录
    tool_dir = os.path.join(DST, "02-磁盘工具", "ImDisk")
    os.makedirs(tool_dir, exist_ok=True)
    got = 0
    for rel, _c, _n, _e, _d in SINGLE:
        s = os.path.join(SRC, rel)
        if os.path.isfile(s):
            shutil.copy2(s, os.path.join(tool_dir, os.path.basename(rel)))
            got += 1
            files += 1
    if got:
        count += 1
        write_ini(os.path.join(tool_dir, "tool.ini"), "ImDisk", "cmd",
                  r"rundll32.exe", r"shell32.dll,Control_RunDLL imdisk.cpl",
                  "内存虚拟磁盘（图形控制面板）")
        manifest.append(("02-磁盘工具", "ImDisk", "cmd", "imdisk.cpl"))
        print("  [ok] 02-磁盘工具 / ImDisk -> imdisk.cpl")

    # 缺主程序的目录：只放文件
    for rel, cat, name in RAW_ONLY:
        src = os.path.join(SRC, rel)
        tool_dir = os.path.join(DST, cat, sanitize(name))
        n = copy_tree(src, tool_dir)
        if n:
            files += n
            print("  [raw] %s / %s -> %d 个文件（缺主程序，未生成 tool.ini）" % (cat, name, n))

    size = 0
    for base, _d, fs in os.walk(DST):
        for fn in fs:
            size += os.path.getsize(os.path.join(base, fn))

    print("")
    print("分类: %d  工具: %d  文件: %d  体积: %.2f MB" % (
        len(set(c for c, _ in [(m[0], 0) for m in manifest])), count, files, size / 1048576.0))
    print("输出: %s" % DST)
    return 0


if __name__ == "__main__":
    sys.exit(main())