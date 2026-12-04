@echo off
rem NexPE 外置工具扫描器（纯 cmd，不依赖 VBScript/COM）
rem 扫描各盘 \NexPE\Tools\<分类>\<工具>，在桌面与开始菜单按分类建目录，
rem 每个工具生成一个 .cmd 启动器，双击即运行。
setlocal enabledelayedexpansion
set "LOG=X:\NexPE\scan.log"
if not exist "X:\NexPE\" set "LOG=%TEMP%\scan.log"
> "%LOG%" echo ===== NexPE 外置工具扫描 =====

set "DSK1=X:\Users\Default\Desktop"
set "DSK2=X:\Windows\System32\config\systemprofile\Desktop"
set "SMR=X:\ProgramData\Microsoft\Windows\Start Menu\Programs\NexPE工具"
set "CATL=X:\NexPE\.catlist"
set /a TOTAL=0

rem ---- 先清掉上一轮生成的分类目录，避免残留 ----
if exist "%CATL%" (
    for /f "usebackq delims=" %%L in ("%CATL%") do (
        if exist "%DSK1%\%%L" rd /s /q "%DSK1%\%%L"
        if exist "%DSK2%\%%L" rd /s /q "%DSK2%\%%L"
        if exist "%SMR%\%%L" rd /s /q "%SMR%\%%L"
    )
    del /q "%CATL%" >nul 2>nul
    if exist "X:\NexPE\.cat" rd /s /q "X:\NexPE\.cat" >nul 2>nul
)
if not exist "%DSK1%" md "%DSK1%" >nul 2>nul
if not exist "%DSK2%" md "%DSK2%" >nul 2>nul
if not exist "%SMR%" md "%SMR%" >nul 2>nul

for %%D in (X C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
    if exist "%%D:\NexPE\Tools\" (
        >> "%LOG%" echo [盘 %%D:]
        for /d %%C in ("%%D:\NexPE\Tools\*") do (
            set "CN=%%~nxC"
            if /i "!CN!"=="00-内置工具" (
                >> "%LOG%" echo   跳过内置 !CN!
            ) else (
                call :cat "%%~fC" "!CN!"
            )
        )
    )
)

>> "%LOG%" echo 合计生成启动器 %TOTAL% 个
if "%NEXPE_QUIET%"=="1" exit /b 0
echo 外置工具扫描完成，共 %TOTAL% 个启动器（见 %LOG%）
exit /b 0

rem ------------------------------------------------------------
rem :cat <分类目录> <分类名>
:cat
set "CDIR=%~1"
set "CN=%~2"
set "MADE="
rem 分类目录本身就是一个工具（有 tool.ini 或无子目录但有 exe）
if exist "%CDIR%\tool.ini" (
    call :tool "%CDIR%" "%CN%" "%CN%"
    goto :eof
)
set "SUB=0"
for /d %%S in ("%CDIR%\*") do (
    set "SUB=1"
    call :tool "%%~fS" "%CN%" "%%~nxS"
)
if "!SUB!"=="0" call :tool "%CDIR%" "%CN%" "%CN%"
goto :eof

rem :tool <工具目录> <分类名> <工具名>
:tool
set "TDIR=%~1"
set "CNAME=%~2"
set "TNAME=%~3"
set "TEXE="
set "TARGS="
set "TTYPE=exe"
if exist "%TDIR%\tool.ini" (
    for /f "usebackq tokens=1,* delims==" %%x in ("%TDIR%\tool.ini") do (
        if /i "%%x"=="Name" set "TNAME=%%y"
        if /i "%%x"=="Type" set "TTYPE=%%y"
        if /i "%%x"=="Exec" set "TEXE=%%y"
        if /i "%%x"=="Args" set "TARGS=%%y"
    )
) else (
    for %%F in ("%TDIR%\*.exe") do (
        if exist "%%~fF" if not defined TEXE set "TEXE=%%~nxF"
    )
)
if not defined TEXE (
    >> "%LOG%" echo   跳过（无 exe）!TNAME!  %TDIR%
    goto :eof
)
call :one "%TDIR%" "%CNAME%" "%TNAME%"
goto :eof

rem :one <目录> <分类> <名称>
:one
set "ODIR=%~1"
set "OCAT=%~2"
set "ONAME=%~3"

call :mk "%DSK1%" "%OCAT%" "!ONAME!" "%ODIR%" "%TEXE%" "%TARGS%" "%TTYPE%"
call :mk "%DSK2%" "%OCAT%" "!ONAME!" "%ODIR%" "%TEXE%" "%TARGS%" "%TTYPE%"
call :mk "%SMR%" "%OCAT%" "!ONAME!" "%ODIR%" "%TEXE%" "%TARGS%" "%TTYPE%"
rem 记分类名，供下次清理
if not exist "X:\NexPE\.cat\!OCAT!" (
    if not exist "X:\NexPE\.cat" md "X:\NexPE\.cat" >nul 2>nul
    > "X:\NexPE\.cat\!OCAT!" echo 1
    >> "%CATL%" echo !OCAT!
)
set /a TOTAL+=1
>> "%LOG%" echo    [%OCAT%] %ONAME% ^| %TTYPE% ^| %TEXE% ^| %TARGS%
goto :eof

rem :mk <根目录> <分类> <名称> <工具目录> <exe> <参数> <类型>
:mk
set "ROOT=%~1"
set "KAT=%~2"
set "NAM=%~nx3"
set "LDIR=%~4"
set "LEXE=%~5"
set "LARG=%~6"
set "LTYP=%~7"
set "KDIR=%ROOT%\%KAT%"
if not exist "%KDIR%" md "%KDIR%" >nul 2>nul
if not exist "%KDIR%\__nexpe.txt" > "%KDIR%\__nexpe.txt" echo NexPE tool category
set "LNK=%KDIR%\%NAM%.cmd"
> "%LNK%" echo @echo off
>> "%LNK%" echo cd /d "%LDIR%"
if /i "%LTYP%"=="cmd" (
    >> "%LNK%" echo start "" "%SystemRoot%\System32\cmd.exe" /k "%LEXE% %LARG%"
) else (
    >> "%LNK%" echo start "" "%LEXE%" %LARG%
)
goto :eof