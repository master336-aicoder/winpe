# -*- coding: utf-8 -*-
"""通过 VMware 内置 VNC 抓取帧缓冲，存为 PNG（无需 GUI 窗口、无需 PIL）。

用法: python vnc_shot.py <port> <out.png>
"""
import socket
import struct
import sys
import zlib


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise IOError("连接关闭")
        buf += chunk
    return buf


def write_png(path, width, height, rgb_rows):
    raw = b"".join(b"\x00" + row for row in rgb_rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    port = int(sys.argv[1])
    out = sys.argv[2]
    sock = socket.create_connection(("127.0.0.1", port), timeout=20)
    try:
        recv_exact(sock, 12)
        sock.sendall(b"RFB 003.008\n")
        n = recv_exact(sock, 1)[0]
        types = recv_exact(sock, n)
        if 1 not in types:
            raise SystemExit("服务端不支持 None 认证")
        sock.sendall(bytes([1]))
        if struct.unpack(">I", recv_exact(sock, 4))[0] != 0:
            raise SystemExit("认证失败")
        sock.sendall(bytes([1]))
        w, h = struct.unpack(">HH", recv_exact(sock, 4))
        recv_exact(sock, 16)
        recv_exact(sock, struct.unpack(">I", recv_exact(sock, 4))[0])

        # SetPixelFormat: 32bpp, depth 24, big-endian, true colour
        pf = struct.pack(">BBBBHHHBBBxxx", 32, 24, 0, 1, 255, 255, 255, 16, 8, 0)
        sock.sendall(b"\x00\x00\x00" + pf)
        # SetEncodings: raw only
        sock.sendall(struct.pack(">BxH", 2, 1) + struct.pack(">i", 0))
        sock.sendall(struct.pack(">BBHHHH", 3, 0, 0, 0, w, h))

        rows = [None] * h
        got = 0
        while got < h:
            msg = recv_exact(sock, 1)[0]
            if msg == 0:
                recv_exact(sock, 1)
                nrect = struct.unpack(">H", recv_exact(sock, 2))[0]
                for _ in range(nrect):
                    x, y, rw, rh = struct.unpack(">HHHH", recv_exact(sock, 8))
                    enc = struct.unpack(">i", recv_exact(sock, 4))[0]
                    if enc != 0:
                        raise SystemExit("不支持的编码 %d" % enc)
                    data = recv_exact(sock, rw * rh * 4)
                    for r in range(rh):
                        off = r * rw * 4
                        line = data[off:off + rw * 4]
                        # BGRA -> RGB
                        rgb = bytearray(rw * 3)
                        rgb[0::3] = line[2::4]
                        rgb[1::3] = line[1::4]
                        rgb[2::3] = line[0::4]
                        yy = y + r
                        if 0 <= yy < h:
                            rows[yy] = bytes(rgb)
                            got += 1
            elif msg == 1:  # SetColourMapEntries
                recv_exact(sock, 3)
                ncol = struct.unpack(">H", recv_exact(sock, 2))[0]
                recv_exact(sock, ncol * 6)
            elif msg == 2:  # Bell
                pass
            elif msg == 3:  # ServerCutText
                recv_exact(sock, 3)
                ln = struct.unpack(">I", recv_exact(sock, 4))[0]
                recv_exact(sock, ln)
            else:
                raise SystemExit("未知消息 %d" % msg)

        rows = [r if r else b"\x00" * (w * 3) for r in rows]
        write_png(out, w, h, rows)
        print("已保存: %s (%dx%d)" % (out, w, h))
    finally:
        sock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
