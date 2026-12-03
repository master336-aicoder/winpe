# -*- coding: utf-8 -*-
"""
在 QEMU 中无头启动 ISO 并抓取画面，用于验证双启动是否真的可用。

用法：
  python qemu_test.py --iso dist\\NexPE_M0_min.iso --mode bios --shots 60,150,240
"""
import argparse
import glob
import json
import os
import socket
import subprocess
import sys
import time

QEMU_CANDIDATES = [
    r"C:\Program Files\qemu\qemu-system-x86_64.exe",
    r"C:\Program Files (x86)\qemu\qemu-system-x86_64.exe",
]


def find_qemu():
    for p in QEMU_CANDIDATES:
        if os.path.isfile(p):
            return p
    for p in glob.glob(r"C:\Program Files\qemu\qemu-system-x86_64.exe"):
        return p
    raise SystemExit("[FAIL] 未找到 qemu-system-x86_64.exe")


def find_ovmf(qemu_dir):
    share = os.path.join(os.path.dirname(qemu_dir), "share")
    for name in ("edk2-x86_64-code.fd", "edk2-x86_64-code.fd.bz2"):
        p = os.path.join(share, name)
        if os.path.isfile(p):
            return p
    cands = glob.glob(os.path.join(share, "edk2-x86_64*.fd"))
    if cands:
        return cands[0]
    raise SystemExit("[FAIL] 未找到 UEFI 固件 edk2-x86_64-code.fd")


class Qmp:
    def __init__(self, port, timeout=30):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.f = self.sock.makefile("rwb")
        self._read_json()  # greeting
        self.cmd("qmp_capabilities")

    def _read_json(self):
        while True:
            line = self.f.readline()
            if not line:
                raise RuntimeError("QMP 连接断开")
            line = line.strip()
            if line:
                return json.loads(line)

    def cmd(self, name, **args):
        payload = {"execute": name}
        if args:
            payload["arguments"] = args
        self.f.write((json.dumps(payload) + "\n").encode())
        self.f.flush()
        while True:
            msg = self._read_json()
            if "return" in msg or "error" in msg:
                return msg

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def wait_port(port, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=1)
            s.close()
            return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True)
    ap.add_argument("--mode", choices=["bios", "uefi"], required=True)
    ap.add_argument("--shots", default="60,150,240")
    ap.add_argument("--mem", default="4096")
    ap.add_argument("--outdir", default=r"D:\cework\winpe\winpe\build\shots")
    args = ap.parse_args()

    iso = os.path.abspath(args.iso)
    if not os.path.isfile(iso):
        raise SystemExit("[FAIL] ISO 不存在: %s" % iso)
    os.makedirs(args.outdir, exist_ok=True)

    qemu = find_qemu()
    port = 45000 + (os.getpid() % 1000)
    cmd = [qemu, "-m", args.mem, "-cdrom", iso, "-boot", "d",
           "-display", "none", "-no-reboot", "-vga", "std",
           "-qmp", "tcp:127.0.0.1:%d,server,nowait" % port]
    if args.mode == "uefi":
        cmd += ["-bios", find_ovmf(qemu)]
        cmd += ["-machine", "q35"]
    print("[qemu] %s" % " ".join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not wait_port(port, 40):
        proc.kill()
        raise SystemExit("[FAIL] QMP 端口未就绪")

    shots = [int(s) for s in args.shots.split(",") if s.strip()]
    results = []
    try:
        q = Qmp(port)
        start = time.time()
        for i, sec in enumerate(shots):
            delay = sec - (time.time() - start)
            if delay > 0:
                time.sleep(delay)
            path = os.path.join(args.outdir, "%s_%03ds.ppm" % (args.mode, sec))
            msg = q.cmd("screendump", filename=path)
            ok = "return" in msg and os.path.isfile(path)
            results.append((sec, path, ok))
            print("[shot] %ds -> %s %s" % (sec, path, "OK" if ok else "FAIL"))
        q.cmd("quit")
        q.close()
    finally:
        time.sleep(2)
        if proc.poll() is None:
            proc.kill()

    for sec, path, ok in results:
        if not ok:
            raise SystemExit("[FAIL] 截图失败: %ds" % sec)
    print("[done] 截图目录: %s" % args.outdir)


if __name__ == "__main__":
    main()
