# WaniKani

See which Japanese characters and words you keep missing. Each record tracks one subject with cumulative correct and incorrect counts for meaning and reading, when practiced. Its time is the [review statistic](https://docs.api.wanikani.com/20170710/#get-all-review-statistics) update time. Individual attempts and session durations are unavailable.

1. Create a dedicated [personal API token](https://www.wanikani.com/settings/personal_access_tokens) with read access only. Leave write permissions off.
2. In **Connectors → PersonOS Hub**, review the [manifest](connector.json), [entry point](collect.py) and [reader](wanikani.py). Install **WaniKani**, choose **Connect** and enter the token. Python runs with your Mac user permissions. PersonOS stores the token in Keychain.
3. Stop collection in **Installed** and revoke the token in WaniKani. Removing access or resetting progress upstream leaves saved records in PersonOS.

While running, the Mac checks every 15 minutes. It sends only HTTPS GET requests to `api.wanikani.com` using API revision `20170710`. Each check uses the following limits.

- `/v2/user` identifies the account by a hash of its UUID and provides [subscription limits](https://docs.api.wanikani.com/20170710/#respecting-subscription-restrictions). Changing the token or username retains the same subject IDs. The worker refuses to overwrite another account’s snapshot.
- `/v2/review_statistics` checks up to two pages of 500 entries updated in the past seven days. It selects the 100 most recently updated visible subjects with attempts **within those pages**. The API orders pages by creation time, so updates outside these limits may be missed.
- `/v2/subjects` looks up those IDs in the granted levels. Only the subject type and written characters are kept alongside the ID and personal counters. Image-only radicals use the ID. Hidden or inaccessible items are skipped. No course text, images, audio, username or raw account UUID is saved.

Repeated checks update the same subject record. Failed or empty checks publish nothing. If authorization expires, reconnect with a new token.

## 中文指南

回看日语学习中哪些字词经常出错。每个学习项保留一条记录，分别统计练过的释义和读音累计答对、答错多少次。时间取自[复习统计的更新时间](https://docs.api.wanikani.com/20170710/#get-all-review-statistics)。无法还原单次作答和学习时长。

1. 创建专用的 [WaniKani 个人 API 令牌](https://www.wanikani.com/settings/personal_access_tokens)，仅需读取权限，写入权限全部留空。
2. 在「连接器 → PersonOS Hub」核对[安装清单](connector.json)、[入口](collect.py)和[采集代码](wanikani.py)。安装 **WaniKani**，点击「连接」并粘贴令牌。Python 以当前 Mac 用户权限运行，令牌由本机钥匙串保管。
3. 停用时在「已安装」中停止采集，再到 WaniKani 撤销令牌。撤销授权或在来源端重置学习进度后，PersonOS 中已有记录会保留。

Mac 运行期间每 15 分钟检查一次。仅向 `api.wanikani.com` 发送 HTTPS GET 请求，使用 API 版本 `20170710`。

- `/v2/user` 用服务端账号 UUID 的哈希区分用户，并确认[订阅可访问的等级](https://docs.api.wanikani.com/20170710/#respecting-subscription-restrictions)。更换用户名或令牌不改变原有记录标识。插件拒绝覆盖另一账号的快照。
- `/v2/review_statistics` 筛选过去 7 天有更新的复习统计，最多读取前两页，每页 500 项。从这两页中选出最近更新、可见且有答题记录的 100 项。服务端按创建时间分页，超出范围的更新可能遗漏。
- `/v2/subjects` 在已获授权的等级内匹配学习项。仅保留学习项编号、类别、字形与个人统计，纯图片部首用编号标识。跳过隐藏或无权访问的项目，不保存课程正文、音视频、图片、用户名或原始账号 UUID。

重复采集会更新同一学习项。检查失败或没有可用记录时不写入。令牌失效后请用新令牌重新连接。
