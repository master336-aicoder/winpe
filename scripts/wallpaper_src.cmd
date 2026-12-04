@echo off
setlocal EnableExtensions EnableDelayedExpansion
@mode con cols=90 lines=24 >nul 2>nul
title NexPE 更换壁纸

rem ============================================================
rem NexPE 壁纸切换
rem   壁纸来源：X:\NexPE\Wallpapers 及任意盘符 <D>:\NexPE\Wallpapers
rem   每次运行切换到下一张，复制成 WinXShell 当前壁纸后重启外壳
rem   壁纸放 U 盘即可扩充，PNG 需自行转成 JPG/BMP（WinXShell 只认位图）
rem ============================================================

set "WP=X:\Program Files\WinXShell\wallpaper.jpg"
set "IDX=X:\NexPE\Wallpapers\.idx"
set "LIST=%TEMP%\nexpe_wp.txt"
set "HOME=X:\NexPE\Wallpapers"

if not exist "X:\NexPE\Wallpapers\" mkdir "X:\NexPE\Wallpapers" >nul 2>nul
if not exist "%WP%" (
    echo   未找到 WinXShell 壁纸文件：%WP%
    echo   可能当前不是图形模式。
    pause >nul
    exit /b 1
)

> "%LIST%" echo.
for %%D in (X C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
    if exist "%%D:\NexPE\Wallpapers\" (
        for /f "delims=" %%F in ('dir /b "%%D:\NexPE\Wallpapers\*.jpg" "%%D:\NexPE\Wallpapers\*.bmp" 2^>nul') do (
            >> "%LIST%" echo %%D:\NexPE\Wallpapers\%%F
        )
    )
)

set /a CNT=0
for /f "usebackq delims=" %%L in ("%LIST%") do set /a CNT+=1
if "%CNT%"=="0" (
    echo   壁纸目录为空：%HOME%
    echo   放几张 jpg/bmp 进去再试。
    pause >nul
    exit /b 1
)

set "CUR=0"
if exist "%IDX%" (
    for /f "usebackq delims=" %%N in ("%IDX%") do set "CUR=%%N"
)
set /a CUR+=1
if %CUR% GTR %CNT% set /a CUR=1
> "%IDX%" echo %CUR%

set /a N=0
set "PICK="
for /f "usebackq delims=" %%L in ("%LIST%") do (
    set /a N+=1
    if !N!==%CUR% set "PICK=%%L"
)

if not defined PICK goto fail

echo   正在应用壁纸 %CUR%/%CNT%：
echo     %PICK%
copy /y "%PICK%" "%WP%" >nul 2>nul
if errorlevel 1 (
    echo   [失败] 无法写入壁纸文件，可能内核文件被锁定。
    pause >nul
    exit /b 1
)

rem 重启外壳让新壁纸生效（先杀旧进程，再拉起）
echo   正在重启桌面外壳 ...
taskkill /f /im WinXShell.exe >nul 2>nul
ping -n 2 127.0.0.1 >nul
start "" "X:\Program Files\WinXShell\WinXShell.exe" -shell
exit /b 0

:fail
echo   读取壁纸列表失败。
pause >nul
exit /b 1