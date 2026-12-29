# Readwise

The first 100 highlights updated in the last seven days, with notes, tags and Readwise links. Uses the original highlight time when available and the creation time otherwise.

Use your own [Readwise access token](https://readwise.io/access_token). It also permits writes. This worker only requests highlights. Use a distinct account label for each login and keep the label when rotating tokens. The API response does not identify the account.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Readwise** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://readwise.io/api_deets) · [Manifest](connector.json)

## 中文指南

读取近七天更新的划线首页，最多 100 条，包含批注、标签和 Readwise 链接。优先使用划线时间，缺失时使用创建时间。

从 [Readwise](https://readwise.io/access_token) 获取本人访问令牌。令牌同时具有写权限，插件只读取划线。 每个账号使用不同代号，更新令牌时保留原代号。此接口的返回值无法识别账号。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Readwise** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://readwise.io/api_deets) · [安装清单](connector.json)
