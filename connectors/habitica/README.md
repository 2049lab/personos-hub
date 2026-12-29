# Habitica

Look up what you completed and when. Each personal to-do gets a record with **its title and actual completion time**, converted to UTC at whole-second precision. For example, two tasks completed on the same day remain separately searchable. Titles can contain sensitive text, including links. The worker normalizes whitespace and shortens titles over 512 UTF-8 bytes.

The [completed to-dos endpoint](https://github.com/HabitRPG/habitica/blob/develop/website/server/controllers/api-v3/tasks.js) returns at most 30 recent completions. The worker verifies each [task](https://github.com/HabitRPG/habitica/blob/develop/website/server/models/task.js) belongs to your User ID, excludes tasks linked to groups or challenges and discards notes, tags, checklists and history. It hashes the account and task identifiers.

In **Connectors → PersonOS Hub**, review the [worker](../../shared/wellness/wellness.py) and [manifest](connector.json), install **Habitica** and choose **Connect**. Enter your User ID and API Token from [Settings → API](https://habitica.com/user/settings/api). The token has broader account access. This worker only issues GET requests. The Mac saves credentials in Keychain. Python runs with your user permissions.

The Mac checks every 15 minutes while running. Returned edits and later completions of the same task reuse its record. The window can miss older completions and changes between checks. Reopened or deleted tasks can remain saved. A failed read writes nothing. Reconnect after changing accounts or tokens. Stop collection in **Installed** and reset the token in Habitica to revoke it for all clients using it. Saved records remain.

## 中文指南

查找自己做完了什么、什么时候完成。每条个人待办单独保存**任务标题和实际完成时间**，时间转换为 UTC，精确到秒。同一天完成多条待办也能分别检索。标题可能包含敏感文字或链接。插件会合并空白字符，并缩短超过 512 个 UTF-8 字节的标题。

[已完成待办接口](https://github.com/HabitRPG/habitica/blob/develop/website/server/controllers/api-v3/tasks.js)最多返回最近完成的 30 条。插件逐条核对[任务](https://github.com/HabitRPG/habitica/blob/develop/website/server/models/task.js)所属的用户 ID，排除关联小组或挑战的任务，不保存备注、标签、清单和历史明细。账号和任务标识均以哈希形式保存。

在「连接器 → PersonOS Hub」检查[插件代码](../../shared/wellness/wellness.py)和[安装清单](connector.json)，安装 **Habitica** 后点「连接」，填入[设置 → API](https://habitica.com/user/settings/api)中的用户 ID 和 API 令牌。令牌的账号权限较广，插件只发起 GET 读取请求。凭据保存在本机钥匙串，Python 插件以当前用户权限运行。

Mac 运行时每 15 分钟复查。改名或再次完成同一待办时，若接口再次返回该任务，会更新原记录。较早的待办和两次检查之间的变化可能遗漏。重新打开或已经删除的任务仍可能保留。读取失败时不写入。更换账号或令牌后需重新连接。在「已安装」中停止采集，在 Habitica 重置令牌会撤销所有使用该令牌的客户端授权。已保存的记录会保留。
