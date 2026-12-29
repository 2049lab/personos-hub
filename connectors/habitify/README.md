# Habitify

Save the habits returned by [Habitify's v2 daily journal](https://api-docs.habitify.me/api) for the Mac's current local date. Each row contains a habit ID, name, status and, when provided, whether you want to build or break the habit and progress against the goal for its daily, weekly, monthly or yearly period. Midnight marks the journal date. The service supplies no exact check-in time here. Notes, individual logs, streaks and reminders are excluded.

1. API access requires a paid Habitify plan. Generate an **API Key** under **Settings → API**. It also permits changes. This worker only calls `GET https://api.habitify.me/v2/habits/journal`, passing the key in the `X-API-Key` header.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/planning/planning.py) and [manifest](connector.json). Install **Habitify** and choose **Connect**. Enter the key and a unique, fixed account label. The journal has no account ID. The worker hashes your label to separate accounts, so choose a different label when switching accounts and keep the same label when rotating keys. The Mac stores the credential in Keychain. Python runs with your user permissions.

Every 15 minutes while running, the Mac rechecks today. Changes update the same habit and date. Previous dates, omitted habits and changes between checks can be missed. Failures publish nothing. Stop collection in **Installed** and revoke the key in Habitify. Reconnect if access expires. Previously saved records remain, including habits later removed.

## 中文指南

按 Mac 本地日期读取 [Habitify v2 今日习惯日志](https://api-docs.habitify.me/api)。每条记录包含习惯 ID、名称、完成状态，以及接口提供的习惯方向（养成或戒除）和当日、当周、当月或当年目标进度。接口未提供打卡时刻，使用本地零点标记日志日期。跳过笔记、单次打卡明细、连续天数和提醒。

1. 需要 Habitify 付费方案。在「设置 → API」生成 **API Key**。密钥也能修改数据，插件只调用 `GET https://api.habitify.me/v2/habits/journal`，通过 `X-API-Key` 请求头传递密钥。
2. 在「连接器 → PersonOS Hub」检查[插件代码](../../shared/planning/planning.py)和[安装清单](connector.json)，安装 **Habitify** 后点「连接」。填写密钥和固定账号代号。日志没有账号 ID，插件使用代号的哈希区分账号。切换账号时换用不同代号，同一账号更换密钥时保留原代号。密钥保存在本机钥匙串，Python 插件以当前用户权限运行。

Mac 运行时每 15 分钟复查当天日志。同一天、同一习惯的状态变化更新原记录。以往日期、接口未返回的习惯和两次检查之间的变化可能遗漏。失败时不写入。可在「已安装」中停止采集，并到 Habitify 撤销密钥。授权失效后需重新连接。已保存的记录会保留，包括后来移除的习惯。
