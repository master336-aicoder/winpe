# 用 SendInput 归一化绝对坐标点击（绕开 SetCursorPos 的 DPI 缩放问题）
# 用法：-RelX 0.18 -RelY 0.48 -Double
param(
    [string]$TitleLike = "NexPE",
    [double]$RelX = 0.5,
    [double]$RelY = 0.5,
    [switch]$Double
)

$code = @'
using System;
using System.Runtime.InteropServices;
public class SI {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT {
        public int dx; public int dy; public uint mouseData; public uint dwFlags; public uint time; public IntPtr dwExtraInfo;
    }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT {
        public uint type; public MOUSEINPUT mi;
    }
    [DllImport("user32.dll")] public static extern uint SendInput(uint n, INPUT[] p, int cb);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(ref POINT p);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint f);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
}
'@
Add-Type -TypeDefinition $code

$proc = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*" } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WINDOW"; exit 1 }
$h = $proc.MainWindowHandle
[void][SI]::ShowWindow($h, 9)

$tidCur = [SI]::GetCurrentThreadId()
$tidMe = [SI]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
[void][SI]::AttachThreadInput($tidCur, $tidMe, $true)
[void][SI]::SetForegroundWindow($h)
[void][SI]::AttachThreadInput($tidCur, $tidMe, $false)
[void][SI]::SetWindowPos($h, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002)
Start-Sleep -Milliseconds 900

$c = New-Object SI+RECT
[void][SI]::GetClientRect($h, [ref]$c)
$o = New-Object SI+POINT
$o.X = 0; $o.Y = 0
[void][SI]::ClientToScreen($h, [ref]$o)
$w = $c.Right - $c.Left
$ht = $c.Bottom - $c.Top

$tx = $o.X + [int]($w * $RelX)
$ty = $o.Y + [int]($ht * $RelY)

# 本进程是 DPI unaware，拿到的都是逻辑坐标；换算成物理坐标再归一化
$scale = [SI]::GetDpiForWindow($h) / 96.0
if ($scale -lt 1) { $scale = 1 }
$px = [int]($tx * $scale)
$py = [int]($ty * $scale)

$vx = [SI]::GetSystemMetrics(76)
$vy = [SI]::GetSystemMetrics(77)
$vw = [SI]::GetSystemMetrics(78)
$vh = [SI]::GetSystemMetrics(79)
Write-Output ("虚拟屏 {0}x{1} @({2},{3})  客户区 {4}x{5} @({6},{7})  scale={8}" -f $vw, $vh, $vx, $vy, $w, $ht, $o.X, $o.Y, $scale)
Write-Output ("逻辑目标 ({0},{1})  物理目标 ({2},{3})" -f $tx, $ty, $px, $py)

$nx = [int](($px - $vx) * 65535 / ($vw - 1))
$ny = [int](($py - $vy) * 65535 / ($vh - 1))

$inp = New-Object 'SI+INPUT[]' 1
$inp[0].type = 0
$inp[0].mi.dx = $nx
$inp[0].mi.dy = $ny
$inp[0].mi.dwFlags = 0x0001 -bor 0x8000
[void][SI]::SendInput(1, $inp, [System.Runtime.InteropServices.Marshal]::SizeOf([type]('SI+INPUT')))
Start-Sleep -Milliseconds 300

$pt = New-Object SI+POINT
[void][SI]::GetCursorPos([ref]$pt)
Write-Output ("归一化 ({0},{1})  光标落点 ({2},{3})" -f $nx, $ny, $pt.X, $pt.Y)

function DoClick {
    $d = New-Object 'SI+INPUT[]' 2
    $d[0].type = 0; $d[0].mi.dwFlags = 0x0002
    $d[1].type = 0; $d[1].mi.dwFlags = 0x0004
    [void][SI]::SendInput(2, $d, [System.Runtime.InteropServices.Marshal]::SizeOf([type]('SI+INPUT')))
}
DoClick
if ($Double) { Start-Sleep -Milliseconds 120; DoClick }

[void][SI]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0001 -bor 0x0002)
Write-Output "点击完成"