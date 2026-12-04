# 点击 VMware 虚拟机窗口客户区内的相对位置（真实鼠标事件）
# 用客户区坐标而非窗口矩形，避免标题栏/边框导致偏移
param(
    [string]$TitleLike = "NexPE",
    [double]$RelX = 0.5,
    [double]$RelY = 0.5,
    [switch]$Double
)

$code = @'
using System;
using System.Runtime.InteropServices;
public class Win32Click2 {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)]
    public struct POINT { public int X, Y; }
    [DllImport("user32.dll")]
    public static extern bool GetClientRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")]
    public static extern bool ClientToScreen(IntPtr hWnd, ref POINT lpPoint);
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")]
    public static extern bool SetCursorPos(int X, int Y);
    [DllImport("user32.dll")]
    public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
    [DllImport("user32.dll")]
    public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr lpdwProcessId);
    [DllImport("user32.dll")]
    public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
    [DllImport("user32.dll")]
    public static extern IntPtr GetWindowThreadProcessId2(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(ref POINT p);
    [DllImport("kernel32.dll")]
    public static extern uint GetCurrentThreadId();
}
'@
Add-Type -TypeDefinition $code
[void][Win32Click2]::SetProcessDPIAware()

$proc = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*" } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WINDOW"; exit 1 }

$h = $proc.MainWindowHandle
[void][Win32Click2]::ShowWindow($h, 9)

# Windows 会阻止后台进程抢占前台，先 AttachThreadInput 再 SetForegroundWindow
$fg = [Win32Click2]::GetForegroundWindow()
$tidFg = [Win32Click2]::GetWindowThreadProcessId($fg, [IntPtr]::Zero)
$tidMe = [Win32Click2]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
$tidCur = [Win32Click2]::GetCurrentThreadId()
[void][Win32Click2]::AttachThreadInput($tidCur, $tidMe, $true)
[void][Win32Click2]::SetForegroundWindow($h)
[void][Win32Click2]::AttachThreadInput($tidCur, $tidMe, $false)

# SetForegroundWindow 常被前台锁拒绕，再用 TOPMOST 强制置顶，保证鼠标事件落到本窗口
[void][Win32Click2]::SetWindowPos($h, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002 -bor 0x0040)
Start-Sleep -Milliseconds 900

$c = New-Object Win32Click2+RECT
[void][Win32Click2]::GetClientRect($h, [ref]$c)
$origin = New-Object Win32Click2+POINT
$origin.X = 0; $origin.Y = 0
[void][Win32Click2]::ClientToScreen($h, [ref]$origin)

$w = $c.Right - $c.Left
$hgt = $c.Bottom - $c.Top
$x = [int]($origin.X + $w * $RelX)
$y = [int]($origin.Y + $hgt * $RelY)

[void][Win32Click2]::SetCursorPos($x, $y)
Start-Sleep -Milliseconds 250
$pt = New-Object Win32Click2+POINT
[void][Win32Click2]::GetCursorPos([ref]$pt)
Write-Output ("光标实际位置: ({0},{1})  目标: ({2},{3})" -f $pt.X, $pt.Y, $x, $y)
[Win32Click2]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 80
[Win32Click2]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)

if ($Double) {
    Start-Sleep -Milliseconds 130
    [Win32Click2]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 80
    [Win32Click2]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
}

Write-Output ("客户区 {0}x{1} @({2},{3}) 点击绝对坐标 ({4},{5}){6}" -f $w, $hgt, $origin.X, $origin.Y, $x, $y, $(if ($Double) { " x2" } else { "" }))

# 操作完取消置顶，避免挡住其它窗口
[void][Win32Click2]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0001 -bor 0x0002)