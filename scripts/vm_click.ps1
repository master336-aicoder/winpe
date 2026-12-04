# 点击 VMware 虚拟机窗口客户区中心，使其抓取键盘输入
param(
    [string]$TitleLike = "NexPE",
    [double]$RelX = 0.5,
    [double]$RelY = 0.5,
    [switch]$Double
)

Add-Type -AssemblyName System.Windows.Forms

$code = @'
using System;
using System.Runtime.InteropServices;
public class Win32Click {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")]
    public static extern bool SetCursorPos(int X, int Y);
    [DllImport("user32.dll")]
    public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
}
'@
Add-Type -TypeDefinition $code

$proc = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*" } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WINDOW"; exit 1 }

$h = $proc.MainWindowHandle
[void][Win32Click]::ShowWindow($h, 9)
[void][Win32Click]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 600

$r = New-Object Win32Click+RECT
[void][Win32Click]::GetWindowRect($h, [ref]$r)

$x = [int]($r.Left + ($r.Right - $r.Left) * $RelX)
$y = [int]($r.Top + ($r.Bottom - $r.Top) * $RelY)

[void][Win32Click]::SetCursorPos($x, $y)
Start-Sleep -Milliseconds 200
[Win32Click]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)   # LEFTDOWN
Start-Sleep -Milliseconds 80
[Win32Click]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)   # LEFTUP

if ($Double) {
    Start-Sleep -Milliseconds 120
    [Win32Click]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 80
    [Win32Click]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
}

Write-Output ("已点击 ({0},{1}){2}" -f $x, $y, $(if ($Double) { " x2" } else { "" }))