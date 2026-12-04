@echo off
setlocal enabledelayedexpansion
@mode con cols=110 lines=45 >nul 2>nul
set "LOG=X:\NexPE\selftest.log"
if not exist "X:\NexPE\" set "LOG=%TEMP%\selftest.log"
> "%LOG%" echo ===== NexPE 工具自检 =====
>> "%LOG%" echo.
echo.
echo ===== NexPE 工具自检 =====
echo.
set /a TCAT=0
set /a TTOOL=0
set /a TMISS=0
set /a TAUTO=0
set /a TDRV=0
for %%D in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%D:\NexPE\Tools\" (
        >> "%LOG%" echo [盘符 %%D:]
        call :scan "%%D:\NexPE\Tools"
    )
)
>> "%LOG%" echo.
echo.
echo ==== 驱动包统计 ====
for %%D in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%D:\NexPE\Drivers\" (
        for /f "delims=" %%F in ('dir /s /b "%%D:\NexPE\Drivers\*.inf" 2^>nul') do (
            set /a TDRV+=1
            >> "%LOG%" echo   [驱动] %%F
        )
    )
)
echo.
echo 合计: 分类 !TCAT! 个, 工具 !TTOOL! 个, 缺失 !TMISS! 项, 免配置 !TAUTO! 个, 驱动包 !TDRV! 个
>> "%LOG%" echo 合计: 分类 !TCAT! 个, 工具 !TTOOL! 个, 缺失 !TMISS! 项, 免配置 !TAUTO! 个, 驱动包 !TDRV! 个
echo.
echo ==== 外置工具扫描（scan.cmd）====
if exist "X:\NexPE\scan.cmd" (
    set "NEXPE_QUIET=1"
    call "X:\NexPE\scan.cmd"
    set "NEXPE_QUIET="
    echo rc=!ERRORLEVEL!
    if exist "X:\NexPE\scan.log" type "X:\NexPE\scan.log"
    echo 桌面目录:
    dir /b /ad "X:\Users\Default\Desktop"
) else (
    echo   scan.cmd 缺失
)
echo.
echo ==== 驱动加载试验 ====
if exist "X:\NexPE\loaddrv.cmd" call "X:\NexPE\loaddrv.cmd" /quiet
echo.
echo 明细已写入 X:\NexPE\selftest.log
echo.
if not "%NEXPE_NOPAUSE%"=="1" pause >nul
exit /b 0

:scan
set "BASE=%~1"
for /d %%A in ("%BASE%\*") do (
    if exist "%%A\tool.ini" (
        set /a TCAT+=1
        >> "%LOG%" echo.
        >> "%LOG%" echo [%%~nxA]
        call :tool "%%A" "%%~nxA"
        echo   %%~nxA : 1 个工具
    ) else (
        call :scan2 "%%A"
    )
)
goto :eof

:scan2
set "HIT="
set "CC=0"
for /d %%B in ("%~1\*") do (
    set "ISTOOL="
    if exist "%%B\tool.ini" set "ISTOOL=1"
    if not defined ISTOOL call :probe "%%B"
    if defined ISTOOL (
        if not "!HIT!"=="1" (
            set "HIT=1"
            set /a TCAT+=1
            >> "%LOG%" echo.
            >> "%LOG%" echo [%~nx1]
        )
        set /a CC+=1
        if exist "%%B\tool.ini" (
            call :tool "%%B" "%~nx1"
        ) else (
            call :autotool "%%B" "%~nx1"
        )
    )
)
if "!HIT!"=="1" echo   %~nx1 : !CC! 个工具
goto :eof

rem 目录里有 exe 就置 ISTOOL（免配置外置导入）
:probe
for %%E in ("%~1\*.exe") do (
    if exist "%%~fE" if not defined ISTOOL set "ISTOOL=1"
)
goto :eof

rem 免配置工具：名称取目录名，程序取第一个 exe
:autotool
set "AN=%~nx1"
set "AE="
for %%E in ("%~1\*.exe") do (
    if exist "%%~fE" if not defined AE set "AE=%%~nxE"
)
if not defined AE goto :eof
set /a TTOOL+=1
set /a TAUTO+=1
>> "%LOG%" echo    - [%~2] !AN!  ^| exe ^| !AE!  ^| AUTO
goto :eof

:tool
set "CAT=%~2"
set "TN="
set "TT="
set "TE="
for /f "usebackq tokens=1,* delims==" %%x in ("%~1\tool.ini") do (
    if /i "%%x"=="Name" set "TN=%%y"
    if /i "%%x"=="Type" set "TT=%%y"
    if /i "%%x"=="Exec" set "TE=%%y"
)
if "%TN%"=="" set "TN=%~nx1"
if "%TT%"=="" set "TT=exe"
set /a TTOOL+=1
set "ST="
if /i "%TT%"=="cmd" (
    set "ST=CMD"
) else (
    if exist "%~1\%TE%" (
        set "ST=OK"
    ) else (
        if exist "%SystemRoot%\System32\%TE%" (
            set "ST=OK-SYS"
        ) else (
            set "ST=MISS"
            set /a TMISS+=1
        )
    )
)
>> "%LOG%" echo    - [!CAT!] !TN!  ^| !TT!  ^| !TE!  ^| !ST!
goto :eof