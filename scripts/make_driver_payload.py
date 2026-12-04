# -*- coding: utf-8 -*-
"""生成驱动相关负载文件：内置工具菜单项 + 驱动目录说明。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEXPE = os.path.join(ROOT, "payload", "NexPE")

TOOL_DIR = os.path.join(NEXPE, "Tools", "00-内置工具", "08-驱动加载")
os.makedirs(TOOL_DIR, exist_ok=True)
tool_ini = (
    "Name=驱动加载\n"
    "Type=cmd\n"
    "Exec=X:\\NexPE\\loaddrv.cmd\n"
    "Args=\n"
    "Desc=重新扫描并加载网卡/存储/USB/蓝牙驱动\n"
)
io.open(os.path.join(TOOL_DIR, "tool.ini"), "w", encoding="gbk", newline="").write(
    tool_ini.replace("\n", "\r\n"))

DRV = os.path.join(NEXPE, "Drivers")
os.makedirs(DRV, exist_ok=True)
readme = """NexPE 驱动目录说明
========================================

一、目录结构
    Drivers\\<类别>\\<驱动包名>\\*.inf

    例：Drivers\\网卡\\rt640x64\\rt640x64.inf

    类别名可自定义，加载器按 *.inf 递归扫描，不看类别名。

二、加载时机
    1) PE 启动时自动加载：start.cmd 在进入启动台前调用 loaddrv.cmd /quiet
    2) 手动重新加载：启动台 → 00-内置工具 → 驱动加载
    3) 日志：X:\\NexPE\\drivers.log

三、如何追加自己的驱动
    把解压后的驱动包（含 .inf/.sys/.cat）整个目录复制到：
      U 盘\\NexPE\\Drivers\\<类别>\\<包名>\\

    U 盘形态的 NexPE 会扫描所有盘符的 \\NexPE\\Drivers，
    所以驱动不必打进 WIM，放 U 盘即可随时增删。

四、已集成驱动（从构建机导出的常用类别）
    网卡、存储控制器、USB 控制器、蓝牙，见 Drivers 下各子目录。

五、注意
    - 仅支持 WinPE 自带的 drvload 能识别的驱动（常规 .inf 驱动包）
    - 显卡驱动体积大且 PE 里意义有限，默认不集成
    - 需要签名驱动；测试签名驱动在正式 PE 下会被拒绝加载
"""
io.open(os.path.join(DRV, "README.txt"), "w", encoding="gbk", newline="").write(
    readme.replace("\n", "\r\n"))

print("[ok] tools.ini: %s" % TOOL_DIR)
print("[ok] README: %s" % DRV)