# RescueTime

Read the previous two weeks of completed days from the [Daily Summary Feed](https://www.rescuetime.com/rtx/developers). The current day is excluded. The title shows total tracked hours. The summary also includes Productivity Pulse and productive and distracting percentages when available. Skip app names, sites, documents and detailed categories. A date is the day in your RescueTime account, displayed at noon UTC.

In **Connectors → PersonOS Hub**, review the [worker](../../shared/wellness/wellness.py), install **RescueTime** and choose **Connect**. Create a [separate API key](https://help.rescuetime.com/article/464-getting-your-api-key) for the Mac. The key can also authorize writes. This worker only reads daily summaries. The feed has no account identifier. Choose a distinct account label for each login and reuse the label when rotating a key. This label cannot verify your login. Reusing it for another account merges their days.

The Mac saves credentials in Keychain. Python runs with your user permissions. Every 15 minutes while running, the Mac rechecks the feed using stable daily IDs. Earlier changes may be missed, and later reclassification may not appear in the feed. Failed reads publish nothing. Stop in **Installed** and revoke the key in RescueTime. Previously saved records remain.

[Manifest](connector.json)

## 中文指南

读取[每日汇总](https://www.rescuetime.com/rtx/developers)中过去两周已结束的日期，跳过当天。标题显示总时长，摘要包含可用的生产力评分、高效和分心时间占比。省略应用名、网站、文档和具体分类。日期沿用 RescueTime 账号设置，按 UTC 正午展示。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/wellness/wellness.py)，安装 **RescueTime** 后点「连接」。为 Mac [单独生成 API 密钥](https://help.rescuetime.com/article/464-getting-your-api-key)。密钥本身也有写入权限，插件只读取每日汇总。接口没有提供账号标识，请给不同账号指定不同代号，轮换密钥时保留原代号。代号无法核实登录身份，跨账号复用同一代号会混合记录。

凭据保存在本机钥匙串。Python 插件以当前用户权限运行。客户端运行期间每 15 分钟复查一次，按日期更新。更早的改动可能遗漏，服务端重新分类也可能不反映在历史汇总中。读取失败时不写入本轮记录。在「已安装」中停止采集，并到 RescueTime 撤销密钥。既有记录会保留。
