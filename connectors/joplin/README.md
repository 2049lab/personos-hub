# Joplin

Read the 50 most recently updated notes directly inside one personal notebook. Saves note title, body, update time and available task status, due and completion times. Markdown links stay in the text. HTML notes become plain text. Excludes sub-notebooks, shared or published notes, conflicts, trash, locked placeholders and undecrypted items. No attachments are fetched.

1. Open Joplin Desktop, enable **Web Clipper** in Settings and check that it runs on port **41184**. Copy the authorization token from that screen.
2. In **Connectors → PersonOS Hub**, inspect the [worker](../../shared/localstudy/collect.py) and [local API reader](../../shared/localstudy/account_scope.py), install **Joplin** and choose **Connect**.
3. Enter the exact notebook title or 32-character ID and token. Prefer the ID for duplicate titles or renames. Keep Joplin open on the intended profile.

The token can authorize changes. PersonOS stores it in Keychain. The worker checks `127.0.0.1:41184/ping` before sending the token as a query parameter on local GETs. It follows no redirects and probes no alternate ports. It checks at most 1,000 notebook headers and stops on ambiguous or incomplete selection.

PersonOS checks every 15 minutes while running. Notebook and note IDs prevent duplicate copies. Changes outside the window can be missed. Bodies over 256 KiB are skipped and the batch is capped at 8 MiB. Stop in **Installed** and disable Web Clipper or replace its token. Previously saved copies remain.

[Joplin Data API](https://joplinapp.org/api/references/rest_api/) · [Manifest](connector.json)

## 中文指南

每轮读取一个私人笔记本直属的最近 50 篇笔记，保存标题、正文、更新时间及可用的待办状态、截止和完成时间。保留 Markdown 链接，HTML 笔记转换为纯文本。跳过子笔记本、共享或已发布笔记、冲突副本、回收站、锁定占位内容和未解密项目，不下载附件。

1. 在 Joplin 桌面端设置中开启 **Web Clipper**，确认端口为 **41184**，复制该页的授权令牌。
2. 在「连接器 → PersonOS Hub」查看[采集入口](../../shared/localstudy/collect.py)和[本地接口代码](../../shared/localstudy/account_scope.py)，安装 **Joplin** 后点「连接」。
3. 输入笔记本全名或 32 位 ID，粘贴令牌。同名或可能改名时建议填 ID。保持 Joplin 在目标用户配置下运行。

令牌也可能授权修改数据，保存在本机钥匙串。插件先核对 `127.0.0.1:41184/ping` 的响应，随后按接口要求通过本机 GET 查询参数传递令牌。不跟随重定向或探测其他端口。最多核对 1,000 个笔记本的元数据，范围不完整或同名时停止本轮采集。

PersonOS 运行期间每 15 分钟检查一次，按笔记本 ID 和笔记 ID 去重。超出窗口的修改可能遗漏，跳过超过 256 KiB 的正文，每轮最多 8 MiB。在「已安装」中停止采集，关闭 Web Clipper 或更换令牌。已保存的内容会保留。

[Joplin 官方接口](https://joplinapp.org/api/references/rest_api/) · [安装清单](connector.json)
