# -*- coding: utf-8 -*-
"""统计解包后的 WinPE 目录体积分布，为裁剪提供依据。"""
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\build\root"


def dir_size(path):
    total = 0
    for base, dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    return total


def mb(n):
    return n / 1024.0 / 1024.0


def main():
    total = dir_size(ROOT)
    print("总计: %.1f MB\n" % mb(total))

    entries = []
    for name in os.listdir(ROOT):
        p = os.path.join(ROOT, name)
        if os.path.isdir(p):
            entries.append((dir_size(p), name + "\\"))
        elif os.path.isfile(p):
            entries.append((os.path.getsize(p), name))
    entries.sort(reverse=True)

    print("== 顶层 ==")
    for size, name in entries:
        print("%9.1f MB  %5.1f%%  %s" % (mb(size), size * 100.0 / total, name))

    win = os.path.join(ROOT, "Windows")
    if os.path.isdir(win):
        sub = []
        for name in os.listdir(win):
            p = os.path.join(win, name)
            if os.path.isdir(p):
                sub.append((dir_size(p), name + "\\"))
            elif os.path.isfile(p):
                sub.append((os.path.getsize(p), name))
        sub.sort(reverse=True)
        print("\n== Windows 下 Top 15 ==")
        for size, name in sub[:15]:
            print("%9.1f MB  %s" % (mb(size), name))

    big = []
    for base, dirs, files in os.walk(ROOT):
        for f in files:
            p = os.path.join(base, f)
            try:
                s = os.path.getsize(p)
            except OSError:
                continue
            if s > 8 * 1024 * 1024:
                big.append((s, os.path.relpath(p, ROOT)))
    big.sort(reverse=True)
    print("\n== 大于 8 MB 的文件 Top 25 ==")
    for size, rel in big[:25]:
        print("%9.1f MB  %s" % (mb(size), rel))


if __name__ == "__main__":
    main()
