[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# WeFlow

Personal contribution by [@zhangjunmengyang](https://github.com/zhangjunmengyang), distributed through PersonOS Hub. This directory contains the reviewed source used by the Mac app.

Save selected WeChat conversations from WeFlow Lite on the same Mac. For a one-time import, choose **WeChat** in PersonOS and select a WeFlow JSON v1 export folder.

## Get started

1. In WeFlow Lite, select your account and enable the local integration service.
2. Create an authorization for PersonOS with access to the conversations you want. In **Connectors → WeFlow**, choose automatic sync and enter the application credential.
3. Review conversation categories and exclusions before enabling sync.

## What gets saved

PersonOS keeps message text, timestamps, sender information and available voice transcripts. It skips media downloads. Offline imports and synced messages use separate **unencrypted local databases**. Pause to stop collection. Disconnect to remove the credential from Keychain, then revoke the authorization in WeFlow. Saved messages remain on your Mac.

[Sync worker](worker/wechat_sync.py) · [Local reader](worker/wechat_reader.py) · [Offline import](mac/WeChatImport.swift)

## 中文指南

由 [@zhangjunmengyang](https://github.com/zhangjunmengyang) 个人维护，PersonOS Hub 收录。此目录提供 Mac 客户端使用的公开源码。

### 开始同步

1. 在同一台 Mac 上打开 WeFlow Lite，选择账号，开启本机集成服务并为 PersonOS 授权。
2. 在「连接器 → WeFlow」选择自动同步，填写应用凭据，核对会话分类和排除项，再开始同步。

只导入一次时，在导入窗口选择「微信」，再选择 WeFlow JSON v1 导出目录。

### 保存与停止

保存消息文字、时间、发送人和已有的语音转写，不下载媒体。离线导入与自动同步使用两个**未加密的本机数据库**。暂停会停止采集。断开连接会清除钥匙串中的凭据，既有记录保留。请同时在 WeFlow 撤销授权。

[返回采集器目录](../../README.zh-CN.md)
