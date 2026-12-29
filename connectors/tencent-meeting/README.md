# Tencent Meeting

Look up recent and upcoming meetings, plus existing follow-ups explicitly assigned to you. Collection works without an AI client or a recording. A meeting entry describes a visible meeting and does not establish attendance.

## Connect

1. Install Node.js. Run the [official Tencent Meeting CLI](https://github.com/TencentCloud/tencentmeeting-cli/tree/v1.1.5) in Terminal on this Mac, authorize your own account in the browser and confirm that the Mac app can find Node and `tmeet`.

   ```sh
   npm install -g @tencentcloud/tmeet
   tmeet auth login
   tmeet auth status
   ```

2. In **Connectors → PersonOS Hub**, review the [reader](session_scope.py), [worker](../../shared/cnwork/cnwork.py) and [manifest](connector.json). Install **Tencent Meeting**, choose **Connect** and enter the exact `OpenId` from the last command. The CLI stores and [refreshes its own login](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/internal/auth/auth.go). PersonOS needs no token. CLI authorization may allow other operations. This worker only reads.

## Coverage

- [Ended meetings](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/skills/tmeet-skill/references/tmeet-meeting-list-ended.md) starting in the past seven days, up to three pages of 30. [Scheduled or ongoing meetings](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/skills/tmeet-skill/references/tmeet-meeting-list.md) from yesterday through the next seven days, up to three pages of 20. The CLI can omit meetings extending beyond the requested interval. The worker keeps the subject, start, available end and list status.
- Starting with the most recent ended meeting, the worker checks at most three distinct, fully transcoded recording files marked `can_view`. It reads only [existing structured action items](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/skills/tmeet-skill/references/tmeet-record-content.md) with an executor `openId` matching yours. Each file gets a separate note at the meeting start time with up to 20 distinct items. Such suggestions can be incomplete or mistaken. Missing items, access denial and unavailable files leave the meeting entry usable.
- No access requests, generation, transcripts, downloads or password attempts. The CLI can return extra meeting details in memory. The worker discards participant lists, recording URLs, join links, passwords, descriptions and full minutes. Identifiers are hashed. Subject and action text may contain sensitive names or links.

The Python worker runs with your Mac user permissions every 15 minutes while the app runs. It checks the current `OpenId` before reading and again before publishing. A mismatch or failed meeting list stops publication. Reauthorize with `tmeet auth login` when the session expires. Older records can remain after changes or deletions. Stop collection in **Installed**. Run `tmeet auth logout` to remove the shared CLI login. Saved records remain.

## 中文指南

可查询近期和即将开始的会议，以及已有的、明确分配给本人的会后待办。即使没有录制或 AI 客户端也能采集会议。会议列表只表示本人可见，不能据此确认实际参会。

1. 在这台 Mac 上安装 Node.js，在终端逐行执行上方三条[腾讯会议官方 CLI](https://github.com/TencentCloud/tencentmeeting-cli/tree/v1.1.5)命令，浏览器中用本人账号授权。确保 Mac 应用能找到 Node 和 `tmeet`。
2. 在「连接器 → PersonOS Hub」检查[读取代码](session_scope.py)、[运行代码](../../shared/cnwork/cnwork.py)和[安装清单](connector.json)，安装 **腾讯会议** 后点「连接」。原样填写最后一条命令显示的 `OpenId`。官方 CLI 自行管理登录并[刷新授权](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/internal/auth/auth.go)，PersonOS 无需令牌。CLI 授权可能包含其他操作，插件只执行读取。

[已结束会议](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/skills/tmeet-skill/references/tmeet-meeting-list-ended.md)限过去七天内开始的会议，最多三页，每页 30 场。[待开和进行中的会议](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/skills/tmeet-skill/references/tmeet-meeting-list.md)查询过去一天到未来七天，最多三页，每页 20 场。跨越时间窗口的会议可能被 CLI 略过。保存会议主题、开始时间、可见的结束时间及列表状态。

从最近结束的会议开始，每次最多检查三个已转码并标记 `can_view` 的不同录制文件。只读取[已有的结构化待办](https://github.com/TencentCloud/tencentmeeting-cli/blob/v1.1.5/skills/tmeet-skill/references/tmeet-record-content.md)，逐条核对执行人的 `openId`。每个文件按会议开始时间单独保存一条记录，最多 20 项本人待办，内容可能有错漏。没有待办、无权限或录制暂不可用时，会议记录仍可保存。

插件不会申请权限、生成纪要、读取逐字稿、下载录制或尝试密码。CLI 可能同时返回其他会议信息。插件不保存人员名单、录制地址、入会链接、密码、会议描述或完整纪要。标识以哈希值保存。主题和待办正文自身可能带有敏感姓名或链接。

Mac 应用运行时，Python 插件以当前用户权限每 15 分钟检查一次。读取前和写入前均核对 `OpenId`。账号变化或会议列表读取失败时本轮不写入。授权过期后可执行 `tmeet auth login` 重新登录。旧记录可能在会议变更或删除后保留。可在「已安装」停止采集，执行 `tmeet auth logout` 可移除本机共用的 CLI 登录，已保存的记录仍会保留。
