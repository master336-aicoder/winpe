# 激活 VMware 窗口并发送 Ctrl+G，让虚拟机抓取鼠标键盘输入
param([string]$TitleLike = "NexPE")

$proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*$TitleLike*" } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WINDOW"; exit 1 }

$w = New-Object -ComObject WScript.Shell
$ok = $w.AppActivate($proc.Id)
Start-Sleep -Milliseconds 800
$w.SendKeys("^g")
Start-Sleep -Milliseconds 800
Write-Output ("pid=" + $proc.Id + " AppActivate=" + $ok + " sent Ctrl+G")