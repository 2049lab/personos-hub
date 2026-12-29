[定时任务](README.md) · [导出脚本](../../shared/snapshots/apps.py) · [离线测试](../../shared/snapshots/test_apps.py)

# 定时保存我的工作

在「连接器 → PersonOS Hub」选择服务并安装，点「连接」填写对应凭证。Mac 通过钥匙串管理凭证，每 15 分钟检查一次。在「已安装」中停止采集。如果你只使用市场安装，下面的命令可以跳过。

## Mac 市场安装版

[GitHub](../github/) 和 [GitLab](../gitlab/) 从 0.2.0 起使用各自的采集入口。升级后请重新连接并确认范围。两个插件都先核验账号，逐项核对本人角色，包含已关闭的记录。任一查询失败时整轮不写入。

- **GitHub** 读取本人创建和分配给我的 Issue、PR，每类按更新时间倒序各取 100 条。按 Issue ID 合并，保留最近更新的 100 条。保存本人角色、标题、类型、状态、更新时间、链接和最多 4,096 字符的描述。使用细粒度个人令牌。[GitHub Notifications](../githubnotifications/) 另需只勾选 `notifications` 的经典个人令牌。通知接口不支持细粒度个人令牌。
- **GitLab.com** 使用 `read_api` 个人令牌，读取分配给我的 Issue、本人发起的 MR 和需要我评审的 MR。每类最近更新的 100 条，合计最多 300 条。保存标题、本人角色、状态、更新时间及可用的合并时间，排除链接、描述和代码。

## 独立脚本

以下命令在仓库的 `shared/snapshots/` 目录中运行。独立脚本保持原有范围，`apps.py github` 只读取分配给我的 Issue 和 PR，`apps.py gitlab` 只读取分配给我的 Issue。

每次运行只连接指定的一项服务。使用 Python 3.11 及以上版本和同目录的 [publish.py](../../shared/snapshots/publish.py)，无需 Agent、SDK 或模型。以下步骤适合希望自己安排定时任务的用户。

1. 按下表在对应服务创建个人凭证，只给需要的账号、项目和阅读范围。部分服务签发的个人令牌权限可能超过读取所需，请在服务端核对。
2. 用密码管理器给当前任务注入指定的环境变量。不要把密钥写进命令行参数、仓库、任务日志或导出目录。
3. 从本目录运行一次。示例假设任务进程已经收到 `PERSONOS_GITHUB_TOKEN`。

```sh
mkdir -m 700 -p "$HOME/PersonOS-Work"
python3.11 -IB apps.py github "$HOME/PersonOS-Work" --limit 50
```

4. 在 PersonOS 安装「定时任务」，选择此专用目录。定时器只需重复上面的 Python 命令，改用绝对路径。每个服务各执行一条命令，多账号请分目录。脚本本身不会注册定时器。

## 独立脚本的可选服务

| 命令名 | 凭证环境变量 | 读取范围 |
| --- | --- | --- |
| `github` | `PERSONOS_GITHUB_TOKEN` | [GitHub](https://docs.github.com/en/rest/issues/issues) 细粒度个人令牌。按更新时间读取分配给我的 Issue 和 PR，含已关闭项 |
| `gitlab` | `PERSONOS_GITLAB_TOKEN` | [GitLab.com](https://docs.gitlab.com/api/issues/) 个人令牌，使用 `read_api`。读取分配给我的 Issue，含已关闭项 |
| `linear` | `PERSONOS_LINEAR_TOKEN` | [Linear](https://linear.app/developers/graphql) 个人 API 密钥，选择允许读取的团队。按更新时间读取分配给我的工单 |
| `todoist` | `PERSONOS_TODOIST_TOKEN` | [Todoist](https://developer.todoist.com/api/v1/) 个人令牌。检查活动任务，保留分配给我和我创建且未分配的任务 |
| `trello` | `PERSONOS_TRELLO_KEY` 和 `PERSONOS_TRELLO_TOKEN` | [Trello](https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/) API key 和 `read` 授权令牌。仅限我作为成员的未归档卡片，按最近活动排序 |
| `notion` | `PERSONOS_NOTION_TOKEN` | [Notion](https://developers.notion.com/reference/post-search) 内部连接，启用读取内容并只共享选定页面。以搜索可见范围为准，最多 10 个最近编辑页面，每页只检查前 24 个[一级内容块](https://developers.notion.com/reference/get-block-children) |
| `asana` | `PERSONOS_ASANA_TOKEN` | [Asana](https://developers.asana.com/reference/gettasks) 个人令牌。检查可见工作区内分配给我的未完成任务 |
| `clickup` | `PERSONOS_CLICKUP_TOKEN` | [ClickUp](https://developer.clickup.com/reference/getfilteredteamtasks) 个人令牌。检查已授权工作区内分配给我的未关闭任务 |

Asana、ClickUp 可传 `--workspace 12345` 限定一个工作区。默认按接口返回的工作区顺序逐一读取，达到总上限后停止。需要多个工作区各有固定额度时，请分别指定工作区和输出目录。

## 独立脚本的保存与停止

- 文件名为服务名加 `.posfeed`。每条记录保存来源、账号摘要、原始记录标识、标题、更新时间、状态或日期、原文链接（可用时），以及最多 4,096 字符的描述或摘录。标题和内容可能含隐私。不会跟随链接或下载附件，也不读取评论。
- 默认窗口上限 100，可用 `--limit` 选择 1 至 2,000。Notion 上限更低。Todoist 先取候选任务再筛选，Trello 在服务返回的成员卡片内排序。适合定时快照，高频变更和窗口外记录可能遗漏。
- 每次成功写入都会整体替换文件，同一账号、同一条目更新原记录。没有匹配项、权限失效、读取中断、收到重复条目或文件已绑定其他账号时，保留上次文件。账号以服务端用户 ID 为准，Notion 使用连接的机器人 ID。已导入的历史记录仍然保留。
- 停止时先禁用定时任务，移除该进程的凭证，断开 PersonOS 的文件夹授权。如不再需要该密钥，请在服务端撤销。
- 用 `python3.11 -IB test_apps.py` 跑合成响应测试。测试不访问账号，也无法验证个人工作区的权限配置。
