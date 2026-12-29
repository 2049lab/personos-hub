# Amazing Marvin

Sync the tasks and projects in today's [Marvin plan](https://github.com/amazingmarvin/MarvinAPI/wiki/Marvin-API), including items Marvin carries over. The worker requests the Mac's local date and uses its midnight for this date-only plan. It saves each item ID, title, completion state and optional due date. It skips notes, subtasks, time tracking and deleted items. The worker hashes the [user ID](https://github.com/amazingmarvin/MarvinAPI/wiki/Marvin-Data-Types#profile) from `/api/me` and discards the rest of the profile.

1. Enable cloud sync in Marvin. Open the [API strategy](https://github.com/amazingmarvin/MarvinAPI/wiki#credentials) and copy the **API Token**. The Full Access Token and database password are unnecessary. The ordinary token also permits some writes. This worker only sends GET requests to `serv.amazingmarvin.com`, spacing the two requests by three seconds.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/planning/planning.py) and [manifest](connector.json). Install **Amazing Marvin**, choose **Connect** and enter the token. Python runs with your Mac user permissions. The token stays in Keychain between requests.

The Mac rechecks today's plan every 15 minutes while running. Edits reuse the same item ID, including a task that moves to another day. Items that leave the plan and changes between checks can be missed. An error publishes nothing. Reconnect after rotating the token or switching accounts. Stop collection in **Installed** and rotate the token in Marvin to invalidate it. Saved records remain.

## 中文指南

同步 Amazing Marvin [今日安排](https://github.com/amazingmarvin/MarvinAPI/wiki/Marvin-API)中的任务和项目，包括服务转入今天的事项。按 Mac 本地日期查询，用当天零点标记计划日期。保留条目 ID、标题、完成状态和可选截止日期，跳过备注、子任务、计时明细和已删除事项。插件只用 `/api/me` 返回的[用户 ID](https://github.com/amazingmarvin/MarvinAPI/wiki/Marvin-Data-Types#profile)生成账号哈希，丢弃其他个人资料。

1. 在 Marvin 启用云同步，打开 [API 策略设置](https://github.com/amazingmarvin/MarvinAPI/wiki#credentials)，复制普通 **API Token**。无需提供 Full Access Token 或数据库密码。普通令牌也有部分写入权限，插件只向 `serv.amazingmarvin.com` 发起两次只读 GET 请求，间隔三秒。
2. 在「连接器 → PersonOS Hub」检查[插件代码](../../shared/planning/planning.py)和[安装清单](connector.json)，安装 **Amazing Marvin** 后点「连接」并填写令牌。Python 插件以当前 Mac 用户权限运行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟复查今天的安排。修改任务或移到另一天时沿用原 ID。移出当天计划的事项和两次检查之间的变化可能遗漏。失败时不写入。更换令牌或账号后需重新连接。可在「已安装」中停止采集，并到 Marvin 重置令牌。已保存的记录会保留。
