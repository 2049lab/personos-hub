[采集脚本](../../shared/snapshots/services.py) · [离线测试](../../shared/snapshots/test_services.py) · [其他工作应用](apps.md)

# 收藏、通知与工时

在「连接器」打开 PersonOS Hub，安装需要的服务，点「连接」后填入该服务的个人令牌。Mac 用钥匙串管理令牌。每个插件只向对应服务的官方接口发起只读请求。某些个人令牌也允许写入，请在服务端尽量缩小权限。

| 插件 | 凭证与范围 | 每次检查 |
| --- | --- | --- |
| Raindrop.io | 使用个人应用的访问令牌，[核对用户](https://developer.raindrop.io/v1/user/authenticated) | 从[最近 50 条收藏](https://developer.raindrop.io/v1/raindrops/multiple)中筛选自己创建的 HTTP、HTTPS 书签。保存标题、创建时间、去掉查询串和片段的链接、标签和笔记。不会打开链接 |
| GitHub Notifications | [通知 API](https://docs.github.com/en/rest/activity/notifications#list-notifications-for-the-authenticated-user) 需要 classic PAT 的 `notifications` 权限，不支持细粒度 PAT | 最近更新的 50 个本人参与或被提及的通知线程。保存仓库、标题、类型、原因、已读状态和更新时间。保留已读项，不会标为已读 |
| Toggl Track | 使用个人设置的 [API token](https://engineering.toggl.com/docs/authentication/) | [当前用户](https://engineering.toggl.com/docs/api/me/index.html)过去七天内已结束的工时。保存描述、起止时间和时长 |
| Clockify | 使用 [Clockify API key](https://docs.clockify.me/)，仅支持标准 `api.clockify.me` 服务 | 读取当前工作区本人过去七天的前 200 个已结束时段。保存描述、起止时间和时长 |
| Harvest | 使用 [Personal Access Token](https://help.getharvest.com/api-v2/authentication-api/authentication/authentication/)，自动核对登录用户和各账户中的成员 ID | 各 Harvest 账户最近七个 UTC 自然日内本人的[已结束工时](https://help.getharvest.com/api-v2/timesheets-api/timesheets/time-entries/)，每账户上限 200 条。保存项目、任务、工作日期、小时数、备注和更新时间。超过八个 Harvest 账户时停止，避免过量请求 |

## 重试与停止

每个服务按账号标识和上游记录 ID 更新同一条记录。短窗口可能漏掉两次检查之间的改动。导出不包含令牌、费率或客户资料字段，标题、书签笔记和工时备注仍可能含有个人或业务信息。

空结果、登录失效、账号与原文件不一致、重复 ID、限流或请求失败时保留上一次文件。已保存的记录不会随上游删除而自动消失。在「已安装」停用相应服务可停止采集，撤销令牌需要到原服务的账号设置。

## 离线验证

从仓库根目录运行 `python3.11 -IB shared/snapshots/test_services.py`。测试使用合成响应和临时目录，不需要真实账号。
