# SiYuan

Read up to 30 recently updated documents in one open notebook, including nested documents. Each record has the document title, local update time and native Kramdown text. The text may contain block IDs, links and private attributes. No attachments are fetched or references expanded.

1. Keep SiYuan running on this Mac at `127.0.0.1:6806`. Open the intended notebook. Copy your API token from **Settings → Authentication**.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/localstudy/collect.py) and [local API reader](../../shared/localstudy/account_scope.py), install **SiYuan** and choose **Connect**.
3. Enter the exact notebook name or ID and token. Prefer the ID to pin the scope when names change or repeat. A missing, closed or ambiguous notebook stops the run.

The Mac keeps the token in Keychain. It can also authorize writes. This worker uses only the loopback API, lists notebook metadata, runs one fixed read-only SELECT, reads document blocks and repeats the SELECT to check scope. SiYuan's zone-less update times use this Mac's time zone.

While running, PersonOS checks every 15 minutes. The notebook ID and document ID identify each note. Changes outside the window can be missed. Bodies over 256 KiB are skipped and the batch is capped at 8 MiB. Stop in **Installed** and rotate the token in SiYuan. Previously saved copies remain.

[SiYuan API](https://github.com/siyuan-note/siyuan/blob/master/docs/API.md) · [Manifest](connector.json)

## 中文指南

每轮读取一个已打开笔记本中最近更新的 30 篇文档，含下级文档。保存标题、更新时间和 Kramdown 原文。原文可能含块 ID、链接和私有属性。插件不下载附件或展开引用。

1. 保持思源笔记在本机运行，使用默认地址 `127.0.0.1:6806`。打开目标笔记本，在「设置 → 鉴权」复制 API token。
2. 在「连接器 → PersonOS Hub」查看[采集入口](../../shared/localstudy/collect.py)和[本地接口代码](../../shared/localstudy/account_scope.py)，安装 **SiYuan** 后点「连接」。
3. 输入笔记本全名或 ID，粘贴令牌。建议填 ID，避免同名或改名时选错范围。未找到、未打开或同名的笔记本不会采集。

令牌保存在 Mac 钥匙串中，也可能具有写入权限。插件只调用本机接口，先读取笔记本列表，再执行固定的只读查询，逐篇读取文档块，最后重复查询以核对范围。思源返回的更新时间按本机时区解释。

PersonOS 运行期间每 15 分钟检查一次，按笔记本 ID 和文档 ID 去重。超出窗口的修改可能遗漏，跳过超过 256 KiB 的正文，每轮最多 8 MiB。在「已安装」中停止采集，可在思源端更换令牌。已保存的内容会保留。

[思源官方接口](https://github.com/siyuan-note/siyuan/blob/master/docs/API.zh-CN.md) · [安装清单](connector.json)
