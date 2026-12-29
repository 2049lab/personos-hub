# Habitica

Count completed to-dos by UTC day. Habitica returns at most 30 recently completed items. When the feed is full, the oldest day's count is a lower bound and may shrink as more items arrive. PersonOS labels it accordingly. The date-only summary uses noon UTC for display. No task titles, notes, tags, checklists or other users' tasks are stored.

In **Connectors → PersonOS Hub**, review the [worker](../../shared/wellness/wellness.py), install **Habitica** and choose **Connect**. Supply the User ID and API Token from [Settings → API](https://habitica.com/user/settings/api). Your token grants broader account access. The worker only requests completed to-dos and verifies each task's owner. The Mac stores credentials in Keychain. Python runs with your user permissions.

The Mac checks every 15 minutes while running. Each account and UTC date has one stable record. Changes outside the latest 30 may be missed. Failed reads publish nothing. Stop in **Installed** and reset the token at Habitica to revoke access for clients using it. Previously saved days remain, including items removed upstream.

[API implementation](https://github.com/HabitRPG/habitica/blob/develop/website/server/controllers/api-v3/tasks.js) · [Manifest](connector.json)

## 中文指南

按 UTC 日期统计已完成的待办数量。Habitica 最多返回最近完成的 30 条。满 30 条时，最早一天的数量会标记为下限，可能随新记录进入而减少。按日汇总的记录以 UTC 正午展示，省略标题、笔记、标签、清单和其他人的任务。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/wellness/wellness.py)，安装 **Habitica** 后点「连接」。填入[设置 → API](https://habitica.com/user/settings/api)里的用户 ID 和 API 令牌。令牌具有更广的账号权限，插件只请求已完成的待办并核对每条任务的所属用户。凭据保存在本机钥匙串。Python 插件以当前用户权限运行。

客户端运行期间每 15 分钟复查一次，按账号和 UTC 日期更新。超出最近 30 条的改动可能遗漏。读取失败时不写入本轮记录。在「已安装」中停止采集。在 Habitica 重置令牌会撤销所有使用该令牌的客户端授权。既有日期的汇总会保留，包括来源已删除的内容。
