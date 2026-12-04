@echo off
setlocal enabledelayedexpansion
rem ============================================================
rem NexPE 驱动加载器
rem   扫描各盘符下 NexPE\Drivers\<类别>\<包名>\*.inf
rem   用 WinPE 自带 drvload.exe 逐个加载，日志写 X:\NexPE\drivers.log
rem   参数 /quiet : 不显示进度，只回写日志（启动时自动调用）
rem ============================================================

set "QUIET=0"
if /i "%~1"=="/quiet" set "QUIET=1"
if "%QUIET%"=="0" @mode con cols=100 lines=40 >nul 2>nul

set "LOG=X:\NexPE\drivers.log"
set /a TOTAL=0
set /a OK=0
set /a FAIL=0
set /a NETN=0

> "%LOG%" echo ===== NexPE 驱动加载 =====

for %%D in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%D:\NexPE\Drivers\" (
        echo [盘符 %%D:] >> "%LOG%"
rem 注意：WinPE 的 cmd 下 for /r 在此路径形态下不枚举子目录，改用 dir /s /b
        for /f "delims=" %%F in ('dir /s /b "%%D:\NexPE\Drivers\*.inf" 2^>nul') do (
            set /a TOTAL+=1
            set "PF=%%F"
            if not "!PF:\网卡\=!"=="!PF!" set /a NETN+=1
            if "%QUIET%"=="0" echo   正在加载 %%~nxF ...
            drvload.exe "%%F" >> "%LOG%" 2>&1
            if errorlevel 1 (
                set /a FAIL+=1
                echo   [FAIL] %%F >> "%LOG%"
            ) else (
                set /a OK+=1
                echo   [ OK ] %%F >> "%LOG%"
            )
        )
    )
)

>> "%LOG%" echo 合计: 驱动包 !TOTAL! 个, 成功 !OK! 个, 失败 !FAIL! 个, 其中网卡 !NETN! 个
echo   [驱动加载] 扫描 !TOTAL! 个，成功 !OK! 个，失败 !FAIL! 个（网卡 !NETN! 个）

if "%QUIET%"=="1" goto :eof

echo.
echo ===== NexPE 驱动加载结果 =====
echo   驱动包: !TOTAL! 个    成功: !OK! 个    失败: !FAIL! 个
echo   明细: X:\NexPE\drivers.log
echo.
echo 按任意键返回 ...
pause >nul
exit /b 0