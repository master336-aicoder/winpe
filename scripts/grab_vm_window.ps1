# 抓取 VMware Workstation 窗口画面（PrintWindow，不受遮挡影响）
param(
    [string]$Out = "D:\cework\winpe\winpe\build\vm\shot.png",
    [string]$TitleLike = "VMware"
)

Add-Type -AssemblyName System.Drawing

$code = @'
using System;
using System.Runtime.InteropServices;
public class Win32Grab {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")]
    public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
}
'@
Add-Type -TypeDefinition $code

$proc = Get-Process | Where-Object {
    $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*"
} | Select-Object -First 1

if (-not $proc) {
    Write-Output "NO_WINDOW"
    exit 1
}

Write-Output ("窗口: " + $proc.MainWindowTitle + "  pid=" + $proc.Id)

$h = $proc.MainWindowHandle
[void][Win32Grab]::ShowWindow($h, 9)     # SW_RESTORE
[void][Win32Grab]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 800

$r = New-Object Win32Grab+RECT
[void][Win32Grab]::GetWindowRect($h, [ref]$r)
$w = $r.Right - $r.Left
$hh = $r.Bottom - $r.Top
Write-Output ("窗口尺寸: {0}x{1}" -f $w, $hh)

if ($w -le 0 -or $hh -le 0) { Write-Output "BAD_RECT"; exit 1 }

$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[void][Win32Grab]::PrintWindow($h, $hdc, 2)   # PW_RENDERFULLCONTENT
$g.ReleaseHdc($hdc)
$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

if (Test-Path $Out) {
    Write-Output ("已保存: " + $Out + "  " + (Get-Item $Out).Length + " 字节")
}