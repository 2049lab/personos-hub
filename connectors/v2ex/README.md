# V2EX

See which V2EX topics triggered a reply or mention notification. The plugin saves the notification type, topic title when safe, time in UTC, a link rebuilt from the numeric topic ID and the notification ID. It discards reply text and sender details. Repeated checks reuse the same record. The account label is a digest of the member ID, so replacing a token for the same account keeps its history together.

1. Create a **regular** [personal access token](https://www.v2ex.com/settings/tokens) in V2EX. Copy it while it is visible. See [token lifetime and revocation](https://www.v2ex.com/help/personal-access-token).
2. In **PersonOS Hub** install **V2EX**, choose **Connect**, and paste only the token. The Mac stores it in Keychain. A token has broader permissions than this worker uses. Review the [manifest](connector.json), [reader](collect.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions.
3. Reconnect after expiration. To stop collection, disable the connector in **Installed** and revoke its token in V2EX. Saved records remain after disconnecting or removing a notification.

**What gets read.** Every 15 minutes while the Mac client runs, the worker makes at most two [V2EX API 2.0](https://www.v2ex.com/help/api) GET requests. It verifies the current member at `/api/v2/member` and checks only the newest page at `/api/v2/notifications`. The Bearer token goes to `www.v2ex.com` in the authorization header. No redirects or retries. A failed request, exhausted quota before the second request or mismatched recipient cancels the run.

**Limits and privacy.** V2EX returns profile details, notification headers and reply bodies together with the requested data. The worker discards sender details, raw HTML, message bodies, original links, query parameters and fragments. It makes no requests to topics or links. Titles may contain personal information. The worker shortens long titles and substitutes the topic number for titles resembling links or credentials. It recognizes Chinese and English reply and mention headers that link to a topic. Unrecognized formats, older pages and notifications arriving in bursts can be missed. It does not backfill history or delete notifications.

## 中文指南

查看最近哪些 V2EX 主题触发了回复或提及提醒。每条记录包含提醒类型、可安全保留的主题标题、UTC 时间、根据主题编号重新生成的链接和提醒编号，不保存回复正文或发件人资料。重复采集时复用同一条记录。账号标识由会员 ID 计算摘要，同一账号更换令牌后仍能接续原有记录。

1. 在 V2EX [令牌管理](https://www.v2ex.com/settings/tokens)中创建 **regular** 类型的个人访问令牌，在完整令牌可见期间复制。有效期和撤销方式见[官方帮助](https://www.v2ex.com/help/personal-access-token)。
2. 在 PersonOS Hub 安装 **V2EX**，点「连接」，只粘贴令牌。Mac 将令牌保存在钥匙串。令牌本身的权限比插件使用的范围更广。安装前可查看[清单](connector.json)、[读取逻辑](collect.py)及[写入逻辑](../../shared/snapshots/publish.py)。Python 以当前用户权限运行。
3. 令牌到期后重新连接。要停止采集，请在「已安装」中停用插件，并在 V2EX 撤销令牌。断开连接或删除站内提醒后，已保存的记录仍会保留。

**读取范围。** Mac 客户端运行时每 15 分钟检查一次，每轮最多发起两次 [V2EX API 2.0](https://www.v2ex.com/help/api) 的 GET 请求。先通过 `/api/v2/member` 核验当前会员，再读取 `/api/v2/notifications` 的最新一页。只在发给 `www.v2ex.com` 的请求授权头中使用令牌，不跟随重定向，不自动重试。请求失败、第二次请求前剩余额度为零，或任一提醒接收人不匹配时，整轮不写入。

**隐私与限制。** 接口返回的数据中包含个人资料、提醒标题和回复正文。插件会丢弃发件人资料、原始 HTML、正文、原链接、查询参数及定位片段，不访问主题或提醒中的链接。标题本身可能包含私人信息，过长的标题会截短，疑似含链接或凭据的标题会改为主题编号。插件只识别带主题链接的中英文回复和提及提醒，未识别的格式、较早页面及短时间内集中到达的消息可能遗漏。不回补历史，不删除站内提醒。
