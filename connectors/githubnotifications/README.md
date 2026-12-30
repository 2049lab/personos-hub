# GitHub Notifications

Every 15 minutes, check up to 50 recent notification threads you participated in or were mentioned in. A mention alone does not establish that you replied or reviewed a change. The Mac stores the token in Keychain.

Create a dedicated [personal access token (classic)](https://github.com/settings/tokens/new) with only the `notifications` scope. The [notifications endpoint](https://docs.github.com/en/rest/activity/notifications#list-notifications-for-the-authenticated-user) does not support fine-grained personal access tokens. This scope also permits marking threads as read. The collector sends only GET requests and leaves their read status unchanged.

Open **Connectors → PersonOS Hub**, select **GitHub → Participating notifications** (**GitHub Notifications** on older clients), review the [worker](../../shared/snapshots/services.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/services.md) · [Manifest](connector.json)

## 中文指南

每 15 分钟检查你参与或被提及的最近 50 个通知线程。仅被提及也会产生通知，不能据此认定你已回复或评审。Mac 将令牌存入钥匙串。

创建专用的[经典个人令牌（classic PAT）](https://github.com/settings/tokens/new)，只勾选 `notifications` 权限。[通知接口](https://docs.github.com/en/rest/activity/notifications#list-notifications-for-the-authenticated-user)不支持细粒度个人令牌。该权限也允许将通知标为已读。采集器只发送 GET 请求，保留原来的已读状态。

在「连接器 → PersonOS Hub」打开「GitHub → 参与的通知」（旧版为 GitHub Notifications），检查[插件代码](../../shared/snapshots/services.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/services.md) · [安装清单](connector.json)
