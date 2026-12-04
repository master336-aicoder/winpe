# -*- coding: utf-8 -*-
"""从本机导出常用类别驱动，归档到 payload/NexPE/Drivers。

只用 pnputil（无需管理员）：先枚举已安装的第三方驱动包，再按设备类别筛选导出。
白名单类别针对 WinPE 常见缺驱动场景：网卡、存储控制器、USB、系统、蓝牙。
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "payload", "NexPE", "Drivers")
RAW = os.path.join(ROOT, "build", "drivers_raw")

# WinPE 里最常见的缺驱动场景（System 类多为厂商电源/检测驱动，体积大且通用性差，不收录）
WANT = {
    "Net": "网卡",
    "HDC": "存储控制器",
    "SCSIAdapter": "存储控制器",
    "USB": "USB 控制器",
    "Bluetooth": "蓝牙",
}

FIELD = re.compile(r"^(发布名称|原始名称|提供程序名称|类名|驱动程序版本)\s*:\s*(.*)$")


def enum_drivers():
    p = subprocess.run(["pnputil.exe", "/enum-drivers"], capture_output=True)
    text = (p.stdout or b"").decode("gbk", "replace")
    items = []
    cur = {}
    for line in text.splitlines():
        m = FIELD.match(line.strip())
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if key == "发布名称":
            if cur:
                items.append(cur)
            cur = {"oem": val}
        elif key == "原始名称":
            cur["inf"] = val
        elif key == "提供程序名称":
            cur["vendor"] = val
        elif key == "类名":
            cur["class"] = val
        elif key == "驱动程序版本":
            cur["ver"] = val
    if cur:
        items.append(cur)
    return items


def dir_size(path):
    total = 0
    for base, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="真正导出并归档")
    ap.add_argument("--limit-mb", type=int, default=400, help="归档总预算（MB）")
    args = ap.parse_args()

    items = enum_drivers()
    print("本机第三方驱动包: %d 个" % len(items))
    picked = [d for d in items if d.get("class") in WANT]
    print("命中常用类别: %d 个" % len(picked))

    stat = {}
    for d in picked:
        stat.setdefault(WANT[d["class"]], []).append(d)
    for cat, lst in sorted(stat.items()):
        print("  %-12s %3d 个" % (cat, len(lst)))
        for d in lst[:6]:
            print("      %-10s %-40s %s" % (d["oem"], d.get("inf", ""), d.get("vendor", "")))

    if not args.apply:
        print("\n[dry-run] 加 --apply 才真正导出")
        return

    if os.path.isdir(RAW):
        shutil.rmtree(RAW)
    os.makedirs(RAW, exist_ok=True)
    if os.path.isdir(DST):
        shutil.rmtree(DST)

    budget = args.limit_mb * 1024 * 1024
    used = 0
    ok = 0
    for d in picked:
        tmp = os.path.join(RAW, d["oem"])
        os.makedirs(tmp, exist_ok=True)
        p = subprocess.run(["pnputil.exe", "/export-driver", d["oem"], tmp],
                           capture_output=True)
        if p.returncode != 0:
            msg = (p.stderr or p.stdout or b"").decode("gbk", "replace").strip().splitlines()
            print("[warn] 导出失败 %s: %s" % (d["oem"], msg[2] if len(msg) > 2 else "?"))
            continue
        size = dir_size(tmp)
        if used + size > budget:
            print("[skip] 超出预算 %s (%.1f MB)" % (d["oem"], size / 1048576.0))
            shutil.rmtree(tmp, ignore_errors=True)
            continue
        used += size
        cat = WANT[d["class"]]
        name = (d.get("inf") or d["oem"]).replace(".inf", "")
        out = os.path.join(DST, cat, name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.move(tmp, out)
        ok += 1

    shutil.rmtree(RAW, ignore_errors=True)
    print("\n[done] 归档 %d 个驱动包, %.2f MB -> %s" % (ok, used / 1048576.0, DST))


if __name__ == "__main__":
    main()