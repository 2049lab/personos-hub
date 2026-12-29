# Readwise Reader

The first page of up to 100 articles updated in the last seven days. Saves title, author, reading queue, notes and source link without query or fragment. Excludes feed items, email, full HTML and files.

Use your own [Readwise access token](https://readwise.io/access_token). It also permits writes. This worker only requests article metadata. Use a distinct account label for each login and keep the label when rotating tokens. The API response does not identify the account.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Readwise Reader** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://readwise.io/reader_api) · [Manifest](connector.json)

## 中文指南

读取近七天更新的文章首页，最多 100 条。保存标题、作者、阅读列表位置、备注和去除查询参数与片段的来源链接。跳过订阅流、邮件、网页全文和文件。

从 [Readwise](https://readwise.io/access_token) 获取本人访问令牌。令牌同时具有写权限，插件只请求文章元数据。 每个账号使用不同代号，更新令牌时保留原代号。此接口的返回值无法识别账号。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Readwise Reader** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://readwise.io/reader_api) · [安装清单](connector.json)
