# Lichess

Review your latest 50 chess puzzle attempts. Keeps each attempt’s time, success or failure, puzzle rating, themes and practice link. Excludes the solution, position, game history and account profile.

Create a [personal access token](https://lichess.org/account/oauth/token) with only `puzzle:read`. The worker sends GET requests to lichess.org to identify your account and read your own puzzle activity.

Open **Connectors → PersonOS Hub** and review the [worker](../../shared/leisure/leisure.py). Install **Lichess**, choose **Connect** and paste the token. Python runs with your user permissions. The Mac keeps the token in Keychain.

Every 15 minutes while running, PersonOS checks this window using stable record IDs. It may miss changes outside the window. Failed checks publish nothing. Reconnect when the token expires. Stop in **Installed** and revoke access at the service. Existing records remain even if you delete them upstream.

[API reference](https://lichess.org/api#tag/Puzzles/operation/apiPuzzleActivity) · [Manifest](connector.json)

## 中文指南

复盘本人最近 50 次国际象棋解题。保存每次作答时间、成功或失败、题目难度分、战术主题及练习链接。跳过答案、棋局布局、对局历史和个人资料。

创建[个人访问令牌](https://lichess.org/account/oauth/token)，仅勾选 `puzzle:read`。插件只向 lichess.org 发送 GET 请求，用于确认账号和读取本人的解题记录。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/leisure/leisure.py)，安装 **Lichess**，点「连接」并粘贴令牌。Python 插件以当前用户权限运行，令牌保存在本机钥匙串。

PersonOS 在 Mac 上运行时每 15 分钟复查上述范围，重复记录沿用相同 ID。超出范围的变化可能遗漏，失败时整批不写入。令牌过期后请重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括你在来源中删除的记录。

[官方接口说明](https://lichess.org/api#tag/Puzzles/operation/apiPuzzleActivity) · [安装清单](connector.json)
