[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Local folders

Follow a folder on your Mac as files change. PersonOS watches for filesystem events and checks again every five minutes while running.

## Get started

1. Open **Connectors → Local Folder** and choose a specific folder inside your home directory or on a mounted volume.
2. Review the path and contents before confirming. Move sensitive files outside the folder first. Filename filters can miss private information.

## What gets saved

PersonOS copies eligible documents, images and source files up to 64 MiB each. It skips hidden items, links and files available only in the cloud. Pause a folder to stop watching it temporarily. Disconnect to remove its access bookmark. Previously saved copies stay in your library even if you delete the source files.

[File selection rules](mac/FolderConnectorFiles.swift) · [One-time import](../file-import/README.md)

## 中文指南

### 开始同步

打开「连接器 → 本地文件夹」，选择个人目录或挂载磁盘内的文件夹。确认路径与内容后再授权。建议先把敏感文件移到范围外。

PersonOS 持续监听文件变化，运行时每 5 分钟复查一次。单个文件最大 64 MiB，支持文档、图片和代码。隐藏项目、链接和未下载的云端文件会跳过。

### 保存与停止

暂停会停止监听，断开会移除访问授权。删除源文件不会删除已保存的本机副本。只导入一次时可用[文件导入](../file-import/README.md#中文指南)。

[返回采集器目录](../../README.zh-CN.md)
