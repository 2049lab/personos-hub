# Lichess

Review your latest 50 chess puzzle attempts. Keeps each attempt’s time, success or failure, puzzle rating, themes and practice link. Excludes the solution, position, game history and account profile.

Install **Lichess** from the default PersonOS Hub on a Mac with browser sign-in. Choose **Connect**, sign in at lichess.org and approve read access to your puzzle activity (`puzzle:read`). Return to PersonOS, review the preview and allow collection.

The Mac stores the token in Keychain. The [Python reader](../../shared/leisure/leisure.py) runs with your user permissions. It sends GET requests to lichess.org to identify your account and read your own puzzle activity.

Every 15 minutes while running, PersonOS checks this window using stable record IDs. It may miss changes outside the window. Failed checks publish nothing. Reconnect when the token expires. Stop in **Installed** and revoke access at the service. Existing records remain even if you delete them upstream.

[API reference](https://lichess.org/api#tag/Puzzles/operation/apiPuzzleActivity) · [Manifest](connector.json)

## 中文指南

复盘本人最近 50 次国际象棋解题。保存每次作答时间、成功或失败、题目难度分、战术主题及练习链接。跳过答案、棋局布局、对局历史和个人资料。

在支持浏览器授权的 Mac 客户端上，从默认市场安装 **Lichess**。点「连接」，在 lichess.org 登录并允许读取本人解题记录（`puzzle:read`）。回到 PersonOS 查看采集范围，点「允许采集」。

Mac 将凭据保存在本机钥匙串。[Python 采集器](../../shared/leisure/leisure.py)以当前用户权限运行，只向 lichess.org 发送 GET 请求，用于确认账号和读取本人的解题记录。

PersonOS 在 Mac 上运行时每 15 分钟复查上述范围，重复记录沿用相同 ID。超出范围的变化可能遗漏，失败时整批不写入。令牌过期后请重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括你在来源中删除的记录。

[官方接口说明](https://lichess.org/api#tag/Puzzles/operation/apiPuzzleActivity) · [安装清单](connector.json)
