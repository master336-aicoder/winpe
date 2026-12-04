# -*- coding: utf-8 -*-
"""把 WinXShell 精简复制到 NexPE payload，并补 GUI 依赖。

只取 x64 运行必需的文件，去掉 Docs / test / x86 变体，控制体积。
"""
import os
import shutil

SRC = r"C:\Users\Administrator\AppData\Local\Temp\peprd_20261204\wb2out\vendor\WinXShell\X_PF\WinXShell"
DST = r"D:\cework\winpe\winpe\payload\WinXShell"

# 顶层文件：x64 主程序 + 配置 + 壁纸 + stub
# 官方集成约定：配置文件必须叫 WinXShell.jcfg，exe 不带架构后缀
FILES = [
    "WinXShell_x64.exe",
    "WinXShellC_x64.exe",
    "wxsStub.dll",
    "WinXShell.zh-CN.cfg",
    "wallpaper.jpg",
    "WinXShell.lua",
]

# 目录：完整复制（脚本资源，体积小）
DIRS = ["wxsUI", "Libs"]


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    os.makedirs(DST, exist_ok=True)

    for f in FILES:
        s = os.path.join(SRC, f)
        if not os.path.isfile(s):
            print("  [skip] 缺失 %s" % f)
            continue
        shutil.copy2(s, os.path.join(DST, f))
        print("  %s (%.1f KB)" % (f, os.path.getsize(s) / 1024))

    for d in DIRS:
        s = os.path.join(SRC, d)
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(DST, d))
            print("  目录 %s" % d)

    # 去掉 x86 lua（PE 是 x64）、只留 x64 依赖
    x86 = os.path.join(DST, "Libs", "x86")
    if os.path.isdir(x86):
        shutil.rmtree(x86)
        print("  已删除 Libs\\x86")

    # 官方集成约定：按固定名改名，否则 WinXShell 内部定位资源会失败
    os.rename(os.path.join(DST, "WinXShell_x64.exe"), os.path.join(DST, "WinXShell.exe"))
    os.rename(os.path.join(DST, "WinXShellC_x64.exe"), os.path.join(DST, "WinXShellC.exe"))
    print("  已重命名 WinXShell.exe / WinXShellC.exe")

    # 配置文件名必须是 WinXShell.jcfg；同时把壁纸改成绝对路径（PE 里没有系统壁纸）
    cfg_src = os.path.join(DST, "WinXShell.zh-CN.cfg")
    cfg_dst = os.path.join(DST, "WinXShell.jcfg")
    with open(cfg_src, encoding="utf-8") as f:
        text = f.read()
    text = text.replace('"::WP": ""', '"::WP": "X:\\\\Program Files\\\\WinXShell\\\\wallpaper.jpg"')
    with open(cfg_dst, "w", encoding="utf-8") as f:
        f.write(text)
    os.remove(cfg_src)
    print("  WinXShell.jcfg 已生成（壁纸指向绝对路径）")

    total = 0
    count = 0
    for dirpath, _dirs, files in os.walk(DST):
        for f in files:
            total += os.path.getsize(os.path.join(dirpath, f))
            count += 1
    print("合计 %d 个文件 / %.2f MB" % (count, total / 1024 / 1024))


if __name__ == "__main__":
    main()