# DEV.to

Keep a timeline of your technical writing. The collector checks your 30 most recently published articles, verifies the author against the signed-in profile, and saves the title, description, tags and publication time. It skips drafts, full article bodies, comments and reaction counts.

1. Generate a personal API key in [DEV settings](https://dev.to/settings/extensions). This key can grant more access than the two read requests used here.
2. In **Connectors → PersonOS Hub**, review [the reader](../../shared/creation/creation.py), install **DEV.to**, choose **Connect** and paste the key. The Mac stores it in Keychain. Python runs with your user permissions.
3. The Mac checks every 15 minutes while running. Article IDs stay stable on replay. Older edits can be missed. Failed reads publish nothing. Reconnect after key rotation.

Stop collection in **Installed** and revoke the key at DEV. Previously saved records remain even if the original is deleted.

[Forem API](https://developers.forem.com/api/v1) · [Manifest](connector.json)

## 中文指南

回顾自己写过的技术文章。每轮检查最近发布的 30 篇文章，核对作者和登录账号，保存标题、摘要、标签及发布时间。跳过草稿、文章全文、评论和互动计数。

1. 在 [DEV 设置](https://dev.to/settings/extensions) 中生成个人 API Key。密钥的权限可能超出本插件调用的两个只读接口。
2. 在「连接器 → PersonOS Hub」检查[采集代码](../../shared/creation/creation.py)，安装 **DEV.to**，点击「连接」并粘贴密钥。Mac 将密钥存入钥匙串。Python 插件以当前用户权限运行。
3. Mac 运行时每 15 分钟复查一次，同一文章沿用原记录 ID。较早文章的修改可能遗漏。读取失败时不写入，密钥更换后请重新连接。

可在「已安装」中停止采集，并在 DEV 撤销密钥。已保存的记录会保留，包括来源已删除的文章。

[Forem 官方接口](https://developers.forem.com/api/v1) · [安装清单](connector.json)
