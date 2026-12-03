# -*- coding: utf-8 -*-
"""
WinPE 内核裁剪：按规则删除与维护场景无关的组件。

规则分三类：
  dir   - 整目录删除
  file  - 单文件删除
  font  - 字体删除（位于 Windows\\Fonts）

每条规则都写明理由，便于审计（对应需求 FR-BLD-007 可追溯裁剪）。
"""
import json
import os
import shutil
import stat
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\build\root"

# (类型, 相对路径, 理由)
RULES = [
    # 组件存储与维护数据库：PE 不做组件安装，无 servicing 需求
    # 【重要】WinSxS 不可删：删后 PE 卡在启动徽标（实测，8 GB 内存也起不来）。
    # COMPONENTS 一并不动。
    ("dir", r"Windows\servicing", "CBS 服务端，PE 无此流程"),

    # PE 内部用不到的启动与恢复组件（启动链在 ISO 层，由 bootmgr 负责）
    ("dir", r"Windows\Boot", "PE 内的启动文件副本，启动由 ISO 引导层完成"),
    ("file", r"Windows\System32\bootux.dll", "启动动画"),
    ("file", r"Windows\System32\SRH.dll", "系统恢复"),
    ("file", r"Windows\System32\ResetEngine.dll", "重置此电脑"),
    ("file", r"Windows\System32\sysreset.exe", "重置此电脑"),
    ("file", r"Windows\System32\rstrui.exe", "系统还原界面"),
    ("file", r"Windows\System32\ReAgent.dll", "恢复代理"),

    # 语音与遥测
    ("dir", r"Windows\Speech", "语音合成，维护场景不用"),
    ("dir", r"Windows\System32\Speech", "语音组件"),
    ("dir", r"Windows\System32\DiagTrack", "遥测"),
    ("file", r"Windows\System32\diagtrack.dll", "遥测"),

    # WMI：wpeinit 初始化网络与 PnP 需要，保留
    # （曾试删除省 41 MB，导致 wpeinit 缺依赖，已回滚）

    # LA57 内核变体：标准固件不使用 5 级页表
    ("file", r"Windows\System32\ntkrla57.exe", "5 级页表内核变体"),

    # 脚本引擎：PE 维护工具基本不用 JScript/Chakra
    ("file", r"Windows\System32\Chakra.dll", "JScript 引擎"),
    ("file", r"Windows\System32\jscript9.dll", "JScript 引擎"),
    ("file", r"Windows\System32\jscript9Legacy.dll", "JScript 引擎"),
    ("file", r"Windows\System32\jscript9diag.dll", "JScript 诊断"),

    # 调试引擎（保留 dbghelp.dll，很多程序依赖它）
    ("file", r"Windows\System32\dbgeng.dll", "调试引擎"),
    ("file", r"Windows\System32\DbgModel.dll", "调试数据模型"),

    # 字体：只保留简体中文与等宽必需字体
    ("font", "mingliu.ttc", "繁体明体，简体场景不需要"),
    ("font", "seguiemj.ttf", "Emoji 字体"),
    ("font", "msyhl.ttc", "雅黑 Light 字重"),
    ("font", "seguisym.ttf", "符号字体"),
    ("font", "seguihis.ttf", "韩文字体"),
]


def force_delete(path):
    if os.path.isdir(path):
        def on_error(func, target, exc_info):
            os.chmod(target, stat.S_IWRITE)
            func(target)
        shutil.rmtree(path, onerror=on_error)
    elif os.path.isfile(path):
        os.chmod(path, stat.S_IWRITE)
        os.remove(path)


def dir_size(path):
    total = 0
    for base, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    return total


def main():
    before = dir_size(ROOT)
    removed = []
    missing = []

    for kind, rel, reason in RULES:
        if kind == "font":
            path = os.path.join(ROOT, "Windows", "Fonts", rel)
        else:
            path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            missing.append(rel)
            continue
        size = dir_size(path) if os.path.isdir(path) else os.path.getsize(path)
        force_delete(path)
        removed.append({"path": rel, "kind": kind, "mb": round(size / 1048576.0, 1),
                        "reason": reason})

    after = dir_size(ROOT)
    report = {
        "before_mb": round(before / 1048576.0, 1),
        "after_mb": round(after / 1048576.0, 1),
        "freed_mb": round((before - after) / 1048576.0, 1),
        "removed": removed,
        "missing": missing,
    }
    out = os.path.join(os.path.dirname(ROOT), "slim_report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("裁剪前: %.1f MB" % report["before_mb"])
    print("裁剪后: %.1f MB" % report["after_mb"])
    print("释放:   %.1f MB" % report["freed_mb"])
    print("生效规则: %d，未命中: %d" % (len(removed), len(missing)))
    for item in removed:
        if item["mb"] >= 1:
            print("  %8.1f MB  %s" % (item["mb"], item["path"]))
    if missing:
        print("未命中: %s" % ", ".join(missing))
    print("报告: %s" % out)


if __name__ == "__main__":
    main()
