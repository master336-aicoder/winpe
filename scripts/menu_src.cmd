@echo off
setlocal EnableExtensions EnableDelayedExpansion
mode con cols=100 lines=34 >nul 2>nul
title NexPE 启动台

rem ============================================================
rem  NexPE 启动台（分类式两级菜单）
rem  内置工具在 X:\NexPE\Tools\<分类>\<工具>\tool.ini
rem  外置工具在任意盘符 \NexPE\Tools\<分类>\<工具>\tool.ini
rem  扫描结果写入索引文件，菜单用 for /f 直接读字段，
rem  避免批处理嵌套变量展开（!VAR_%%a! 之类）踩坑。
rem ============================================================

set "SEL="
set "NEXPE_HOME=X:\NexPE"
set "TOOLS_DIR_NAME=NexPE\Tools"
set "IDXFILE=%NEXPE_HOME%\.index"

rem ---------- 扫描 ----------
:scan
cls
echo   正在扫描工具目录 ...
> "%IDXFILE%" echo.
for %%D in (X C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
    if exist "%%D:\%TOOLS_DIR_NAME%\" (
        for /d %%T in ("%%D:\%TOOLS_DIR_NAME%\*") do (
            if exist "%%~fT\tool.ini" (
                call :reg "%%~nxT" "%%~fT"
            ) else (
                rem 一级目录本身可能就是工具（直接放 exe，没有 tool.ini）
                call :auto "%%~nxT" "%%~fT"
                for /d %%S in ("%%~fT\*") do (
                    if exist "%%~fS\tool.ini" (
                        call :reg "%%~nxT" "%%~fS"
                    ) else (
                        rem 无 tool.ini 时自动识别目录内的 exe，实现外部导入免配置
                        call :auto "%%~nxT" "%%~fS"
                    )
                )
            )
        )
    )
)

rem ---------- 分类统计 ----------
set "CI=0"
for /f "usebackq tokens=1 delims=|" %%a in ("%IDXFILE%") do (
    if not defined SEEN_%%a (
        set /a CI+=1
        set "CATL_!CI!=%%a"
        set "SEEN_%%a=!CI!"
    )
)
for /l %%i in (1,1,!CI!) do set "CNT_%%i=0"
for /f "usebackq tokens=1 delims=|" %%a in ("%IDXFILE%") do (
    set /a CNT_!SEEN_%%a!+=1
)
set "CATN=%CI%"
set "TOTAL=0"
for /f "usebackq tokens=1 delims=|" %%a in ("%IDXFILE%") do set /a TOTAL+=1

rem ---------- 分类菜单 ----------
:menu
cls
echo ============================================================
echo    NexPE 启动台      版本 M0     分类：%CATN% 个   工具：%TOTAL% 个
echo ============================================================
if "%TOTAL%"=="0" (
    echo    未发现任何工具。请在 U 盘的 \NexPE\Tools\ 下放置分类目录，
    echo    分类目录里再放工具目录，每个工具目录里一个 tool.ini。
    echo.
)
for /l %%i in (1,1,%CATN%) do (
    call echo    [%%i] %%CATL_%%i%%   ^(!CNT_%%i! 个工具^)
)
echo ------------------------------------------------------------
echo    [R] 重新扫描工具目录        [D] 加载外置驱动
echo    [C] 命令提示符              [T] 查看工具目录说明
echo    [B] 重启计算机              [S] 关闭计算机
echo    [Q] 退出到命令行
echo ============================================================
set "SEL="
set /p "SEL=  请输入分类编号后回车："
if not defined SEL goto menu

if /i "%SEL%"=="R" goto scan
if /i "%SEL%"=="D" goto loaddrv
if /i "%SEL%"=="C" goto shell
if /i "%SEL%"=="T" goto readme
if /i "%SEL%"=="B" goto reboot
if /i "%SEL%"=="S" goto shutdown
if /i "%SEL%"=="Q" goto quit

set "CNAME="
for /l %%i in (1,1,%CATN%) do (
    if "%SEL%"=="%%i" set "CNAME=!CATL_%%i!"
)
if not defined CNAME (
    echo.
    echo   无效编号：%SEL%
    timeout /t 2 >nul
    goto menu
)

rem ---------- 工具菜单 ----------
:toollist
cls
echo ============================================================
echo    NexPE 启动台   ^>  %CNAME%
echo ============================================================
set "K=0"
for /f "usebackq tokens=1-6,* delims=|" %%a in ("%IDXFILE%") do (
    if /i "%%a"=="%CNAME%" (
        set /a K+=1
        echo    [!K!] %%b
        if not "%%f"=="~" echo          %%f
    )
)
echo ------------------------------------------------------------
echo    [0] 返回分类列表            [R] 重新扫描工具目录
echo ============================================================
set "SEL="
set /p "SEL=  请输入工具编号后回车："
if not defined SEL goto toollist
if "%SEL%"=="0" goto menu
if /i "%SEL%"=="R" goto scan

rem ---------- 取出选中工具 ----------
set "TNAME="
set "K=0"
for /f "usebackq tokens=1-6,* delims=|" %%a in ("%IDXFILE%") do (
    if /i "%%a"=="%CNAME%" (
        set /a K+=1
        if !K!==%SEL% (
            set "TNAME=%%b"
            set "TTYPE=%%c"
            set "TEXEC=%%d"
            set "TARGS=%%e"
            set "TDESC=%%f"
            set "TDIR=%%g"
        )
    )
)
if not defined TNAME (
    echo.
    echo   无效编号：%SEL%
    timeout /t 2 >nul
    goto toollist
)
if "%TARGS%"=="~" set "TARGS="
if "%TDESC%"=="~" set "TDESC="

echo.
echo   启动：%TNAME%
if not "%TDESC%"=="" echo   说明：%TDESC%
echo   位置：%TDIR%

if /i "%TTYPE%"=="wim" goto run_wim
if /i "%TTYPE%"=="cmd" goto run_cmd

pushd "%TDIR%"
start "" "%TEXEC%" %TARGS%
popd
goto toollist

:run_cmd
pushd "%TDIR%"
start "NexPE - %TNAME%" cmd.exe /k "%TEXEC% %TARGS%"
popd
goto toollist

:run_wim
rem WIM 型工具：解包到内存盘后运行（用系统自带 dism，不依赖第三方）
set "APPDIR=X:\NexPE\wimtools\%CNAME%"
if not exist "%APPDIR%" mkdir "%APPDIR%" >nul 2>nul
echo   正在解包 WIM 工具，请稍候 ...
dism /apply-image /imagefile:"%TDIR%\%TEXEC%" /index:1 /applydir:"%APPDIR%"
if errorlevel 1 (
    echo   [失败] WIM 解包失败，请检查文件是否完整。
    pause
    goto toollist
)
if exist "%APPDIR%\%TARGS%" (
    start "" "%APPDIR%\%TARGS%"
) else (
    echo   [提示] 已解包到 %APPDIR%，tool.ini 的 Args 需填要运行的程序名。
    start "" "cmd.exe" /k "cd /d %APPDIR%"
)
goto toollist

rem ---------- 登记一个工具（写索引行） ----------
rem  索引字段：分类|名称|类型|程序|参数|说明|目录
rem  参数与说明为空时写 ~ 占位，避免 for /f 跳过空字段导致错位
:reg
set "CAT=%~1"
set "TDIR=%~2"
set "RNAME=未命名工具"
set "RTYPE=exe"
set "REXEC="
set "RARGS=~"
set "RDESC=~"
for /f "usebackq tokens=1,* delims==" %%a in ("%~2\tool.ini") do (
    if /i "%%a"=="Name" set "RNAME=%%b"
    if /i "%%a"=="Type" set "RTYPE=%%b"
    if /i "%%a"=="Exec" set "REXEC=%%b"
    if /i "%%a"=="Args" if not "%%b"=="" set "RARGS=%%b"
    if /i "%%a"=="Desc" if not "%%b"=="" set "RDESC=%%b"
)
if not defined REXEC set "REXEC=cmd.exe"
if not defined RTYPE set "RTYPE=exe"
>> "%IDXFILE%" echo %CAT%^|%RNAME%^|%RTYPE%^|%REXEC%^|%RARGS%^|%RDESC%^|%TDIR%
goto :eof

rem ---------- 自动识别：无 tool.ini 的目录，取第一个 exe 当主程序 ----------
rem  用途：用户把绿色软件整个目录拷到 U:\NexPE\Tools\<分类>\ 下即可直接出现在菜单，
rem  不需要手写 tool.ini；需要配参数时再自己补一个 tool.ini 覆盖。
rem  索引字段：分类|名称|类型|程序|参数|说明|目录
:auto
set "ADIR=%~2"
set "AEXE="
for %%E in ("%ADIR%\*.exe") do (
    if exist "%%~fE" if not defined AEXE set "AEXE=%%~nxE"
)
if not defined AEXE goto :eof
>> "%IDXFILE%" echo %~1^|%~nx2^|exe^|%AEXE%^|~^|~^|%ADIR%
goto :eof

rem ---------- 快捷项 ----------
:loaddrv
if exist "X:\NexPE\loaddrv.cmd" (
    call "X:\NexPE\loaddrv.cmd"
) else (
    echo   驱动加载器缺失：X:\NexPE\loaddrv.cmd
    pause >nul
)
goto menu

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