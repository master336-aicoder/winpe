# -*- coding: utf-8 -*-
"""生成 NexPE 内置壁纸（轻量渐变 JPG，1280x720）。"""
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "payload", "NexPE", "Wallpapers")
os.makedirs(OUT, exist_ok=True)

PS = r'''
Add-Type -AssemblyName System.Drawing
$out = "OUTDIR"
$specs = @(
  @{ f="01-深蓝.jpg"; c1=@(10,26,58);   c2=@(32,92,150) },
  @{ f="02-石墨.jpg"; c1=@(28,30,34);   c2=@(72,78,88) },
  @{ f="03-松绿.jpg"; c1=@(12,42,36);   c2=@(30,110,92) }
)
foreach ($s in $specs) {
  $bmp = New-Object System.Drawing.Bitmap 1280,720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $rect = New-Object System.Drawing.Rectangle 0,0,1280,720
  $c1 = [System.Drawing.Color]::FromArgb($s.c1[0],$s.c1[1],$s.c1[2])
  $c2 = [System.Drawing.Color]::FromArgb($s.c2[0],$s.c2[1],$s.c2[2])
  $br = New-Object System.Drawing.Drawing2D.LinearGradientBrush $rect,$c1,$c2,45.0
  $g.FillRectangle($br,$rect)
  $br.Dispose()
  $g.Dispose()
  $enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
  $ps = New-Object System.Drawing.Imaging.EncoderParameters 1
  $ps.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 82L
  $p = Join-Path $out $s.f
  $bmp.Save($p, $enc, $ps)
  $bmp.Dispose()
  Write-Output ("  " + $s.f + " -> " + (Get-Item $p).Length + " 字节")
}
'''

script = PS.replace("OUTDIR", OUT)
tmp = os.path.join(os.environ.get("TEMP", ROOT), "nexpe_wp_gen.ps1")
open(tmp, "w", encoding="utf-8-sig").write(script)
subprocess.call(["powershell", "-ExecutionPolicy", "Bypass", "-File", tmp])
print("[ok] 壁纸目录: %s" % OUT)