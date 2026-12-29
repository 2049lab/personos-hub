# Audiobookshelf

Save your own recent audiobook and podcast listening sessions from a trusted Audiobookshelf server. Requires PersonOS for Mac build 22 or later. Tested offline with synthetic API responses.

## Connect

1. Ask your server administrator to create a dedicated [API key](https://audiobookshelf.org/docs/documentation/server-management/api-keys/) in **Settings → Users → API Keys** for **your own listener account**. A key inherits that account's permissions. Avoid shared accounts and administrator keys.
2. In **Connectors → PersonOS Hub**, review the [reader](account_scope.py), [HTTPS client](../../shared/instances/endpoint.py) and [manifest](connector.json). Install **Audiobookshelf** and choose **Connect**.
3. In the server field (the account field on older clients), enter the exact trusted HTTPS base URL, such as `https://listen.example.org/abs`. Retain the server port and deployment path if needed. Omit `/api`, query parameters and fragments. Paste the key alone in the token field. Your Mac must trust the server's TLS certificate.

The key is stored in Keychain and sent only in the Authorization header. The worker runs with your local permissions, uses GET only and follows no redirects. Enter the address carefully because it determines which server receives the key.

## What is saved

Every 15 minutes while PersonOS runs, the worker checks [your account](https://api.audiobookshelf.org/#get-your-user) before and after requesting [your listening sessions](https://api.audiobookshelf.org/#get-your-listening-sessions). Each session must belong to that account. It checks up to three pages of 50 sessions in the server's most recently updated order and saves only sessions that started within the past 30 days and have positive listening time.

A record contains the title, media type, session start time and seconds listened as reported in `timeListening`. Podcasts can include both show and episode titles. A session may still be in progress. The worker ignores track length, playback position, IP addresses, device details, descriptions, files, bookmarks and other account details. No media is downloaded. Titles may reveal private interests.

Hashes of the server, deployment path, listener and session IDs keep repeated checks and key rotations from duplicating a session. Progress changes update the record. Older sessions outside the window may be missed. An account change, inconsistent pagination or a request failure cancels the run. Stop in **Installed** and have the administrator revoke the key. Saved records remain after stopping or deleting upstream history.

[Server paging logic](https://github.com/advplyr/audiobookshelf/blob/master/server/controllers/MeController.js) · [Offline tests](../../tests/test_audiobookshelf.py)

## 中文指南

从可信的 Audiobookshelf 实例持续采集本人收听有声书和播客的记录。需要 PersonOS Mac 构建号 22 或更高版本。目前只使用合成数据离线验证。

### 连接

1. 请服务器管理员在「设置 → 用户 → API Keys」为**本人收听账号**创建专用 [API 密钥](https://audiobookshelf.org/docs/documentation/server-management/api-keys/)。密钥继承该账号的权限，请避免使用共享账号或管理员密钥。
2. 在「连接器 → PersonOS Hub」查看[采集代码](account_scope.py)、[HTTPS 客户端](../../shared/instances/endpoint.py)和[安装清单](connector.json)，安装 **Audiobookshelf** 后点「连接」。
3. 在实例地址栏（老版本的账号栏）填写可信实例的 HTTPS 根地址，例如 `https://listen.example.org/abs`。有自定义端口和部署子路径时请保留，去掉 `/api`、查询参数和片段。在令牌栏只粘贴密钥。Mac 必须能验证服务器的 TLS 证书。

请核对地址，它决定密钥发送给哪台服务器。密钥保存在本机钥匙串中，仅通过授权请求头发送。插件以当前用户权限运行，只发起 GET 请求，不跟随重定向。

### 采集范围

PersonOS 运行期间每 15 分钟检查一次。在读取[本人收听会话](https://api.audiobookshelf.org/#get-your-listening-sessions)前后核对[当前账号](https://api.audiobookshelf.org/#get-your-user)，逐条校验会话归属。按最近更新时间检查最多三页，每页 50 条。只保存近 30 天内开始且收听时长大于零的会话。

保存标题、媒体类型、开始时间和服务器 `timeListening` 字段记录的收听秒数。播客可同时包含节目名和单集标题。正在播放的会话也可能出现。忽略媒体总时长、播放位置、IP 地址、设备详情、内容简介、文件、书签及其他账号资料，不下载媒体。标题本身可能透露个人兴趣。

按实例地址、部署路径、用户 ID 和会话 ID 的哈希结果去重。重复采集或更换密钥时沿用原记录，后续收听时长可更新。超出窗口的会话可能遗漏。账号变化、分页不一致或请求失败时本轮不写入。在「已安装」中停止采集，并请管理员撤销密钥。停用或删除上游历史不会清除已经保存的记录。

[服务端分页逻辑](https://github.com/advplyr/audiobookshelf/blob/master/server/controllers/MeController.js) · [离线测试](../../tests/test_audiobookshelf.py)
