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

MENU = r"""@echo off
setlocal EnableExtensions EnableDelayedExpansion
mode con cols=100 lines=34 >nul 2>nul
title NexPE 启动台

rem ============================================================
rem  NexPE 启动台
rem  内置工具在 X:\NexPE\Tools（随 WIM 分发）
rem  外置工具在任意盘符的 \NexPE\Tools（U 盘 / ISO / 本地盘）
rem  每个工具一个目录，目录里放 tool.ini 描述
rem ============================================================

set "SEL="
set "N=0"
set "NEXPE_HOME=X:\NexPE"
set "TOOLS_DIR_NAME=NexPE\Tools"

rem ---------- 扫描 ----------
:scan
cls
echo   正在扫描工具目录 ...
set "N=0"
for %%D in (X C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
    if exist "%%D:\%TOOLS_DIR_NAME%\" (
        for /d %%T in ("%%D:\%TOOLS_DIR_NAME%\*") do (
            if exist "%%~fT\tool.ini" (
                call :add_tool "%%~fT"
            )
        )
    )
)

rem ---------- 菜单 ----------
:menu
cls
echo ============================================================
echo    NexPE 启动台      版本 M0     可用工具：%N% 个
echo ============================================================
if "%N%"=="0" (
    echo    未发现任何工具。请在 U 盘的 \NexPE\Tools\ 下放置工具目录，
    echo    每个目录里放一个 tool.ini（格式见 README.txt）。
    echo.
)
for /l %%i in (1,1,%N%) do (
    call echo    [%%i] %%NAME_%%i%%
)
echo ------------------------------------------------------------
echo    [R] 重新扫描工具目录        [C] 命令提示符
echo    [T] 查看工具目录说明        [B] 重启计算机
echo    [S] 关闭计算机              [Q] 退出到命令行
echo ============================================================
set "SEL="
set /p "SEL=  请输入编号后回车："
if not defined SEL goto menu

if /i "%SEL%"=="R" goto scan
if /i "%SEL%"=="C" goto shell
if /i "%SEL%"=="T" goto readme
if /i "%SEL%"=="B" goto reboot
if /i "%SEL%"=="S" goto shutdown
if /i "%SEL%"=="Q" goto quit

rem ---------- 执行工具 ----------
set "IDX=%SEL%"
call set "TNAME=%%NAME_%IDX%%%"
if not defined TNAME (
    echo.
    echo   无效编号：%SEL%
    timeout /t 2 >nul
    goto menu
)
call set "TTYPE=%%TYPE_%IDX%%%"
call set "TEXEC=%%EXEC_%IDX%%%"
call set "TARGS=%%ARGS_%IDX%%%"
call set "TDIR=%%DIR_%IDX%%%"

echo.
echo   启动：%TNAME%
call echo   说明：%%DESC_%IDX%%%
echo   位置：%TDIR%

if /i "%TTYPE%"=="wim" goto run_wim
if /i "%TTYPE%"=="cmd" goto run_cmd

pushd "%TDIR%"
start "" "%TEXEC%" %TARGS%
popd
goto menu

:run_cmd
pushd "%TDIR%"
start "NexPE - %TNAME%" cmd.exe /k "%TEXEC% %TARGS%"
popd
goto menu

:run_wim
rem WIM 型工具：解包到内存盘后运行（用系统自带 dism，不依赖第三方）
set "APPDIR=X:\NexPE\wimtools\%IDX%"
if not exist "%APPDIR%" mkdir "%APPDIR%" >nul 2>nul
echo   正在解包 WIM 工具，请稍候 ...
dism /apply-image /imagefile:"%TDIR%\%TEXEC%" /index:1 /applydir:"%APPDIR%"
if errorlevel 1 (
    echo   [失败] WIM 解包失败，请检查文件是否完整。
    pause
    goto menu
)
if exist "%APPDIR%\%TARGS%" (
    start "" "%APPDIR%\%TARGS%"
) else (
    echo   [提示] 已解包到 %APPDIR%，tool.ini 的 Args 需填要运行的程序名。
    start "" "cmd.exe" /k "cd /d %APPDIR%"
)
goto menu

rem ---------- 读取 tool.ini ----------
:add_tool
set /a N+=1
set "DIR_%N%=%~1"
set "NAME_%N%=未命名工具"
set "TYPE_%N%=exe"
set "EXEC_%N%="
set "ARGS_%N%="
set "DESC_%N%=（无描述）"
for /f "usebackq tokens=1,* delims==" %%a in ("%~1\tool.ini") do (
    if /i "%%a"=="Name" set "NAME_%N%=%%b"
    if /i "%%a"=="Type" set "TYPE_%N%=%%b"
    if /i "%%a"=="Exec" set "EXEC_%N%=%%b"
    if /i "%%a"=="Args" set "ARGS_%N%=%%b"
    if /i "%%a"=="Desc" set "DESC_%N%=%%b"
)
if not defined EXEC_%N% set "EXEC_%N%=cmd.exe"
goto :eof

rem ---------- 快捷项 ----------
:shell
start "NexPE 命令提示符" cmd.exe /k "cd /d X:\ && echo NexPE 命令行就绪。输入 help 查看可用命令。"
goto menu

:readme
if exist "X:\NexPE\README.txt" (
    start "" notepad.exe "X:\NexPE\README.txt"
) else (
    echo   说明文件缺失。
    timeout /t 2 >nul
)
goto menu

:reboot
echo.
set /p "C=  确认重启？(Y/N)："
if /i "%C%"=="Y" wpeutil reboot
goto menu

:shutdown
echo.
set /p "C=  确认关机？(Y/N)："
if /i "%C%"=="Y" wpeutil shutdown
goto menu

:quit
echo.
echo   已退出启动台。输入 nexpe 可随时回到启动台。
exit /b 0
"""

README = """NexPE 工具目录说明
==================

一、目录位置
  内置工具：X:\\NexPE\\Tools\\           （打包在 boot.wim 里，随 ISO 分发）
  外置工具：任意盘符下的 \\NexPE\\Tools\\ （U 盘、移动硬盘、本地盘都行）

  启动台会把所有盘符的 \\NexPE\\Tools\\ 扫描一遍，每个子目录算一个工具。
  外置目录改完不用重新打包 ISO，按 R 重新扫描即可。

二、一个工具 = 一个目录 + 一个 tool.ini
  例：U:\\NexPE\\Tools\\diskgenius\\
        tool.ini
        DiskGenius.exe
        其它 dll ...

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

五、内置工具清单（X:\\NexPE\\Tools）
  01-diskpart      分区管理
  02-dism          镜像部署 / WIM 备份还原
  03-bcdboot       引导修复
  04-chkdsk        磁盘检查
  05-taskmgr       任务管理器
  06-notepad       记事本
  07-cmd           命令提示符

六、扩充例子
  想加 DiskGenius，把绿色版解压到 U:\\NexPE\\Tools\\diskgenius\\，
  再建 tool.ini：

    Name=DiskGenius
    Type=exe
    Exec=DiskGenius.exe
    Desc=分区管理与数据恢复

  插上 U 盘启动 NexPE，按 R 重新扫描，菜单里就会出现。
"""

BUILTIN = [
    ("01-diskpart", "分区管理", "exe", "diskpart.exe", "", "diskpart 分区命令行工具"),
    ("02-dism", "镜像部署", "cmd", "dism.exe", "/?", "WIM 镜像应用与捕获（dism）"),
    ("03-bcdboot", "引导修复", "cmd", "bcdboot.exe", "/?", "重建 UEFI/BIOS 引导文件"),
    ("04-chkdsk", "磁盘检查", "cmd", "chkdsk.exe", "/?", "检查并修复磁盘错误"),
    ("05-taskmgr", "任务管理器", "exe", "taskmgr.exe", "", "查看进程与性能"),
    ("06-notepad", "记事本", "exe", "notepad.exe", "", "查看和编辑文本文件"),
    ("07-cmd", "命令提示符", "cmd", "cmd.exe", "", "打开命令行窗口"),
]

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
        w("Tools/%s/tool.ini" % d,
          "Name=%s\nType=%s\nExec=%s\nArgs=%s\nDesc=%s\n" % (name, typ, exe, args, desc))

    # 外置示例目录：打包到 ISO 根，不进 WIM，避免和内置项重复
    ext = os.path.join(ROOT, "payload", "NexPE_ext")
    ex_tools = os.path.join(ext, "Tools", "00-example")
    os.makedirs(ex_tools, exist_ok=True)
    with io.open(os.path.join(ex_tools, "tool.ini"), "w", encoding="gbk", newline="") as f:
        f.write(SAMPLE_INI.replace("\n", "\r\n"))
    with io.open(os.path.join(ext, "README.txt"), "w", encoding="utf-8-sig", newline="") as f:
        f.write(README.replace("\n", "\r\n"))
    print("  外置示例: %s" % ext)
    print("[done] payload 就绪")


if __name__ == "__main__":
    main()
