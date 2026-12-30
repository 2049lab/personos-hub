# Raindrop.io

Every 15 minutes, the worker checks the latest 50 bookmarks. It keeps web links, titles, tags, notes and save times. It matches [the creator](https://developer.raindrop.io/v1/raindrops) to your account. When the creator is missing, it checks the owner instead. For shared collections, ownership alone cannot confirm who added a bookmark.

Use your personal app’s [Test token](https://developer.raindrop.io/v1/authentication/token). The Mac stores it in Keychain. The worker sends only read requests, but the token may also allow writes.

Open **Connectors → PersonOS Hub**, select **Raindrop.io**, review the [worker](../../shared/snapshots/services.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/services.md) · [Manifest](connector.json)

## 中文指南

每 15 分钟检查最近 50 条收藏，保存网页标题、链接、标签、备注和收藏时间。插件先核对[添加者](https://developer.raindrop.io/v1/raindrops)是否为本人，缺少添加者时按所有者筛选。共享收藏中由他人添加的网页也可能被收录。

使用个人应用的 [Test token](https://developer.raindrop.io/v1/authentication/token)，令牌保存在本机钥匙串。插件只发送读取请求，令牌本身可能允许写入。

在「连接器 → PersonOS Hub」找到 **Raindrop.io**，检查[插件代码](../../shared/snapshots/services.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/services.md) · [安装清单](connector.json)
