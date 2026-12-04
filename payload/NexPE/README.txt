NexPE 工具目录说明
==================

一、目录位置
  内置工具：X:\NexPE\Tools\           （打包在 boot.wim 里，随 ISO 分发）
  外置工具：任意盘符下的 \NexPE\Tools\ （U 盘、移动硬盘、本地盘都行）

  启动台会把所有盘符的 \NexPE\Tools\ 扫描一遍，按「分类 / 工具」两级组织：
  一级目录是分类，二级目录是工具，每个工具目录里一个 tool.ini。
  外置目录改完不用重新打包 ISO，按 R 重新扫描即可。

二、目录结构
  \NexPE\Tools\00-内置工具\01-分区管理\tool.ini
  \NexPE\Tools\02-磁盘工具\DiskGenius\tool.ini

  一级目录下如果直接放 tool.ini，也会被当作自成一个分类的单项工具。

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

五、内置工具清单（X:\NexPE\Tools\00-内置工具）
  01-分区管理      分区管理（diskpart）
  02-镜像部署      镜像部署 / WIM 备份还原
  03-引导修复      引导修复
  04-磁盘检查      磁盘检查
  05-任务管理器    任务管理器
  06-记事本        记事本
  07-命令提示符    命令提示符

六、扩充例子
  想加 DiskGenius，把绿色版解压到 U:\NexPE\Tools\02-磁盘工具\diskgenius\，
  再建 tool.ini：

    Name=DiskGenius
    Type=exe
    Exec=DiskGenius.exe
    Desc=分区管理与数据恢复

  插上 U 盘启动 NexPE，按 R 重新扫描，菜单里就会出现。
