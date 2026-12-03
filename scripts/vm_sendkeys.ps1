# 向 VMware 虚拟机窗口发送按键（无需 VMware Tools）
param(
    [Parameter(Mandatory=$true)][string]$Keys,
    [string]$TitleLike = "NexPE",
    [int]$DelayMs = 600
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$code = @'
using System;
using System.Runtime.InteropServices;
public class Win32Focus {
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
}
'@
Add-Type -TypeDefinition $code

$proc = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*" } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WINDOW"; exit 1 }

$h = $proc.MainWindowHandle
[void][Win32Focus]::ShowWindow($h, 9)
[void][Win32Focus]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 700

if ([Win32Focus]::GetForegroundWindow() -ne $h) {
    Write-Output "WARN_NOT_FOCUSED"
}

[System.Windows.Forms.SendKeys]::SendWait($Keys)
Start-Sleep -Milliseconds $DelayMs
Write-Output ("已发送: " + $Keys)