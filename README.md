# NexPE

从零构建的双启动 WinPE 维护系统。产品定义与全部需求见 [doc/NexPE需求详细设计说明书.md](doc/NexPE需求详细设计说明书.md)。

## 当前阶段

M0 技术验证：跑通「官方镜像 → 最小 WinPE 内核 → UEFI + Legacy 双启动 ISO」的最小闭环。

## 目录

| 目录 | 用途 |
|---|---|
| doc/ | 需求与设计文档 |
| scripts/ | 构建脚本 |
| build/ | 构建中间产物（不入库） |
| dist/ | 发布产物（不入库） |
| tools/ | 本地工具链（不入库） |

## 构建依赖

| 依赖 | 版本 | 获取方式 |
|---|---|---|
| Python | 3.8+ | 系统安装 |
| wimlib | 1.14.4 | 放置于 `tools/wimlib/wimlib-imagex.exe` |
| oscdimg | 2.56 | 安装 Windows ADK 的 Deployment Tools |
| 源镜像 | 官方 Windows 安装 ISO | 用户自备，脚本默认读取 `%USERPROFILE%\Downloads` 下的 Win11 25H2 ISO |

## 快速开始

```powershell
$env:PYTHONIOENCODING = "utf-8"
python scripts\build_min_iso.py
```

自定义源镜像与输出名：

```powershell
python scripts\build_min_iso.py --iso "D:\iso\Win11.iso" --out NexPE_M0_min.iso
```

## 产物

`dist/NexPE_M0_min.iso`：UEFI 与 Legacy 双启动，启动后进入 WinPE 命令行。

## 构建约束

脚本按需求 FR-BLD-001/002/003/005/011 实现：外部命令必须校验返回码、一律参数数组调用、全程绝对路径、不依赖交互式提权。
