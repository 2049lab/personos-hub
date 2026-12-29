# Hevy

See when you trained, how long each workout lasted and how many exercises and sets you logged. The title shows the duration. The reader checks the first page of up to 10 workouts in your own Hevy account. It saves the workout ID and start time in UTC, leaving out names, notes, weights, media and body measurements. Workout times can still be sensitive.

Use a [personal API key](https://developers.hevy.com/api-key) from your own Hevy Pro account on your own Mac. The key can also change your data. This [worker](../../shared/wellness/wellness.py) only issues GET requests. It hashes the authenticated user ID from `/v1/user/info` to keep different accounts separate. [Shared services need their own OAuth setup](https://developers.hevy.com/authentication).

In **Connectors → PersonOS Hub**, review the code, install **Hevy** and choose **Connect**. The Mac keeps the key in Keychain. Python runs with your user permissions. The Mac checks every 15 minutes while running. Repeated workouts use stable IDs. Changes beyond the first page may be missed. Failed reads publish nothing. Stop in **Installed** and revoke the key at Hevy. Previously saved records remain, including workouts deleted upstream.

[API reference](https://developers.hevy.com/docs) · [OpenAPI](https://developers.hevy.com/openapi.json) · [Personal key terms](https://developers.hevy.com/terms) · [Manifest](connector.json)

## 中文指南

查看每次训练的时间、时长、动作数量和组数。标题直接显示时长。每次读取本人账号首页最多 10 次训练，保存训练 ID 和 UTC 开始时间。省略名称、备注、重量、媒体和身体测量数据。训练时间也可能涉及个人隐私。

仅供本人在自己的 Mac 上使用。在 Hevy Pro 账号中生成[个人 API 密钥](https://developers.hevy.com/api-key)。密钥本身也有写入权限，[插件](../../shared/wellness/wellness.py)只发送 GET 请求，使用 `/v1/user/info` 返回的登录用户 ID 的哈希区分账号。[多人服务需要单独接入 OAuth](https://developers.hevy.com/authentication)。

进入「连接器 → PersonOS Hub」查看代码，安装 **Hevy** 后点「连接」。密钥保存在本机钥匙串。Python 插件以当前用户权限运行。客户端运行期间每 15 分钟复查一次，按原训练 ID 更新。超出首页的改动可能遗漏。读取失败时不写入本轮记录。在「已安装」中停止采集，并到 Hevy 撤销密钥。既有记录会保留，包括已在来源删除的训练。
