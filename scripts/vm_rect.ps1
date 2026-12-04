param([string]$TitleLike = "NexPE")
$code = @'
using System;
using System.Runtime.InteropServices;
public class W2 {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
Add-Type -TypeDefinition $code
[void][W2]::SetProcessDPIAware()
$procs = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*" }
foreach ($p in $procs) {
    $r = New-Object W2+RECT
    [void][W2]::GetWindowRect($p.MainWindowHandle, [ref]$r)
    $c = New-Object W2+RECT
    [void][W2]::GetClientRect($p.MainWindowHandle, [ref]$c)
    $o = New-Object W2+POINT
    $o.X = 0; $o.Y = 0
    [void][W2]::ClientToScreen($p.MainWindowHandle, [ref]$o)
    Write-Output ("{0} | pid={1} | title={2}" -f $p.ProcessName, $p.Id, $p.MainWindowTitle)
    Write-Output ("   window=({0},{1})-({2},{3})  client={4}x{5} @({6},{7})" -f $r.Left, $r.Top, $r.Right, $r.Bottom, ($c.Right - $c.Left), ($c.Bottom - $c.Top), $o.X, $o.Y)
}