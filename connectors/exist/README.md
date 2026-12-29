# Exist

Daily step counts, sleep minutes and mood scores for the last seven days. Each day starts at midnight in your Exist time zone. Custom attributes, journal entries and other health data are excluded.

Obtain a read-only [simple token](https://developer.exist.io/reference/authentication/token/) directly from Exist once. Enter only the token here. The worker never requests your password.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Exist** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://developer.exist.io/reference/attributes/) · [Manifest](connector.json)

## 中文指南

读取近七天的每日步数、睡眠分钟数和心情评分。日期以 Exist 账号时区的零点为准。跳过自定义项目、日记和其他健康数据。

按 Exist [官方说明](https://developer.exist.io/reference/authentication/token/)向 Exist 申请一次只读 simple token。这里只填令牌，插件不会索要密码。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Exist** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://developer.exist.io/reference/attributes/) · [安装清单](connector.json)
