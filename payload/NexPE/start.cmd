@echo off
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
