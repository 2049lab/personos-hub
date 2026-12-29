# Git Activity

See which local projects you worked on, including commits you have yet to push. No hosting account, access token or recurring export is required.

In **PersonOS Hub**, search for **Git** or open **GitHub**, **GitLab** or **Bitbucket**. Install **Local commits** (formerly **Git Activity**), choose **Connect**, select 1–12 local repository roots and confirm the author email you use for commits. Use a Mac client with the Git repository picker and a working `/usr/bin/git`. All three hosts use the same local installation. Stopping it in **Installed** stops local collection for all hosts. Existing records remain.

- Every 15 minutes, the worker scans up to 5,000 recent commits per repository reachable from local branches and HEAD. It keeps up to 100 matches per repository from the last 30 days, using the author timestamp and exact email (case insensitive). Author email filtering cannot verify identity. Shared commits have one record per SHA.
- Each record contains the repository folder name, Git subject, SHA, timestamp and available file and line totals. The account label is a digest of the email. Subjects can contain private information. Text resembling paths, email addresses or URLs is suppressed. The worker never publishes code, patches, changed filenames, branch names or remote settings.
- Choose ordinary full SHA-1 working copies with their own `.git` directory. The worker accepts up to 1,024 branch tips and 65,536 object-store entries, including loose objects and pack files. Linked worktrees, bare or shallow repositories, shared object stores and symlinked roots are unsupported. The worker consults local objects through an isolated Git directory, ignoring repository configuration and hooks. It never fetches or modifies a repository. An invalid selection cancels the whole run.

Python workers run with your user permissions. Review [the manifest](connector.json), [reader](collect.py), [repository checks](repository_scope.py) and [publisher](../../shared/snapshots/publish.py) before installation.

## 中文指南

查看自己最近在哪些本地项目提交了代码，也能看到尚未推送的工作。无需托管平台账号、令牌或定期导出。

在「PersonOS Hub」搜索 **Git**，或打开 **GitHub**、**GitLab**、**Bitbucket** 任一入口。在「本地提交」安装 Git Activity，点击「连接」，选择 1 至 12 个本地仓库的根目录，确认提交时使用的作者邮箱。需使用支持选择 Git 仓库的 Mac 客户端和可用的系统 Git。所有平台共用同一份本地配置。在「已安装」中停止后，所有平台的本地采集都会暂停，已保存的记录会保留。

- 每 15 分钟检查一次每个仓库的本地分支和 HEAD，最多检查最近 5,000 条提交。按作者时间筛选近 30 天的记录，每仓保留最多 100 条本人提交。作者邮箱精确匹配，忽略大小写。邮箱仅用来筛选，无法证明真实身份。相同 SHA 只保留一条。
- 保存仓库文件夹名、提交标题、完整 SHA、时间及可用的文件数和增删行数。账户标识采用邮箱摘要。标题可能包含敏感信息，疑似含路径、邮箱或网址的标题会隐藏。不会写入源码、补丁、变更文件名、分支名或远端设置。
- 请选择带独立 `.git` 目录的普通 SHA-1 完整工作副本。每仓最多支持 1,024 个分支头和 65,536 个对象目录条目，后者包括松散对象及打包文件。暂不支持关联工作树、裸库、浅克隆、共享对象库或符号链接目录。采集器通过隔离的 Git 目录读取本地对象，忽略仓库配置和钩子，不拉取远端，也不修改仓库。任一选择无效时整轮不写入。

Python 插件以当前用户权限运行。安装前可检查[清单](connector.json)、[读取逻辑](collect.py)、[仓库范围检查](repository_scope.py)和[快照写入逻辑](../../shared/snapshots/publish.py)。
