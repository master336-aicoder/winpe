# -*- coding: utf-8 -*-
"""
正确解析 El Torito 引导目录，含 Windows ISO 使用的扩展条目结构。

结构：
  验证条目 32B (头ID=0x01, 平台ID 在 [1])
  默认引导条目 32B
  扩展条目 32B (0x44) + Section Entry 32B (0x91)  —— UEFI 用这套
    Section Entry: [0]=0x91, [4:8]=加载RBA(LE32), [8:12]=扇区数(LE32)
"""
import struct
import sys

ISO = sys.argv[1] if len(sys.argv) > 1 else r"D:\cework\winpe\winpe\dist\NexPE_M0_slim.iso"

PLATFORM = {0x00: "BIOS(x86)", 0x01: "PowerPC", 0x02: "Mac", 0xAA: "Mac", 0xEF: "UEFI"}


def main():
    with open(ISO, "rb") as f:
        br = None
        for i in range(16, 32):
            f.seek(i * 2048)
            sec = f.read(2048)
            if sec[0:1] == b"\x00" and sec[1:6] == b"CD001" and sec[6:7] == b"\x01":
                br = sec
                break
        if br is None:
            print("未找到 Boot Record")
            return 1

        cat_lba = struct.unpack("<I", br[0x47:0x4B])[0]
        print("引导目录 LBA = %d" % cat_lba)

        f.seek(cat_lba * 2048)
        cat = f.read(2048)

        val = cat[0:32]
        print("验证条目: 平台=%s 头ID=0x%02X 签名=%02X%02X"
              % (PLATFORM.get(val[1], "0x%02X" % val[1]), val[0], val[30], val[31]))

        results = []
        i = 1
        last_platform = val[1]
        while i * 32 + 32 <= len(cat):
            e = cat[i * 32:(i + 1) * 32]
            ind = e[0]
            if ind == 0:
                break
            if ind == 0x44:  # 扩展条目：携带平台 ID，后面紧跟 section entry
                last_platform = e[1]
                print("扩展条目: 平台=%s" % PLATFORM.get(e[1], "0x%02X" % e[1]))
                i += 1
                continue
            if ind == 0x91 or ind == 0x88:  # section entry 或普通引导条目
                if ind == 0x91:
                    lba = struct.unpack("<I", e[4:8])[0]
                    nsec = struct.unpack("<I", e[8:12])[0]
                    plat = last_platform
                else:
                    lba = struct.unpack("<I", e[8:12])[0]
                    nsec = struct.unpack("<H", e[6:8])[0]
                    plat = val[1]
                results.append((plat, lba, nsec))
                i += 1
                continue
            i += 1

        print("实际引导条目:")
        for plat, lba, nsec in results:
            size = nsec * 512
            f.seek(lba * 2048)
            head = f.read(512)
            is_fat = b"FAT" in head[3:11] or b"FAT" in head[54:62]
            print("  平台=%-9s LBA=%-6d 扇区=%-6d %8.1f KB  %s"
                  % (PLATFORM.get(plat, "0x%02X" % plat), lba, nsec,
                     size / 1024.0, "FAT 镜像" if is_fat else "首字节=%r" % head[0:2]))
            if is_fat and plat == 0xEF:
                # 在镜像内搜索 BOOTX64 目录项
                found = False
                for off in range(0, min(size, 1474560), 512):
                    f.seek(lba * 2048 + off)
                    blk = f.read(512)
                    if b"BOOTX64 EFI" in blk.upper():
                        found = True
                        print("      镜像内含 BOOTX64.EFI 目录项 @偏移 %d" % off)
                        break
                if not found:
                    print("      镜像内未找到 BOOTX64.EFI")
    return 0


if __name__ == "__main__":
    sys.exit(main())