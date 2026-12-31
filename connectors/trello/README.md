# Trello

Trello is no longer available for installation from the default PersonOS Hub. In our connection checks, Atlassian rejected the read-only authorization request. The available grant included four write permissions that this collector does not need.

This directory retains the [manifest](connector.json), [collection preview](disclosure.json) and [REST worker](../../shared/snapshots/apps.py) for existing installations and regression tests. The worker reads unarchived cards where you are a member. Records include the title, up to 4,096 characters of the description, card link, latest activity time, completion status and due date when present.

If you already have Trello installed, use **Installed** to stop collection or remove the plugin. Revoke any remaining service access in your provider account. Previously saved records remain in PersonOS.

## 中文指南

Trello 已从 PersonOS 默认市场下架。接入测试中，Atlassian 拒绝了只读授权请求，可用的授权方案包含采集卡片用不到的 4 项写入权限。

此目录保留[安装清单](connector.json)、[采集预览](disclosure.json)和 [REST 采集器](../../shared/snapshots/apps.py)，供旧版安装和回归测试使用。采集器读取你是成员的未归档卡片，记录包括标题、说明前 4,096 字、卡片链接、最近活动时间、完成状态和已有的截止日期。

已安装用户可在「已安装」中停止采集或卸载插件，并在服务端账号中撤销授权。已保存的记录会保留在 PersonOS。
