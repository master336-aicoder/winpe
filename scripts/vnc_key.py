# -*- coding: utf-8 -*-
"""
通过 VMware 内置 VNC（RemoteDisplay.vnc）向虚拟机发送按键。
不需要 VMware Tools，也不需要窗口焦点。

用法:
  python vnc_key.py 5911 down enter
  python vnc_key.py 5911 --keys "down,down,enter"
"""
import socket
import struct
import sys
import time

KEYSYM = {
    "enter": 0xFF0D,
    "return": 0xFF0D,
    "down": 0xFF54,
    "up": 0xFF52,
    "left": 0xFF51,
    "right": 0xFF53,
    "esc": 0xFF1B,
    "tab": 0xFF09,
    "space": 0x0020,
    "f2": 0xFFBF,
}


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise IOError("连接被关闭")
        buf += chunk
    return buf


def main():
    port = int(sys.argv[1])
    args = sys.argv[2:]
    if args and args[0] == "--keys":
        names = [x.strip().lower() for x in args[1].split(",")]
    else:
        names = [x.strip().lower() for x in args]

    sock = socket.create_connection(("127.0.0.1", port), timeout=15)
    try:
        version = recv_exact(sock, 12).decode("ascii", "replace").strip()
        print("服务端版本: %s" % version)
        sock.sendall(b"RFB 003.008\n")

        n_types = recv_exact(sock, 1)[0]
        types = recv_exact(sock, n_types)
        print("安全类型: %s" % list(types))
        if 1 not in types:
            print("服务端不支持 None 认证")
            return 1
        sock.sendall(bytes([1]))
        result = struct.unpack(">I", recv_exact(sock, 4))[0]
        print("认证结果: %d" % result)
        if result != 0:
            return 1

        sock.sendall(bytes([1]))  # shared
        w, h = struct.unpack(">HH", recv_exact(sock, 4))
        pf = recv_exact(sock, 16)
        name_len = struct.unpack(">I", recv_exact(sock, 4))[0]
        name = recv_exact(sock, name_len).decode("ascii", "replace")
        print("桌面: %s (%dx%d)" % (name, w, h))

        for key in names:
            if key not in KEYSYM:
                print("跳过未知按键: %s" % key)
                continue
            ks = KEYSYM[key]
            press = struct.pack(">BBHI", 4, 1, 0, ks)
            release = struct.pack(">BBHI", 4, 0, 0, ks)
            sock.sendall(press)
            time.sleep(0.05)
            sock.sendall(release)
            print("已发送: %s (0x%04X)" % (key, ks))
            time.sleep(0.6)
    finally:
        sock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())