@echo off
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
