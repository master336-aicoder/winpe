# 向 VMware 虚拟机窗口发送真实键盘事件
# 用法：-Keys "win" / "esc" / "enter" / "tab" / "text:abc"
param(
    [string]$TitleLike = "NexPE",
    [string]$Keys = "win"
)

$code = @'
using System;
using System.Runtime.InteropServices;
public class Win32Key {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr lpdwProcessId);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@
Add-Type -TypeDefinition $code

$proc = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like "*$TitleLike*" } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WINDOW"; exit 1 }

$h = $proc.MainWindowHandle
[void][Win32Key]::ShowWindow($h, 9)
$tidCur = [Win32Key]::GetCurrentThreadId()
$tidMe = [Win32Key]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
[void][Win32Key]::AttachThreadInput($tidCur, $tidMe, $true)
[void][Win32Key]::SetForegroundWindow($h)
[void][Win32Key]::AttachThreadInput($tidCur, $tidMe, $false)
Start-Sleep -Milliseconds 900

$VK = @{ win = 0x5B; esc = 0x1B; enter = 0x0D; tab = 0x09; ctrl = 0x11; alt = 0x12; apps = 0x5D }

if ($Keys -like "text:*") {
    $txt = $Keys.Substring(5)
    foreach ($ch in $txt.ToCharArray()) {
        $vk = [byte][char]([string]$ch).ToUpper()
        [Win32Key]::keybd_event($vk, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 30
        [Win32Key]::keybd_event($vk, 0, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 30
    }
    Write-Output ("已输入文本: " + $txt)
} else {
    # 支持组合键：-Keys "alt+tab"，顺序按下、逆序释放
    $parts = $Keys.Split("+")
    $codes = @()
    foreach ($p in $parts) {
        $v = $VK[$p]
        if (-not $v) {
            if ($p.Length -eq 1) {
                $v = [byte][char]$p.ToUpper()
            } else {
                Write-Output ("未知键: " + $p); exit 1
            }
        }
        $codes += [byte]$v
    }
    foreach ($c in $codes) {
        [Win32Key]::keybd_event($c, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 80
    }
    Start-Sleep -Milliseconds 120
    for ($i = $codes.Count - 1; $i -ge 0; $i--) {
        [Win32Key]::keybd_event($codes[$i], 0, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 80
    }
    Write-Output ("已发送按键: " + $Keys)
}