# Splitwise

From the first 50 expenses, saves the description, currency, date and your paid and owed amounts for entries you participate in. Skips deleted expenses, other people’s shares, comments and receipts.

For personal, non-commercial use only. Generate your own API key on the [application details page](https://secure.splitwise.com/apps). Review the API terms before connecting. Splitwise may require Pro and may collect integration usage data.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Splitwise** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://dev.splitwise.com/) · [Manifest](connector.json)

## 中文指南

从前 50 笔账单中选出本人参与的记录，保存描述、币种、日期和本人的实付与应付金额。跳过已删除账单、他人份额、评论和收据。

仅限个人非商业使用。在[应用详情页](https://secure.splitwise.com/apps)生成个人 API key。连接前请阅读 API 条款。Splitwise 可能要求 Pro 会员，也可能收集接口使用情况。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Splitwise** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://dev.splitwise.com/) · [安装清单](connector.json)
