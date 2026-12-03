@echo off
chcp 65001 >nul
bcdedit /store "D:\cework\winpe\winpe\build\iso\boot\bcd" /enum all > "D:\cework\winpe\winpe\build\bcd_bios.txt" 2>&1
bcdedit /store "D:\cework\winpe\winpe\build\iso\efi\microsoft\boot\bcd" /enum all > "D:\cework\winpe\winpe\build\bcd_uefi.txt" 2>&1
exit /b 0
