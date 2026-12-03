# -*- coding: utf-8 -*-
"""裁剪后的内核体检：核对启动必需的系统文件、驱动、注册表与字体。"""
import os
import shutil
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\build\root"

SYS32 = r"Windows\System32"

# 缺失即无法启动
FATAL = [
    r"Windows\System32\ntoskrnl.exe",
    r"Windows\System32\hal.dll",
    r"Windows\System32\smss.exe",
    r"Windows\System32\csrss.exe",
    r"Windows\System32\wininit.exe",
    r"Windows\System32\services.exe",
    r"Windows\System32\lsass.exe",
    r"Windows\System32\winlogon.exe",
    r"Windows\System32\winpeshl.exe",
    r"Windows\System32\cmd.exe",
    r"Windows\System32\conhost.exe",
    r"Windows\System32\wpeinit.exe",
    r"Windows\System32\kernel32.dll",
    r"Windows\System32\KernelBase.dll",
    r"Windows\System32\ntdll.dll",
    r"Windows\System32\advapi32.dll",
    r"Windows\System32\rpcrt4.dll",
    r"Windows\System32\user32.dll",
    r"Windows\System32\gdi32.dll",
    r"Windows\System32\gdi32full.dll",
    r"Windows\System32\msvcrt.dll",
    r"Windows\System32\ucrtbase.dll",
    r"Windows\System32\sechost.dll",
    r"Windows\System32\combase.dll",
    r"Windows\System32\ole32.dll",
    r"Windows\System32\config\SYSTEM",
    r"Windows\System32\config\SOFTWARE",
    r"Windows\System32\config\DEFAULT",
    r"Windows\System32\config\SAM",
    r"Windows\System32\config\SECURITY",
    r"Windows\System32\boot\winload.exe",
    r"Windows\System32\boot\winload.efi",
]

# 缺失会导致大量磁盘/设备不可见
FATAL_DRIVERS = [
    "disk.sys", "partmgr.sys", "volmgr.sys", "volsnap.sys", "mountmgr.sys",
    "ntfs.sys", "fastfat.sys", "cdfs.sys", "fltmgr.sys",
    "storahci.sys", "stornvme.sys", "storport.sys",
    "usbhub.sys", "usbstor.sys", "usbccgp.sys", "usbxhci.sys",
    "hidusb.sys", "hidclass.sys", "kbdclass.sys", "kbdhid.sys",
    "mouclass.sys", "mouhid.sys",
    "acpi.sys", "pci.sys", "wdf01000.sys", "wdfldr.sys",
    "tcpip.sys", "netio.sys", "ndis.sys",
]

# 影响功能但不阻断启动
WARN = [
    r"Windows\System32\shell32.dll",
    r"Windows\System32\shlwapi.dll",
    r"Windows\System32\bcrypt.dll",
    r"Windows\System32\crypt32.dll",
    r"Windows\System32\dbghelp.dll",
    r"Windows\System32\setupapi.dll",
    r"Windows\System32\cfgmgr32.dll",
    r"Windows\System32\drvinst.exe",
    r"Windows\System32\pnputil.exe",
    r"Windows\System32\diskpart.exe",
    r"Windows\System32\bcdedit.exe",
    r"Windows\System32\Dism.exe",
    r"Windows\System32\wimgapi.dll",
    r"Windows\Fonts\msyh.ttc",
    r"Windows\Fonts\simsun.ttc",
]


def check(rel_list, label):
    missing = [p for p in rel_list if not os.path.exists(os.path.join(ROOT, p))]
    print("[%s] %d 项，缺失 %d" % (label, len(rel_list), len(missing)))
    for p in missing:
        print("    MISSING  %s" % p)
    return missing


def main():
    missing_fatal = check(FATAL, "核心系统文件")
    missing_drv = check([os.path.join(SYS32, "drivers", d) for d in FATAL_DRIVERS], "启动必需驱动")
    missing_warn = check(WARN, "功能组件")

    total = 0
    for base, _, files in os.walk(ROOT):
        for f in files:
            p = os.path.join(base, f)
            try:
                total += os.path.getsize(p)
            except OSError:
                pass
    print("\n[体积] %.1f MB" % (total / 1048576.0))

    bad = len(missing_fatal) + len(missing_drv)
    if bad:
        print("\n结果: 失败，%d 项致命缺失" % bad)
        return 1
    print("\n结果: 通过（致命项 0 缺失，功能项 %d 项缺失）" % len(missing_warn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
