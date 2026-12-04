NexPE 工具目录说明
==================

一、目录位置
  内置工具：X:\NexPE\Tools\           （打包在 boot.wim 里，随 ISO 分发）
  外置工具：任意盘符下的 \NexPE\Tools\ （U 盘、移动硬盘、本地盘都行）

  启动台会把所有盘符的 \NexPE\Tools\ 扫描一遍，每个子目录算一个工具。
  外置目录改完不用重新打包 ISO，按 R 重新扫描即可。

二、一个工具 = 一个目录 + 一个 tool.ini
  例：U:\NexPE\Tools\diskgenius\
        tool.ini
        DiskGenius.exe
        其它 dll ...

三、tool.ini 字段
  Name=分区助手                  显示在菜单里的名字（必填）
  Type=exe                       类型：exe / cmd / wim（默认 exe）
  Exec=PartAssist.exe            要运行的程序（必填）
  Args=                          命令行参数（可空）
  Desc=图形化分区与数据恢复       菜单里显示的一句话说明（可空）

四、三种 Type 的含义
  exe  在工具目录下直接启动 Exec。
  cmd  开一个命令行窗口，在里面执行 Exec Args（适合带参数的 dism、bcdboot 等）。
  wim  Exec 填 wim 文件名，Args 填解包后要运行的程序相对路径。
       启动台会用 dism 把它解包到 X:\NexPE\wimtools\<编号>\ 再运行。

五、内置工具清单（X:\NexPE\Tools）
  01-diskpart      分区管理
  02-dism          镜像部署 / WIM 备份还原
  03-bcdboot       引导修复
  04-chkdsk        磁盘检查
  05-taskmgr       任务管理器
  06-notepad       记事本
  07-cmd           命令提示符

六、扩充例子
  想加 DiskGenius，把绿色版解压到 U:\NexPE\Tools\diskgenius\，
  再建 tool.ini：

    Name=DiskGenius
    Type=exe
    Exec=DiskGenius.exe
    Desc=分区管理与数据恢复

  插上 U 盘启动 NexPE，按 R 重新扫描，菜单里就会出现。
