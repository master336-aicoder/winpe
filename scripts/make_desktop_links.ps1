# 生成 NexPE 图形桌面快捷方式（.lnk）
# 目标路径写的是 PE 内部路径 X:\...，只在 PE 里有效，宿主机不需要解析。
$ErrorActionPreference = "Stop"

$out = "D:\cework\winpe\winpe\payload\Desktop"
New-Item -ItemType Directory -Force -Path $out | Out-Null
Get-ChildItem $out -Filter *.lnk -ErrorAction SilentlyContinue | Remove-Item -Force

$sh = New-Object -ComObject WScript.Shell

# 名称 / 目标 / 参数 / 图标 / 说明
$items = @(
    @{ n = "命令提示符";   t = "X:\Windows\System32\cmd.exe";       a = "";                                  i = "X:\Windows\System32\cmd.exe,0";        d = "打开命令行窗口" },
    @{ n = "分区管理";     t = "X:\Windows\System32\cmd.exe";       a = "/k diskpart";                        i = "X:\Windows\System32\diskpart.exe,0";   d = "diskpart 分区工具" },
    @{ n = "镜像部署";     t = "X:\Windows\System32\cmd.exe";       a = "/k dism /?";                         i = "X:\Windows\System32\imageres.dll,3";   d = "WIM 镜像应用与捕获" },
    @{ n = "引导修复";     t = "X:\Windows\System32\cmd.exe";       a = "/k bcdboot /?";                      i = "X:\Windows\System32\imageres.dll,21";  d = "重建 UEFI/BIOS 引导文件" },
    @{ n = "磁盘检查";     t = "X:\Windows\System32\cmd.exe";       a = "/k chkdsk /?";                       i = "X:\Windows\System32\imageres.dll,137"; d = "检查并修复磁盘错误" },
    @{ n = "任务管理器";   t = "X:\Windows\System32\taskmgr.exe";   a = "";                                   i = "X:\Windows\System32\taskmgr.exe,0";    d = "查看进程与性能" },
    @{ n = "记事本";       t = "X:\Windows\System32\notepad.exe";   a = "";                                   i = "X:\Windows\System32\notepad.exe,0";    d = "查看与编辑文本文件" },
    @{ n = "使用说明";     t = "X:\Windows\System32\notepad.exe";   a = "X:\NexPE\README.txt";                i = "X:\Windows\System32\imageres.dll,23";  d = "外置工具目录规范" },
    @{ n = "工具控制台";   t = "X:\Windows\System32\cmd.exe";       a = "/k X:\NexPE\start.cmd";              i = "X:\Windows\System32\cmd.exe,0";        d = "文本版启动台（备用）" },
    @{ n = "扫描外置工具"; t = "X:\Windows\System32\wscript.exe"; a = "X:\NexPE\rescan.vbs";               i = "X:\Windows\System32\imageres.dll,2";   d = "扫描各盘 \NexPE\Tools 目录并生成桌面图标" },
    @{ n = "工具目录";     t = "X:\NexPE\Tools";                   a = "";                                   i = "X:\Windows\System32\imageres.dll,3";   d = "浏览内置与外置工具目录" },
    @{ n = "更换壁纸";     t = "X:\Windows\System32\cmd.exe";       a = "/c X:\NexPE\wallpaper.cmd";        i = "X:\Windows\System32\imageres.dll,60";  d = "切换到下一张壁纸（支持 U 盘外置壁纸）" },
    @{ n = "屏幕分辨率";   t = "X:\Program Files\WinXShell\WinXShell.exe"; a = "-code `"wxsUI('UI_Resolution')`""; i = "X:\Windows\System32\imageres.dll,84";  d = "调整屏幕分辨率与刷新率" },
    @{ n = "系统设置";     t = "X:\Program Files\WinXShell\WinXShell.exe"; a = "-code `"wxsUI('UI_Settings')`"";   i = "X:\Windows\System32\imageres.dll,114"; d = "主题、壁纸与系统选项" }
)

foreach ($it in $items) {
    $p = Join-Path $out ($it.n + ".lnk")
    $lnk = $sh.CreateShortcut($p)
    $lnk.TargetPath = $it.t
    $lnk.Arguments = $it.a
    $lnk.IconLocation = $it.i
    $lnk.Description = $it.d
    $lnk.WorkingDirectory = "X:\NexPE"
    $lnk.Save()
    Write-Output ("  " + $it.n + ".lnk")
}

Write-Output ("共生成 " + (Get-ChildItem $out -Filter *.lnk).Count + " 个快捷方式")