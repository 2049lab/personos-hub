<p align="center">
  <img width="100%" src="docs/images/hub.svg" alt="PersonOS Hub · 公开采集器目录">
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/PersonOS">PersonOS</a> &nbsp;·&nbsp;
  <a href="docs/develop.md#中文速览">开发采集器</a> &nbsp;·&nbsp;
  <a href="docs/format.md">协议 v1</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/personos-hub/issues/new?template=publish.yml">发布我的采集器</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.zh-CN.md">贡献指南</a>
</p>

## 选择采集器

在 [Mac 客户端](https://github.com/2049lab/PersonOS/tree/main)打开「连接器 → PersonOS Hub」。公开源已内置，也可以添加信任的 Git 仓库，或拖入[本地 ZIP](docs/format.md#installable-packages) 查看详情后安装。

[本机应用](#本机应用与目录) · [Git 项目](#git-项目) · [账号直连](#账号直连) · [文件导入](#文件导入) · [构建自己的市场](#构建自己的市场) · [采集目录](index.json)

<table>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/agent-sessions/README.md#中文指南"><img src="docs/images/agent-sessions.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Agent 会话</strong></a></p>
      <p>同步 Codex、Claude Code 等本机会话，也可以导入 ChatGPT 记录。
      <br><sub>Mac · 默认每 5 分钟同步</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/browser/README.md#中文指南"><img src="docs/images/browser.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>浏览器剪藏</strong></a></p>
      <p>将网页和选文存入本机，按需开启对话和新增书签的自动保存。
      <br><sub>Chrome 和 Dia · <a href="docs/browser-privacy.md#personos-浏览器扩展隐私政策">浏览器扩展隐私政策（0.5.2–0.5.3）</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/local-folder/README.md#中文指南"><img src="docs/images/local-folder.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>本地文件夹</strong></a></p>
      <p>跟踪选定文件夹里的变化，保存新增或修改的文档、图片和代码。
      <br><sub>Mac · 持续监听和定时补扫</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/app-activity/README.md#中文指南"><img src="docs/images/app-activity.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Mac 应用使用时长</strong></a></p>
      <p>在时间线查看每天使用各个前台应用的时长。
      <br><sub>Mac · 默认关闭</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-health/README.md#中文指南"><img src="docs/images/apple-health.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Apple 健康</strong></a></p>
      <p>在 iPhone 上选择允许读取的健康数据，开启同步后传到已配对的 Mac。
      <br><sub>iPhone · 前台定时同步</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-planner/README.md#中文指南"><img src="docs/images/apple-planner.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Apple 日历与提醒事项</strong></a></p>
      <p>同步所选日历的日程和所选清单的提醒事项。
      <br><sub>Mac · 开启后每 15 分钟同步</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/file-import/README.md#中文指南"><img src="docs/images/file-import.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>文件导入</strong></a></p>
      <p>保存前预览新增、更新和重复的记录。
      <br><sub>Mac · 单次导入</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/weflow/README.md#中文指南"><img src="docs/images/weflow.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>WeFlow</strong></a></p>
      <p>同步选定的微信会话，也可以导入 WeFlow 导出的聊天记录。
      <br><sub>Mac · 定时同步或单次导入</sub></p>
    </td>
  </tr>
</table>

采集会话和向外部应用分享摘录需要分别授权。[了解 Agent 访问与审批](connectors/agent-access/README.md)

## 从市场安装

使用[新版连接方式](docs/format.md#connection-forms-in-mac-build-22)和自建 GitLab，请将 **Mac 客户端升级到构建版本 22 或更高版本**。Python 插件以当前用户权限运行，请在安装前查看代码。

### 本机应用与目录

选定范围后，以下 13 个插件直接读取本机数据，无需云端令牌或重复导出。

| 来源 | 选择范围 |
| --- | --- |
| [Apple 备忘录](connectors/apple-notes/) · [Bear](connectors/bear/) | 一个未共享的备忘录文件夹，或一个精确匹配的 Bear 标签 |
| [Things](connectors/things/) | 一个 Things 3 项目的待办和完成记录 |
| [Zotero Local](connectors/zotero-local/) | 本机个人书目、作者、批注计数和已有的最近阅读时间 |
| [calibre](connectors/calibre/) | 私人书库、桌面阅读位置和批注计数 |
| [KOReader](connectors/koreader/) | 阅读统计所在目录或同步副本，按天和书统计 |
| [VNote TODO](connectors/vnote/) | 任务文件夹中的待办、截止日期和已完成任务 |
| [Gadgetbridge](connectors/gadgetbridge/) | 小米手环 1–6 的每日步数，需 Android 自动备份并镜像到 Mac |
| [Logseq](connectors/logseq/) | 文件图谱中的 Markdown 或 Org 日记、页面和任务状态 |
| [Obsidian](connectors/obsidian/) | 一个仓库里近期编辑的 Markdown 笔记 |
| [Cursor](connectors/cursor/) · [TRAE IDE](connectors/trae/) | 授权后自动配置本机钩子，接收各工作区的新对话 |
| [GitHub Copilot](connectors/copilot/) | Copilot CLI 或 VS Code 的本机会话目录 |

### Git 项目

[Git Activity](connectors/git-activity/README.md#中文指南) 每 15 分钟检查所选仓库，最多 12 个。Mac 构建版本 23 与 Git Activity 0.2 起，可同时匹配最多 5 个本人邮箱，筛选近期提交，包含尚未推送的工作。要同时查看云端协作记录，可在 **GitHub**、**GitLab** 或 **Bitbucket** 中单独授权。

默认连接 GitLab.com。使用 **自建 GitLab** 时，选择「自建 GitLab」，先填实例的 HTTPS 根地址，再填对应令牌。没有服务器选项时，请先升级 Mac 客户端。

### 账号直连

以下采集器在 PersonOS 运行时定时检查。多数每 15 分钟一次，知乎需确认计费提示，每 24 小时最多请求一次。首次连接可使用令牌、OAuth 或本机命令行工具的登录状态。思源笔记、简悦、Joplin 和 Anki 的网络权限仅用于访问 `127.0.0.1`，请保持对应的本机服务运行。

连接前请查看各插件的权限、采集上限和可能产生的 API 费用。测试使用模拟记录，真实账号的读取范围取决于套餐和组织权限。

[核对旧目录的 158 个入口](docs/coverage.zh-CN.md) · [查看执行权限](docs/format.md#installable-packages)

| 用途 | 采集器 |
| --- | --- |
| 自建服务 | [Audiobookshelf](connectors/audiobookshelf/) · [Memos](connectors/memos/) · [linkding](connectors/linkding/) · [Home Assistant](connectors/home-assistant/) |
| 学习、稍后读与社区 | [WaniKani](connectors/wanikani/) · [简悦](connectors/simpread/) · [V2EX 回复与提及提醒](connectors/v2ex/) |
| 办公与会议 · 本机 CLI | [飞书](connectors/feishu/) · [钉钉](connectors/dingtalk/) · [企业微信](connectors/wecom/) · [腾讯会议](connectors/tencent-meeting/) |
| 笔记与学习 · 本机 API | [思源笔记](connectors/siyuan/) · [Joplin](connectors/joplin/) · [Anki](connectors/anki/) |
| 清单与完成记录 | [滴答清单](connectors/dida/) · [TickTick](connectors/ticktick/) |
| 笔记与创作 | [语雀文档更新标题](connectors/yuque/) · [flomo（实验性）](connectors/flomo/) · [知乎](connectors/zhihu/) |
| 聊天与文件 | [Slack Live](connectors/slack-live/) · [Discord Live](connectors/discord-live/) · [Pushbullet](connectors/pushbullet/) |
| Microsoft 与 Zoho | [Microsoft 365](connectors/microsoft-365/) · [Zoho Mail & Calendar](connectors/zoho-office/) |
| Google Workspace | [Gmail](connectors/gmail/) · [Google Calendar](connectors/googlecalendar/) · [Google Drive 文件动态](connectors/googledrive/) · [Google Tasks](connectors/googletasks/) · [Google Contacts](connectors/googlecontacts/) · [Google Chat](connectors/googlechat/) · [Google Classroom](connectors/googleclassroom/) |
| Google 文档编辑 | [Google Docs](connectors/googledocs/) · [Google Sheets](connectors/googlesheets/) · [Google Slides](connectors/googleslides/) |
| 日程与会议 | [Cal.com](connectors/calcom/) · [Calendly](connectors/calendly/) · [Zoom 主持会议的计划时间](connectors/zoom/) · [Webex](connectors/webex/) · [Fathom](connectors/fathom/) · [Eventbrite](connectors/eventbrite/) |
| 日常任务 | [Todoist](connectors/todoist/) · [Trello](connectors/trello/) · [Asana](connectors/asana/) · [ClickUp](connectors/clickup/) · [monday.com](connectors/monday/) · [Wrike](connectors/wrike/) · [Dart](connectors/dart/) |
| 计划与习惯 | [Amazing Marvin](connectors/amazingmarvin/) · [Beeminder](connectors/beeminder/) · [Habitify](connectors/habitify/) · [Habitica](connectors/habitica/) |
| 代码与评审 | [GitHub](connectors/github/) · [GitHub Notifications](connectors/githubnotifications/) · [GitLab](connectors/gitlab/) · [Bitbucket Cloud](connectors/bitbucket/) · [Hugging Face](connectors/huggingface/) |
| 工单与值班 | [Linear](connectors/linear/) · [Jira](connectors/jira/) · [Sentry](connectors/sentry/) · [PagerDuty](connectors/pagerduty/) |
| 文档与协作 | [Notion](connectors/notion/) · [Confluence](connectors/confluence/) · [Airtable](connectors/airtable/) · [Figma](connectors/figma/) |
| 客户管理 | [Attio](connectors/attio/) · [Pipedrive](connectors/pipedrive/) · [Capsule CRM](connectors/capsulecrm/) |
| 阅读与研究 | [Readwise](connectors/readwise/) · [Readwise Reader](connectors/readwisereader/) · [Instapaper](connectors/instapaper/) · [Miniflux Hosting](connectors/miniflux/) · [Zotero](connectors/zotero/) |
| 书签与收藏 | [Raindrop.io](connectors/raindrop/) · [Karakeep Cloud](connectors/karakeep/) · [Linkhut](connectors/linkhut/) · [Pinboard](connectors/pinboard/) |
| 写作与发布 | [DEV.to](connectors/devto/) · [Mastodon.social](connectors/mastodon/) · [WordPress.com](connectors/wordpress/) |
| 音乐、影音与游戏 | [ListenBrainz](connectors/listenbrainz/) · [Bangumi](connectors/bangumi/) · [Lichess](connectors/lichess/) |
| 时间分配 | [RescueTime](connectors/rescuetime/) · [WakaTime](connectors/wakatime/) · [Harvest](connectors/harvest/) · [Toggl Track](connectors/toggl/) · [Clockify](connectors/clockify/) |
| 运动与健康 | [Hevy](connectors/hevy/) · [Exist](connectors/exist/) |
| 共同开支 | [Splitwise](connectors/splitwise/) |

### 补充记录

以下三项只提供有限的线索。在 Mac 上可按名称搜索，已安装的版本仍可使用。

| 来源 | 实际保存内容 |
| --- | --- |
| [Google Meet](connectors/googlemeet/) | 可见会议的空间标识和起止时间，无法确认本人是否出席 |
| [Dropbox](connectors/dropbox-live/) | 根目录文件名、标识和服务器修改时间，修改者可能是协作者 |
| [Box](connectors/box-live/) | 每个最近访问文件的名称、最后一种操作及时间，评论只记录动作 |

## 文件导入

<img src="docs/images/file-import.svg" width="20" height="20" align="absmiddle" alt=""> 按 <kbd>⌘</kbd> <kbd>I</kbd> 打开[文件导入](connectors/file-import/README.md#中文指南)，保存邮件、备忘录和日历前可预览新增、更新和重复的记录。

这些插件读取已导出的记录。要获取新记录，需要再次导出，或自行提供自动更新文件的程序。Slack 和 Discord 新消息可使用上方的频道直连。

[Telegram](connectors/telegram/) · [Slack](connectors/slack/) · [Discord](connectors/discord/) · [WhatsApp](connectors/whatsapp/) · [ChatGPT](connectors/chatgpt/) · [Claude](connectors/claude/)

[Spotify](connectors/spotify/) · [YouTube](connectors/youtube/) · [Chrome](connectors/chrome/) · [Safari](connectors/safari/) · [Strava](connectors/strava/)

### 按格式导入文件夹

在 Mac 插件市场安装后，为采集器选择一个专用文件夹。PersonOS 运行期间每分钟检查一次，仅读取该目录第一层中格式匹配的文件。你需要自行导出，采集器无需登录云账号或申请网络权限。

| 采集器 | 文件格式 | 导出来源示例 |
| --- | --- | --- |
| [邮件导出文件](connectors/mail-exports/README.md#中文指南) | EML · MBOX | Gmail、Outlook、Zoho Mail |
| [日历导出文件](connectors/calendar-exports/README.md#中文指南) | ICS | Google 日历、Outlook、Zoho 日历 |
| [通讯录导出文件](connectors/contact-exports/README.md#中文指南) | VCF · VCARD | Google 通讯录、Outlook、Zoho Mail |
| [笔记导出文件](connectors/note-exports/README.md#中文指南) | MD · MARKDOWN · ENEX | Notion、Google 文档、Evernote |
| [字幕与逐字稿](connectors/transcript-exports/README.md#中文指南) | VTT · SRT | Zoom、Microsoft Teams、Webex |
| [表格导出文件](connectors/table-exports/README.md#中文指南) | CSV · TSV | Google 表格、Excel、Todoist 等 |

## 定时任务

[定时任务采集器](connectors/task-feed/README.md#中文指南)接收已授权的命令行工具、Agent 或定时作业写入的结构化记录。凭据留在原工具中，PersonOS 每分钟检查一次专用文件夹。

## 自定义保留的记录

想只留邮件主题，或自动筛掉推广邮件？用一个 Python 函数编写[本地筛选规则](docs/customize.md#中文指南)，打包后在客户端安装 ZIP。登录和翻页沿用原采集器。Mac 构建版 24 支持连接预览及 Gmail、Microsoft 365 和 Zoho Office 收件箱的断点续传。

## 构建自己的市场

从本仓库根目录运行以下命令，生成一个独立的示例市场。可直接把目录加到客户端，也可以只分享打包好的插件。

```sh
python3.11 -IB scripts/connector.py init ../my-hub garden-log
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

[开发指南](docs/develop.md#中文速览) · [申请新采集器](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) · [反馈问题](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml)

## 贡献采集器

**[发布我的采集器](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml)** · 在自己的 GitHub 仓库发版，向 Hub 申请收录。你决定何时发布，Hub 维护者审核哪些版本进入默认市场。[发布指南](docs/publishing.md#中文指南)

改进社区采集器，请到发布者的仓库提 PR。改进官方采集器，可以直接[向 Hub 提 PR](https://github.com/2049lab/personos-hub/compare)。新增权限、扩大读取范围、调整记录标识或修改客户端协议，请先[讨论设计](https://github.com/2049lab/personos-hub/issues/new?template=design.yml)。

[中文贡献指南](CONTRIBUTING.zh-CN.md) · [清单规范](docs/format.md) · [评审与维护](docs/review.md#中文速览) · [自动检查](https://github.com/2049lab/personos-hub/actions/workflows/checks.yml)

---

[MIT 许可](LICENSE) · [第三方声明](docs/credits.md) · [旧版云账号](connectors/cloud-apps/README.md)
