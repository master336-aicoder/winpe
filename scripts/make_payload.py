# -*- coding: utf-8 -*-
"""生成 NexPE 启动台负载（payload/NexPE），并输出 GBK 编码的批处理。

cmd 在 WinPE 里默认代码页 936，批处理必须存 GBK，否则中文全是乱码。
本脚本以 UTF-8 维护源码，落盘时统一转 GBK + CRLF。
"""
import io
import os

ROOT = r"D:\cework\winpe\winpe"
PAYLOAD = os.path.join(ROOT, "payload", "NexPE")


def w(rel, text):
    path = os.path.join(PAYLOAD, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.replace("\r\n", "\n").replace("\n", "\r\n")
    with io.open(path, "w", encoding="gbk", newline="") as f:
        f.write(data)
    print("  %s (%d 字节)" % (rel, os.path.getsize(path)))


def wt(rel, text):
    """文本文件，UTF-8（给 Windows 记事本/说明用）。"""
    path = os.path.join(PAYLOAD, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(text.replace("\n", "\r\n"))
    print("  %s (%d 字节)" % (rel, os.path.getsize(path)))


START = r"""@echo off
setlocal EnableExtensions EnableDelayedExpansion
title NexPE 启动台

rem ============================================================
rem NexPE 启动台入口（由 winpeshl.ini 拉起）
rem 1) 初始化 PE 环境（网络、PnP、WMI）
rem 2) 挂载外置工具目录探测
rem 3) 进入主菜单
rem ============================================================

set "NEXPE_HOME=X:\NexPE"
set "PATH=%NEXPE_HOME%\bin;%PATH%"

if not exist "%NEXPE_HOME%\.inited" (
    echo.
    echo   正在初始化 PE 运行环境，请稍候 ...
    call wpeinit
    > "%NEXPE_HOME%\.inited" echo ok
)

call "%NEXPE_HOME%\menu.cmd"
exit /b 0
"""

# 菜单正文唯一来源：scripts/menu_src.cmd（UTF-8 维护，落盘转 GBK）
MENU = io.open(os.path.join(ROOT, "scripts", "menu_src.cmd"), encoding="utf-8").read()

README = """NexPE 工具目录说明
==================

一、目录位置
  内置工具：X:\\NexPE\\Tools\\           （打包在 boot.wim 里，随 ISO 分发）
  外置工具：任意盘符下的 \\NexPE\\Tools\\ （U 盘、移动硬盘、本地盘都行）

  启动台会把所有盘符的 \\NexPE\\Tools\\ 扫描一遍，按「分类 / 工具」两级组织：
  一级目录是分类，二级目录是工具，每个工具目录里一个 tool.ini。
  外置目录改完不用重新打包 ISO，按 R 重新扫描即可。

二、目录结构
  \\NexPE\\Tools\\00-内置工具\\01-分区管理\\tool.ini
  \\NexPE\\Tools\\02-磁盘工具\\DiskGenius\\tool.ini

  一级目录下如果直接放 tool.ini，也会被当作自成一个分类的单项工具。

三、tool.ini 字段
  Name=分区助手                  显示在菜单里的名字（必填）
  Type=exe                       类型：exe / cmd / wim（默认 exe）
  Exec=PartAssist.exe            要运行的程序（必填）
  Args=                          命令行参数（可空）
  Desc=图形化分区与数据恢复       菜单里显示的一句话说明（可空）

四、三种 Type 的含义
  exe  在工具目录下直接启动 Exec。
  cmd  开一个命令行窗口，在里面执行 Exec Args（适合带参数的 dism、bcdboot 等）。
  wim  Exec 填 wim 文件名，Args 填解包后要运行的程序相对路径。
       启动台会用 dism 把它解包到 X:\\NexPE\\wimtools\\<编号>\\ 再运行。

五、内置工具清单（X:\\NexPE\\Tools\\00-内置工具）
  01-分区管理      分区管理（diskpart）
  02-镜像部署      镜像部署 / WIM 备份还原
  03-引导修复      引导修复
  04-磁盘检查      磁盘检查
  05-任务管理器    任务管理器
  06-记事本        记事本
  07-命令提示符    命令提示符

六、扩充例子
  想加 DiskGenius，把绿色版解压到 U:\\NexPE\\Tools\\02-磁盘工具\\diskgenius\\，
  再建 tool.ini：

    Name=DiskGenius
    Type=exe
    Exec=DiskGenius.exe
    Desc=分区管理与数据恢复

  插上 U 盘启动 NexPE，按 R 重新扫描，菜单里就会出现。
"""

BUILTIN = [
    ("01-分区管理", "分区管理", "exe", "diskpart.exe", "", "diskpart 分区命令行工具"),
    ("02-镜像部署", "镜像部署", "cmd", "dism.exe", "/?", "WIM 镜像应用与捕获（dism）"),
    ("03-引导修复", "引导修复", "cmd", "bcdboot.exe", "/?", "重建 UEFI/BIOS 引导文件"),
    ("04-磁盘检查", "磁盘检查", "cmd", "chkdsk.exe", "/?", "检查并修复磁盘错误"),
    ("05-任务管理器", "任务管理器", "exe", "taskmgr.exe", "", "查看进程与性能"),
    ("06-记事本", "记事本", "exe", "notepad.exe", "", "查看和编辑文本文件"),
    ("07-命令提示符", "命令提示符", "cmd", "cmd.exe", "", "打开命令行窗口"),
]

BUILTIN_CAT = "00-内置工具"

SAMPLE_INI = """Name=示例工具（记事本）
Type=exe
Exec=notepad.exe
Desc=外置目录示例，可整目录删除或替换成自己的工具
"""


def main():
    print("[payload] 生成 %s" % PAYLOAD)
    w("start.cmd", START)
    w("menu.cmd", MENU)
    wt("README.txt", README)
    for d, name, typ, exe, args, desc in BUILTIN:
        w("Tools/%s/%s/tool.ini" % (BUILTIN_CAT, d),
          "Name=%s\nType=%s\nExec=%s\nArgs=%s\nDesc=%s\n" % (name, typ, exe, args, desc))

    # 外置示例目录：打包到 ISO 根，不进 WIM，避免和内置项重复
    ext = os.path.join(ROOT, "payload", "NexPE_ext")
    ex_tools = os.path.join(ext, "Tools", "00-示例分类", "示例工具")
    os.makedirs(ex_tools, exist_ok=True)
    with io.open(os.path.join(ex_tools, "tool.ini"), "w", encoding="gbk", newline="") as f:
        f.write(SAMPLE_INI.replace("\n", "\r\n"))
    with io.open(os.path.join(ext, "README.txt"), "w", encoding="utf-8-sig", newline="") as f:
        f.write(README.replace("\n", "\r\n"))
    print("  外置示例: %s" % ext)
    print("[done] payload 就绪")


if __name__ == "__main__":
    main()
