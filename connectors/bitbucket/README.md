# Bitbucket Cloud

Create a personal [Bitbucket API token](https://support.atlassian.com/bitbucket-cloud/docs/using-api-tokens/) with `read:user:bitbucket` and `read:pullrequest:bitbucket`. Enter the raw token and one repository as **workspace/repo-slug**. Bearer authentication requires no email.

Reads [your user UUID](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-users/) and up to 50 [pull requests](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-pullrequests/) authored by you, latest updates first. Saves repository UUID and slug, request number, title, state and update time. Includes open, merged and declined requests. Excludes descriptions, diffs, comments, links and reviewers.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/morework/morework.py) and [manifest](connector.json), install **Bitbucket Cloud** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

创建[个人 API 令牌](https://support.atlassian.com/bitbucket-cloud/docs/using-api-tokens/)，只选 `read:user:bitbucket` 和 `read:pullrequest:bitbucket`。输入令牌原文，另填一个仓库，格式为 **workspace/repo-slug**。Bearer 认证无需邮箱。

只读[本人 UUID](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-users/)和本人发起的最近更新的 50 条[拉取请求](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-pullrequests/)，覆盖开放、已合并和已拒绝的请求。保存仓库 UUID 和短名、请求编号、标题、状态及更新时间，跳过描述、代码差异、评论、链接和审核人。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/morework/morework.py)和[安装清单](connector.json)，安装 **Bitbucket Cloud** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
