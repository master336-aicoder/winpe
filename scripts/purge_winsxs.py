# -*- coding: utf-8 -*-
"""
WinSxS 同名副本清理。

事实依据：WinPE 的 WinSxS 保存了 System32/Fonts 中文件的完整副本，
删掉 System32 里的文件而保留 WinSxS 副本时，WIM 体积几乎不变
（实测删 245 MB 仅减 7 MB）。因此裁剪必须"双删"：
System32 删一份，WinSxS 里的同名副本也要删。
"""
import os
import stat
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\build\root"
WINSXS = os.path.join(ROOT, "Windows", "WinSxS")

# 与 PE 维护场景无关、且已从 System32 删除的文件，其 WinSxS 副本一并清除
PURGE = {
    # 字体（已从 Fonts 删除）
    "mingliu.ttc": "繁体明体",
    "seguiemj.ttf": "Emoji",
    "msyhl.ttc": "雅黑 Light",
    "seguisym.ttf": "符号字体",
    "seguihis.ttf": "韩文字体",
    # 内核变体与启动装饰
    "ntkrla57.exe": "5 级页表内核变体",
    "bootux.dll": "启动动画",
    # 脚本/调试引擎
    "Chakra.dll": "JScript 引擎",
    "jscript9.dll": "JScript 引擎",
    "jscript9Legacy.dll": "JScript 引擎",
    "jscript9diag.dll": "JScript 诊断",
    "dbgeng.dll": "调试引擎",
    "DbgModel.dll": "调试数据模型",
    # 恢复与遥测
    "SRH.dll": "系统恢复",
    "ResetEngine.dll": "重置此电脑",
    "sysreset.exe": "重置此电脑",
    "rstrui.exe": "系统还原界面",
    "ReAgent.dll": "恢复代理",
    "diagtrack.dll": "遥测",
    # 语音合成数据
    "MSTTSLocEnUS.dat": "英文语音数据",
    "MSTTSLocZhCN.dat": "中文语音数据",
    "M2052HUI.APM": "中文语音模型",
    "M1033ZIR.APM": "英文语音模型",
    # 图标资源缓存（PE 无 explorer）
    "shell32.dll.mun": "shell 图标资源",
    "wininet.dll.mun": "WinINet 资源",
}


def force_remove(path):
    try:
        os.chmod(path, stat.S_IWRITE)
    except OSError:
        pass
    try:
        os.remove(path)
        return True
    except OSError:
        return False


def main():
    if not os.path.isdir(WINSXS):
        print("WinSxS 不存在: %s" % WINSXS)
        return 1

    hits = {}
    freed = 0
    scanned = 0

    for base, _, files in os.walk(WINSXS):
        for f in files:
            scanned += 1
            if f in PURGE:
                p = os.path.join(base, f)
                try:
                    size = os.path.getsize(p)
                except OSError:
                    continue
                if force_remove(p):
                    freed += size
                    hits[f] = hits.get(f, 0) + size

    print("扫描 %d 个文件，命中 %d 个文件名" % (scanned, len(hits)))
    print("释放 %.1f MB" % (freed / 1048576.0))
    for name, size in sorted(hits.items(), key=lambda x: -x[1]):
        if size >= 1048576:
            print("  %8.1f MB  %-24s %s" % (size / 1048576.0, name, PURGE.get(name, "")))
    return 0


if __name__ == "__main__":
    sys.exit(main())