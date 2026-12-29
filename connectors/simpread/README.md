# SimpRead

Read recent saves from **Read Later** on this Mac. Requires a SimpRead Premium account linked to [Sync Assistant](https://simpread.pro/docs/Sync.md) 1.5.4 or newer and PersonOS for Mac build 22 or newer. The reader has been tested with synthetic replies only.

1. Leave Sync Assistant running on its default port **7026**. In **Services → API**, enable [external Read Later access](https://simpread.pro/docs/稍后读外部访问.md), generate a Token and copy it. This connector requires a Token even if the assistant permits unprotected access.
2. In **Connectors → PersonOS Hub**, review the [entry point](collect.py), [local API reader](account_scope.py) and [manifest](connector.json), then install **SimpRead** and choose **Connect**.
3. Enter the Token and a fixed label for this library. Reuse the label when rotating the Token and choose a different one when changing libraries. The API provides no account identity, so the label separates records without verifying who is signed in. The Mac stores the Token in Keychain.

While PersonOS runs, it checks every 15 minutes for saves from today and the previous six local calendar dates. It keeps up to 150 recent web bookmarks with title, save time, sanitized link and up to 20 tags. The assistant's local timestamps use this Mac's time zone. The label, item index and save time identify the record. Edits can update existing records while they remain in this window. Reindexing the library or changing save times can create new records.

The worker uses your local permissions. It sends one GET to `http://127.0.0.1:7026/api/unrdist` with the Token in the query as required by the [API](https://simpread.pro/docs/API.md). Keep the assistant trusted and avoid sharing request logs. The worker never follows redirects, visits saved sites or reads the configuration file, page body, notes, highlights or offline snapshots. It ignores echoed parameters, removes query strings and fragments, skips URLs with credentials or local targets and drops suspicious paths. Titles, tags and retained paths can still reveal private information.

Replies over 8 MiB, inconsistent data and access errors abort that run. Stop in **Installed** and rotate the Token or disable external access in Sync Assistant. Previously saved records remain.

## 中文指南

### 简悦稍后读

需要简悦高级账户、已绑定账户的[同步助手](https://simpread.pro/docs/Sync.md) 1.5.4 或更高版本，以及构建号 22 或更高的 PersonOS Mac 客户端。目前仅使用合成响应测试。

1. 保持同步助手在默认端口 **7026** 运行。在「同步助手 → 服务 → API」开启[稍后读外部访问](https://simpread.pro/docs/稍后读外部访问.md)，生成并复制 Token。即使助手允许免令牌访问，连接器仍要求设置 Token。
2. 在「连接器 → PersonOS Hub」查看[采集入口](collect.py)、[本地接口代码](account_scope.py)和[安装清单](connector.json)，安装 **SimpRead** 后点「连接」。
3. 输入 Token 和本人资料库的固定代号。更换 Token 时保留原代号，切换资料库时改用新代号。接口没有提供账号身份，代号只能区分资料库，无法核实当前用户。Token 保存在 Mac 钥匙串中。

PersonOS 运行期间每 15 分钟检查一次，范围为今天及此前六个自然日内加入稍后读的网页。最多保存最近 150 条，包含标题、收藏时间、清理后的链接和最多 20 个标签。收藏时间按本机时区解释。按代号、条目编号和收藏时间去重，在窗口内再次采集会更新记录。超出范围的变更可能遗漏，重新编号或更改收藏时间可能生成新记录。

插件以当前用户权限运行。每轮只请求一次本机 `http://127.0.0.1:7026/api/unrdist`，按[官方接口](https://simpread.pro/docs/API.md)要求在查询参数中传递 Token。请确保本机服务可信，避免分享请求日志。插件不跟随重定向，不访问收藏页面，不读取配置文件、网页正文、笔记、标注或离线快照。忽略接口回显的参数，移除网址查询参数和片段，跳过带登录信息或指向本地的链接，对可疑路径只保留站点。标题、标签和保留的路径仍可能包含隐私信息。

响应超过 8 MiB、数据不一致或授权失败时，本轮不写入。在「已安装」中停止采集，并在同步助手重新生成 Token 或关闭外部访问。已保存的记录会保留。
