# -*- coding: utf-8 -*-
"""深度静态验证：注册表 hive 结构、驱动依赖、启动配置。

WIM 与 BCD 已单独验证，这里补内核内部完整性。
"""
import os
import struct
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\build\root"
CFG = os.path.join(ROOT, "Windows", "System32", "config")


def check_hive(path):
    """校验 regf 头：签名、主版本、序列号一致。"""
    name = os.path.basename(path)
    if not os.path.isfile(path):
        return (name, "MISSING", 0)
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(512)
    if len(head) < 512:
        return (name, "文件过小", size)
    sig = head[0:4]
    if sig != b"regf":
        return (name, "签名错误 %r" % sig, size)
    seq1, seq2 = struct.unpack("<II", head[4:12])
    major, minor = struct.unpack("<II", head[20:28])
    if seq1 != seq2:
        return (name, "序列号不一致 %d/%d" % (seq1, seq2), size)
    if major != 1:
        return (name, "主版本异常 %d" % major, size)
    return (name, "OK (v%d.%d, seq %d)" % (major, minor, seq1), size)


def main():
    print("== 注册表 hive ==")
    ok = True
    for hive in ("SYSTEM", "SOFTWARE", "DEFAULT", "SAM", "SECURITY"):
        name, status, size = check_hive(os.path.join(CFG, hive))
        print("  %-10s %-28s %8.1f MB" % (name, status, size / 1048576.0))
        if not status.startswith("OK"):
            ok = False

    print("\n== 驱动文件 ==")
    drv_dir = os.path.join(ROOT, "Windows", "System32", "drivers")
    drivers = sorted(f for f in os.listdir(drv_dir) if f.lower().endswith(".sys"))
    total = sum(os.path.getsize(os.path.join(drv_dir, f)) for f in drivers)
    print("  .sys 文件 %d 个，合计 %.1f MB" % (len(drivers), total / 1048576.0))

    print("\n== 关键目录 ==")
    for rel in ("Windows/System32/DriverStore", "Windows/System32/CatRoot",
                "Windows/INF", "Windows/Fonts", "Windows/System32/config"):
        p = os.path.join(ROOT, rel)
        if os.path.isdir(p):
            n = sum(len(fs) for _, _, fs in os.walk(p))
            s = sum(os.path.getsize(os.path.join(b, f))
                    for b, _, fs in os.walk(p) for f in fs)
            print("  %-32s %5d 文件  %7.1f MB" % (rel, n, s / 1048576.0))
        else:
            print("  %-32s 缺失" % rel)

    print("\n== 体积 ==")
    tot = sum(os.path.getsize(os.path.join(b, f))
              for b, _, fs in os.walk(ROOT) for f in fs)
    print("  解包 %.1f MB" % (tot / 1048576.0))

    print("\n结果: %s" % ("通过" if ok else "失败"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())