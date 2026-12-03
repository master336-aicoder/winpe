# -*- coding: utf-8 -*-
"""
第二轮 WinSxS 精简：只删"运行时不从这里加载"的内容。

三条规则：
  1. WinSxS 里的 icudtl.dat 组件备份（运行时用 Globalization\\ICU 那份）
  2. 非中文/英文的 .resources 语言资源目录（PE 只保留 zh-CN / en-US）
  3. imageres.dll 的组件备份（运行时从 System32 加载）
"""
import os
import shutil
import stat
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\build\root"
WINSXS = os.path.join(ROOT, "Windows", "WinSxS")

KEEP_LANGS = ("zh-cn", "en-us", "none")


def force_rm(path):
    if os.path.isdir(path):
        def onerr(func, target, exc):
            try:
                os.chmod(target, stat.S_IWRITE)
            except OSError:
                pass
            func(target)
        shutil.rmtree(path, onerror=onerr)
    else:
        try:
            os.chmod(path, stat.S_IWRITE)
        except OSError:
            pass
        os.remove(path)


def size_of(path):
    if os.path.isfile(path):
        return os.path.getsize(path)
    t = 0
    for b, _, fs in os.walk(path):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(b, f))
            except OSError:
                pass
    return t


def main():
    freed = 0
    detail = []

    # 规则 1 + 3：组件备份文件
    targets = {"icudtl.dat", "imageres.dll"}
    for base, _, files in os.walk(WINSXS):
        for f in files:
            if f in targets:
                p = os.path.join(base, f)
                s = size_of(p)
                force_rm(p)
                freed += s
                detail.append(("%.1f MB" % (s / 1048576.0), f, "组件备份"))

    # 规则 2：非中英语言资源目录
    removed_dirs = 0
    dir_freed = 0
    for name in os.listdir(WINSXS):
        p = os.path.join(WINSXS, name)
        if not os.path.isdir(p):
            continue
        if ".resources_" not in name:
            continue
        lang = name.split("_")[-2] if name.count("_") >= 2 else ""
        if lang.lower() in KEEP_LANGS:
            continue
        s = size_of(p)
        force_rm(p)
        removed_dirs += 1
        dir_freed += s

    print("组件备份: %d 项，释放 %.1f MB" % (len(detail), freed / 1048576.0))
    for size, name, why in detail:
        print("  %10s  %-20s %s" % (size, name, why))
    print("语言资源: 删除 %d 个目录，释放 %.1f MB" % (removed_dirs, dir_freed / 1048576.0))
    print("合计释放 %.1f MB" % ((freed + dir_freed) / 1048576.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())