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
    "backslash": 0x005C,
    "colon": "SHIFT+;"
}


def to_keysym(name):
    """支持命名键、单字符、0xNNNN 十六进制；":" 等需 Shift 的组合返回元组。"""
    if name in KEYSYM:
        v = KEYSYM[name]
        if isinstance(v, str) and v.startswith("SHIFT+"):
            return (0xFFE1, ord(v.split("+", 1)[1]))
        return v
    if name == ":":
        return (0xFFE1, 0x003B)
    if len(name) == 1:
        return ord(name)
    if name.startswith("0x"):
        return int(name, 16)
    return None


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise IOError("连接被关闭")
        buf += chunk
    return buf


def text_to_keysyms(text):
    """把任意 ASCII 字符串转成 (keysym, need_shift) 序列。"""
    shift_map = {
        ":": 0x3B, "\"": 0x27, "<": 0x2C, ">": 0x2E, "?": 0x2F,
        "{": 0x5B, "}": 0x5D, "|": 0x5C, "+": 0x3D, "_": 0x2D,
        "!": 0x31, "@": 0x32, "#": 0x33, "$": 0x34, "%": 0x35,
        "^": 0x36, "&": 0x37, "*": 0x38, "(": 0x39, ")": 0x30,
        "~": 0x60,
    }
    out = []
    for ch in text:
        if ch in shift_map:
            out.append((shift_map[ch], True))
        elif ch.isupper():
            out.append((ord(ch.lower()), True))
        else:
            out.append((ord(ch), False))
    return out


def send_key(sock, ks, shift=False):
    if shift:
        sock.sendall(struct.pack(">BBHI", 4, 1, 0, 0xFFE1))
        sock.sendall(struct.pack(">BBHI", 4, 1, 0, ks))
        time.sleep(0.02)
        sock.sendall(struct.pack(">BBHI", 4, 0, 0, ks))
        sock.sendall(struct.pack(">BBHI", 4, 0, 0, 0xFFE1))
    else:
        sock.sendall(struct.pack(">BBHI", 4, 1, 0, ks))
        time.sleep(0.02)
        sock.sendall(struct.pack(">BBHI", 4, 0, 0, ks))


def main():
    port = int(sys.argv[1])
    args = sys.argv[2:]
    if args and args[0] == "--keys":
        names = [x.strip().lower() for x in args[1].split(",")]
    elif args and args[0] == "--text":
        names = ["--text"]
    else:
        names = [x.strip().lower() for x in args]

    sock = socket.create_connection(("127.0.0.1", port), timeout=15)
    try:
        if names and names[0] == "--text":
            pass
        spam = 0
        interval = 0.5
        if "--spam" in names:
            ix = names.index("--spam")
            spam = int(names[ix + 1])
            names = names[:ix] + names[ix + 2:]
        if "--interval" in names:
            ix = names.index("--interval")
            interval = float(names[ix + 1])
            names = names[:ix] + names[ix + 2:]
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

        if names and names[0] == "--text":
            raw = " ".join(args[1:])
            print("输入文本: %s" % raw)
            for ks, sh in text_to_keysyms(raw):
                send_key(sock, ks, sh)
                time.sleep(0.05)
            send_key(sock, 0xFF0D)
            print("已发送回车")
            return 0

        for key in names:
            ks = to_keysym(key)
            if ks is None:
                print("跳过未知按键: %s" % key)
                continue
            if isinstance(ks, tuple):
                mod, base = ks
                sock.sendall(struct.pack(">BBHI", 4, 1, 0, mod))
                sock.sendall(struct.pack(">BBHI", 4, 1, 0, base))
                time.sleep(0.05)
                sock.sendall(struct.pack(">BBHI", 4, 0, 0, base))
                sock.sendall(struct.pack(">BBHI", 4, 0, 0, mod))
                print("已发送: %s (Shift+0x%04X)" % (key, base))
                time.sleep(0.6)
                continue
            press = struct.pack(">BBHI", 4, 1, 0, ks)
            release = struct.pack(">BBHI", 4, 0, 0, ks)
            sock.sendall(press)
            time.sleep(0.05)
            sock.sendall(release)
            print("已发送: %s (0x%04X)" % (key, ks))
            time.sleep(0.6)

        if spam > 0:
            key = names[0] if names else "space"
            ks = to_keysym(key) or 0x0020
            press = struct.pack(">BBHI", 4, 1, 0, ks)
            release = struct.pack(">BBHI", 4, 0, 0, ks)
            for i in range(spam):
                sock.sendall(press)
                sock.sendall(release)
                time.sleep(interval)
                if (i + 1) % 10 == 0:
                    print("  已连发 %d 次" % (i + 1))
            print("连发完成: %d 次 %s，间隔 %.2fs" % (spam, key, interval))
    finally:
        sock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())