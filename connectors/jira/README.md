# Jira

Sync up to 50 recently updated Jira Cloud issues currently assigned to you, including completed issues. Each record contains the issue key, summary, status and update time. No descriptions, comments or attachments are saved.

1. Create a Jira [scoped API token](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) with `read:jira-user` and `read:jira-work`. Find your site's [Cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/).
2. Review the [worker](../../shared/teamdocs/teamdocs.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Jira** in PersonOS Hub, choose **Connect**, then enter your Atlassian email, scoped token and Cloud ID. The host stores credentials in Keychain. Use the site UUID, without a URL.
3. Each run checks [your identity](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-myself/) and uses [enhanced JQL search](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/) through `api.atlassian.com`. The worker also verifies the assignee before saving.

Retries and edits reuse the site, account and issue IDs. A busy queue or search indexing delay can leave gaps. Failed requests save no batch. Reconnect to change sites or renew an expired token. Stop in **Installed** and revoke the token in Atlassian. Reassignment, deletion or disconnecting does not remove earlier records.

## 中文指南

定时同步 Jira Cloud 当前分配给本人、最近更新的 50 个事项，包括已完成项。保存事项编号、摘要、状态和更新时间，不保存描述、评论或附件。

1. 创建 Jira [限定权限的 API 令牌](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)，授予 `read:jira-user` 和 `read:jira-work`。查找站点的 [Cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/)。
2. 检查[代码](../../shared/teamdocs/teamdocs.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Jira**，点「连接」，填写 Atlassian 邮箱、令牌及站点的 Cloud ID（UUID，不填网址）。宿主将凭据存入钥匙串。
3. 每次通过 `api.atlassian.com` 查询当前账号及[分配给本人的事项](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/)，写入前再次核对经办人。

同一站点和账号按事项 ID 去重，编辑沿用原 ID。更新频繁或索引延迟可能导致漏采。请求失败不写入。切换站点或令牌过期时重新连接。在「已安装」停用并在 Atlassian 撤销令牌。转派、删除或断开连接后，已保存的记录仍会保留。
