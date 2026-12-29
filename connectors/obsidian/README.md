# Obsidian

Read original UTF-8 Markdown from a selected Obsidian vault. The title is the vault-relative path without the extension. The text preserves front matter, tags, tasks and internal links. Uses the file modification time. No Obsidian plug-in, running app or API token is required.

1. In **Connectors → PersonOS Hub**, inspect the [worker](../../shared/localstudy/collect.py) and [vault reader](../../shared/localstudy/directory_scope.py), install **Obsidian** and choose **Connect**.
2. Select the local vault root containing a real `.obsidian` directory. Custom configuration folder names are unsupported. The selection covers **all visible Markdown notes** under the root, including private notes and folders excluded from Obsidian search. Keep files downloaded locally.

PersonOS checks the 100 most recently modified eligible `.md` files every 15 minutes while running. It skips hidden entries, settings, trash, symbolic links, hard-linked files, other volumes, cloud placeholders, empty or invalid text and files over 256 KiB. It never follows note links or fetches attachments. The worker walks up to 32 subfolder levels and stops on scans over 100,000 entries. Batches stop at 8 MiB. Older changes can be missed.

The local vault directory identity and relative path identify each note. Editing a note reuses its ID. Moving or renaming notes can create new records. Stop in **Installed** to end access. Deletion at the source does not erase saved copies.

[Vaults](https://help.obsidian.md/vault) · [Properties](https://help.obsidian.md/properties) · [Internal links](https://help.obsidian.md/links) · [Manifest](connector.json)

## 中文指南

从指定 Obsidian 仓库直接读取 UTF-8 Markdown 原文，以去掉扩展名的库内相对路径为标题，使用文件修改时间。保留文首属性、标签、任务和双链。无需额外插件、启动 Obsidian 或填写令牌。

1. 在「连接器 → PersonOS Hub」查看[采集入口](../../shared/localstudy/collect.py)和[目录读取代码](../../shared/localstudy/directory_scope.py)，安装 **Obsidian** 后点「连接」。
2. 选择含真实 `.obsidian` 配置目录的本地仓库根目录。暂不支持自定义配置目录名。授权范围包括库内**所有可见的 Markdown 笔记**，也包括私密笔记和 Obsidian 搜索中排除的文件夹。请确保文件已下载至本机。

PersonOS 运行期间每 15 分钟检查最近修改的 100 篇符合条件的 `.md` 笔记。跳过隐藏项目、配置、回收站、符号链接、多重硬链接、其他磁盘卷、云端占位文件、空白或无效文本以及超过 256 KiB 的文件。不跟随笔记链接或下载附件。最多遍历 32 层子目录，超过 10 万个目录项会停止本轮采集。每轮最多 8 MiB，超出窗口的修改可能遗漏。

按本机仓库目录标识和库内相对路径去重。原地编辑沿用同一标识，移动或重命名笔记可能新增记录。在「已安装」中停止采集即可结束访问，删除源文件不会清除已保存的副本。

[仓库说明](https://help.obsidian.md/vault) · [笔记属性](https://help.obsidian.md/properties) · [内部链接](https://help.obsidian.md/links) · [安装清单](connector.json)
