# -*- coding: utf-8 -*-
"""
NexPE M0：最小双启动 ISO 构建脚本。

输入：官方 Windows 安装镜像（ISO）
输出：dist/NexPE_M0_min.iso（UEFI + Legacy 双启动，进入 WinPE 命令行）

设计约束（对应需求 FR-BLD-001/002/003/005/011）：
- 每个外部命令校验返回码
- 一律参数数组调用，不拼字符串
- 全程绝对路径
- 不依赖任何需要交互确认的提权机制
"""
import argparse
import os
import shutil
import stat
import subprocess
import sys

ROOT = r"D:\cework\winpe\winpe"
TOOLS = os.path.join(ROOT, "tools")
BUILD = os.path.join(ROOT, "build")
DIST = os.path.join(ROOT, "dist")
WIMLIB = os.path.join(TOOLS, "wimlib", "wimlib-imagex.exe")
DEFAULT_SRC_ISO = r"C:\Users\Administrator\Downloads\Win11_25H2_Chinese_Simplified_x64.iso"
OSCDIMG_CANDIDATES = [
    r"C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit\Deployment Tools\amd64\Oscdimg\oscdimg.exe",
    r"C:\Program Files\Windows Kits\10\Assessment and Deployment Kit\Deployment Tools\amd64\Oscdimg\oscdimg.exe",
]


def run(cmd, what):
    """执行外部命令，失败即终止。cmd 必须是 list。"""
    assert isinstance(cmd, list), "命令必须使用参数数组"
    print("[run] %s" % what)
    p = subprocess.run(cmd, capture_output=True)
    out = (p.stdout or b"").decode("utf-8", "replace")
    err = (p.stderr or b"").decode("utf-8", "replace")
    if p.returncode != 0:
        print(out[-2000:])
        print(err[-2000:])
        raise SystemExit("[FAIL] %s 返回码 %d" % (what, p.returncode))
    return out


def ps(script, what):
    return run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], what)


def find_oscdimg():
    for path in OSCDIMG_CANDIDATES:
        if os.path.isfile(path):
            return path
    raise SystemExit("[FAIL] 未找到 oscdimg.exe，请先安装 Windows ADK 部署工具")


def mount_iso(iso_path):
    out = ps("$d = Mount-DiskImage -ImagePath '%s' -PassThru; "
             "($d | Get-Volume).DriveLetter" % iso_path, "挂载源镜像")
    letter = out.splitlines()[-1].strip() if out else ""
    if not letter:
        raise SystemExit("[FAIL] 无法获取源镜像盘符")
    return letter + ":\\"


def unmount_iso(iso_path):
    ps("Dismount-DiskImage -ImagePath '%s'" % iso_path, "卸载源镜像")


def force_rmtree(path):
    """删除目录，自动清掉只读属性（源镜像复制的文件带只读位）。"""
    def on_error(func, target, exc_info):
        os.chmod(target, stat.S_IWRITE)
        func(target)
    shutil.rmtree(path, onerror=on_error)


def copy_tree(src, dst):
    if not os.path.isdir(src):
        raise SystemExit("[FAIL] 源目录不存在: %s" % src)
    shutil.copytree(src, dst, dirs_exist_ok=True)


def run_stdin(cmd, what, stdin_text):
    """执行外部命令，通过 stdin 传入命令列表（wimlib update 只接受一个 --command）。"""
    assert isinstance(cmd, list), "命令必须使用参数数组"
    print("[run] %s" % what)
    p = subprocess.run(cmd, input=stdin_text.encode("utf-8"), capture_output=True)
    out = (p.stdout or b"").decode("utf-8", "replace")
    err = (p.stderr or b"").decode("utf-8", "replace")
    if p.returncode != 0:
        print(out[-2000:])
        print(err[-2000:])
        raise SystemExit("[FAIL] %s 返回码 %d" % (what, p.returncode))
    return out


def inject_payload(kernel_path, selftest=False, run_app=None):
    """把图形 shell 负载注入 WIM。

    注入内容：
      1. X:\\NexPE            —— 内置工具清单、备用启动台、README、外置扫描脚本
      2. X:\\Program Files\\WinXShell —— 原生 Windows 风格外壳（桌面/任务栏/开始菜单）
      3. 桌面快捷方式       —— 同时写入 Default 用户与 SYSTEM 账户桌面，防 CSIDL 取错
      4. System32\\comctl32.dll —— 通用控件库（原版 WinPE 只在 WinSxS 里有副本）
      5. winpeshl.ini        —— 启动入口：wpeinit 初始化后直接拉起图形 shell，不闪 DOS 窗口

    winpeshl.ini 是 WinPE 的启动入口：没有它时 winpeshl 执行 startnet.cmd（只有 cmd），
    有它时按 [LaunchApps] 依次拉起。
    """
    payload = os.path.join(ROOT, "payload", "NexPE")
    if not os.path.isdir(payload):
        raise SystemExit("[FAIL] 缺少启动台负载: %s（先跑 scripts\\make_payload.py）" % payload)

    desktop = os.path.join(ROOT, "payload", "Desktop")
    winx = os.path.join(ROOT, "payload", "WinXShell")
    winx_exe = os.path.join(winx, "WinXShell.exe")
    comctl = os.path.join(BUILD, "gui", "comctl32.dll")

    out = os.path.join(BUILD, "Kernel.payload.wim")
    if os.path.exists(out):
        os.chmod(out, stat.S_IWRITE)
        os.remove(out)
    shutil.copy2(kernel_path, out)
    os.chmod(out, stat.S_IWRITE)

    ini = os.path.join(BUILD, "winpeshl.ini")
    lines = ["[LaunchApps]"]
    # -wait：wpeinit 初始化网络与 PnP 完成后，再启动图形外壳
    lines.append("%SYSTEMROOT%\\System32\\wpeinit.exe, -wait")
    if selftest:
        # 仅验证用：先跑工具自检（窗口停留数十秒供截屏），再拉图形外壳
        lines.append("%SYSTEMROOT%\\System32\\cmd.exe, /c X:\\NexPE\\selftest.cmd")
    if os.path.isfile(winx_exe) and not selftest:
        # 图形模式也要先跑驱动与工具扫描，读表/开始菜单才会自动就绪
        lines.append('"X:\\Windows\\System32\\cmd.exe", /c X:\\NexPE\\loaddrv.cmd /quiet')
        lines.append('"X:\\Windows\\System32\\cmd.exe", /c X:\\NexPE\\scan.cmd')
        # -regist -noaction：先注册 App Paths，WinXShell 内部调用自身命令依赖它
        lines.append('"X:\\Program Files\\WinXShell\\WinXShell.exe", -regist -noaction')
        # -shell 必顶：不带该参数 WinXShell 不会接管桌面，表现为黑屏
        lines.append('"X:\\Program Files\\WinXShell\\WinXShell.exe", -shell')
        if selftest:
            print("[patch] 自检模式：启动时先显示工具自检结果")
    else:
        if selftest:
            pass
        else:
            print("[warn] 未找到 WinXShell，回退文本启动台")
            lines.append("%SYSTEMROOT%\\System32\\cmd.exe, /k X:\\NexPE\\start.cmd")

    if run_app:
        print("[patch] 启动后直接拉起工具: %s" % run_app)
        lines.append('"X:\\NexPE\\Tools\\%s"' % run_app)
    with open(ini, "w", encoding="gbk", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")

    cmds = ["add \"%s\" /NexPE" % payload]
    cmds.append("add \"%s\" /Windows/System32/winpeshl.ini" % ini)
    if os.path.isdir(winx):
        cmds.append("add \"%s\" \"/Program Files/WinXShell\"" % winx)
    if os.path.isdir(desktop):
        cmds.append("add \"%s\" /Users/Default/Desktop" % desktop)
        cmds.append("add \"%s\" /Windows/System32/config/systemprofile/Desktop" % desktop)
    if os.path.isfile(comctl):
        cmds.append("add \"%s\" /Windows/System32/comctl32.dll" % comctl)
    else:
        print("[warn] 缺少 comctl32.dll，图形界面可能异常")

    print("[info] 注入 %d 项到 WIM" % len(cmds))
    run_stdin([WIMLIB, "update", out, "1"], "注入图形外壳到 WIM", "\n".join(cmds) + "\n")
    return out


def build(iso_path, out_name, compress, kernel_path=None, selftest=False, run_app=None):
    if not os.path.isfile(iso_path):
        raise SystemExit("[FAIL] 源镜像不存在: %s" % iso_path)
    if not os.path.isfile(WIMLIB):
        raise SystemExit("[FAIL] 未找到 wimlib: %s" % WIMLIB)
    oscdimg = find_oscdimg()

    iso_root = os.path.join(BUILD, "iso")
    if os.path.isdir(iso_root):
        force_rmtree(iso_root)
    os.makedirs(iso_root)
    os.makedirs(DIST, exist_ok=True)

    src_drive = mount_iso(iso_path)
    try:
        src_boot_wim = os.path.join(src_drive, "sources", "boot.wim")
        if not os.path.isfile(src_boot_wim):
            raise SystemExit("[FAIL] 源镜像缺少 sources\\boot.wim")

        # 1) 得到 WinPE 内核：优先用已裁剪的内核，否则从源镜像导出
        # --boot 必须加：否则 WIM 无可引导标记，bootmgr 会拒绝加载
        kernel = os.path.join(BUILD, "Kernel.wim")
        if kernel_path:
            if not os.path.isfile(kernel_path):
                raise SystemExit("[FAIL] 指定内核不存在: %s" % kernel_path)
            print("[skip] 使用已裁剪内核: %s" % kernel_path)
            kernel = kernel_path
        else:
            if os.path.isfile(kernel):
                os.chmod(kernel, stat.S_IWRITE)
                os.remove(kernel)
            run([WIMLIB, "export", src_boot_wim, "1", kernel,
                 "--compress=%s" % compress, "--boot", "--check"], "导出 WinPE 内核")

        # 2) 铺设 ISO 目录：引导文件 + 内核
        for rel in ("bootmgr", "boot", "efi"):
            src = os.path.join(src_drive, rel)
            dst = os.path.join(iso_root, rel)
            if os.path.isdir(src):
                copy_tree(src, dst)
            elif os.path.isfile(src):
                shutil.copy2(src, dst)

        sources = os.path.join(iso_root, "sources")
        os.makedirs(sources, exist_ok=True)

        # 2.5) 注入启动台（启动菜单 + 内置工具），再把最终内核放进 sources
        kernel = inject_payload(kernel, selftest, run_app)
        shutil.copy2(kernel, os.path.join(sources, "boot.wim"))

        # 外置示例目录（首重示例 + 说明），用户拿到 ISO 就知道怎么加工具
        ext = os.path.join(ROOT, "payload", "NexPE_ext")
        if os.path.isdir(ext):
            copy_tree(ext, os.path.join(iso_root, "NexPE"))
            print("[patch] 已放入外置工具示例目录 \\NexPE\\Tools")
        else:
            print("[warn] 未找到外置示例目录，跳过")

        # 3) 打包双启动 ISO
        # 免按键引导需要两处都改，缺一不可：
        #   BIOS 分支：删除 boot\bootfix.bin（bootmgr 读它决定是否提示按任意键）
        #   UEFI 分支：改用 efisys_noprompt.bin（cdboot.efi 的非提示版本）
        # 只改 bootfix.bin 时 BIOS 免按键，但 UEFI 仍由 efisys.bin 内的 cdboot.efi
        # 弹出 "Press any key to boot from CD or DVD"，无人按键即回落 Boot Manager。
        etfsboot = os.path.join(iso_root, "boot", "etfsboot.com")
        efisys_dir = os.path.join(iso_root, "efi", "microsoft", "boot")
        efisys = os.path.join(efisys_dir, "efisys_noprompt.bin")
        if not os.path.isfile(efisys):
            efisys = os.path.join(efisys_dir, "efisys.bin")
            print("[warn] 未找到 efisys_noprompt.bin，回退 efisys.bin（UEFI 将提示按键）")
        else:
            print("[patch] UEFI 使用 efisys_noprompt.bin，免按键引导")
        for f in (etfsboot, efisys):
            if not os.path.isfile(f):
                raise SystemExit("[FAIL] 缺少引导文件: %s" % f)

        # 移除 bootfix.bin：它会让光盘引导前弹出 "Press any key to boot from CD or DVD"，
        # 无键盘或无输入通道的自动化验证环境下会直接回退到 Boot Manager。
        bootfix = os.path.join(iso_root, "boot", "bootfix.bin")
        if os.path.isfile(bootfix):
            os.chmod(bootfix, 0o666)
            os.remove(bootfix)
            print("[patch] 已移除 bootfix.bin，BIOS 分支免按键引导")

        out_iso = os.path.join(DIST, out_name)
        run([oscdimg, "-m", "-o", "-u1", "-udfver102", "-h",
             "-bootdata:2#p0,e,b%s#pEF,e,b%s" % (etfsboot, efisys),
             "-lNexPE_M0", iso_root, out_iso], "打包 ISO")
    finally:
        unmount_iso(iso_path)

    return os.path.join(DIST, out_name)


def verify(iso_path):
    size = os.path.getsize(iso_path)
    with open(iso_path, "rb") as f:
        f.seek(32768)
        pvd = f.read(8)
        f.seek(34816)
        br = f.read(64)
    ok_pvd = pvd[0] == 1 and pvd[1:6] == b"CD001"
    ok_el = br[0] == 0 and b"EL TORITO SPECIFICATION" in br
    print("[verify] 体积: %.2f MB" % (size / 1024 / 1024))
    print("[verify] 主卷描述符: %s" % ("OK" if ok_pvd else "FAIL"))
    print("[verify] El Torito 引导记录: %s" % ("OK" if ok_el else "FAIL"))
    return ok_pvd and ok_el


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", default=DEFAULT_SRC_ISO)
    ap.add_argument("--out", default="NexPE_M0_min.iso")
    ap.add_argument("--compress", default="LZX", choices=["LZX", "XPRESS", "LZMS", "none"])
    ap.add_argument("--kernel", default=None, help="使用已存在的内核 WIM，跳过导出")
    ap.add_argument("--selftest", action="store_true", help="启动时自动跑工具自检（仅验证用）")
    ap.add_argument("--run", default=None, help="启动后直接拉起指定工具（相对 Tools 的路径）")
    args = ap.parse_args()

    result = build(args.iso, args.out, args.compress, args.kernel, args.selftest, args.run)
    if not verify(result):
        raise SystemExit("[FAIL] ISO 校验未通过")
    print("[done] %s" % result)


if __name__ == "__main__":
    main()
