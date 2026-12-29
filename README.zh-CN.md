<p align="center">
  <img width="100%" src="docs/images/hub.svg" alt="PersonOS Hub · 公开采集器目录">
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/PersonOS">PersonOS</a> &nbsp;·&nbsp;
  <a href="index.json">采集目录</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md">贡献指南</a>
</p>

## 选择采集器

在[支持市场的 Mac 客户端](https://github.com/2049lab/PersonOS/tree/feat/personos-hub)打开「连接器 → PersonOS Hub」。公开源已内置，也可以自行添加 Git 仓库，或拖入[本地 ZIP](docs/format.md#installable-packages) 查看详情。单次导入请按 <kbd>⌘</kbd> <kbd>I</kbd>。

<table>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/agent-sessions/README.md#中文指南"><img src="docs/images/agent-sessions.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Agent 会话</strong></a></p>
      <p>同步 Codex、Claude Code 等本机会话，也可以导入 ChatGPT 记录。
      <br><sub>Mac · 默认每 5 分钟同步</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/browser/README.md#中文指南"><img src="docs/images/browser.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>浏览器剪藏</strong></a></p>
      <p>在 Chrome 和 Dia 剪藏网页，按需开启对话保存和指定站点的访问记录。
      <br><sub>浏览器 · 手动或自动</sub></p>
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

### 本地 Git 仓库

在新版 Mac 市场打开 **GitHub**、**GitLab** 或 **Bitbucket**，可以分别开启云端协作记录和本地提交。只用本地仓库时搜索「Git」。三个入口共用同一份本地仓库选择。[Git Activity](connectors/git-activity/README.md#中文指南) 每 15 分钟检查所选的本地仓库，最多可选 12 个。按作者邮箱筛选近期提交，包含尚未推送的工作。无需登录托管平台或导出文件。回看范围与仓库限制见采集器指南。

### 账号直连

以下 74 个安装包支持授权后定时读取。Mac 运行期间默认每 15 分钟检查一次，无需反复导出文件。首次连接可能需要令牌、OAuth 应用或已登录的命令行工具。各服务的读取范围和条数上限见对应指南。已做离线测试，尚未逐个验证真实账号。

[按旧目录逐项核对 158 个入口](docs/coverage.zh-CN.md) · [了解插件执行权限](docs/format.md#installable-packages)

| 用途 | 采集器 |
| --- | --- |
| 聊天与文件 | [Slack Live](connectors/slack-live/) · [Discord Live](connectors/discord-live/) · [Box Live](connectors/box-live/) · [Dropbox Live](connectors/dropbox-live/) · [Pushbullet](connectors/pushbullet/) |
| Microsoft 与 Zoho | [Microsoft 365](connectors/microsoft-365/) · [Zoho Mail & Calendar](connectors/zoho-office/) |
| Google Workspace | [Gmail](connectors/gmail/) · [Google Calendar](connectors/googlecalendar/) · [Google Drive](connectors/googledrive/) · [Google Tasks](connectors/googletasks/) · [Google Contacts](connectors/googlecontacts/) · [Google Chat](connectors/googlechat/) · [Google Meet](connectors/googlemeet/) · [Google Classroom](connectors/googleclassroom/) · [Google Docs](connectors/googledocs/) · [Google Sheets](connectors/googlesheets/) · [Google Slides](connectors/googleslides/) |
| 日程与会议 | [Cal.com](connectors/calcom/) · [Calendly](connectors/calendly/) · [Zoom](connectors/zoom/) · [Webex](connectors/webex/) · [Fathom](connectors/fathom/) · [Eventbrite](connectors/eventbrite/) |
| 日常任务 | [Todoist](connectors/todoist/) · [Trello](connectors/trello/) · [Asana](connectors/asana/) · [ClickUp](connectors/clickup/) · [monday.com](connectors/monday/) · [Wrike](connectors/wrike/) · [Dart](connectors/dart/) |
| 计划与习惯 | [Amazing Marvin](connectors/amazingmarvin/) · [Beeminder](connectors/beeminder/) · [Habitify](connectors/habitify/) · [Habitica](connectors/habitica/) |
| 开发与值班 | [GitHub](connectors/github/) · [GitHub Notifications](connectors/githubnotifications/) · [GitLab](connectors/gitlab/) · [Bitbucket Cloud](connectors/bitbucket/) · [Linear](connectors/linear/) · [Jira](connectors/jira/) · [Sentry](connectors/sentry/) · [PagerDuty](connectors/pagerduty/) · [Hugging Face](connectors/huggingface/) |
| 文档与协作 | [Notion](connectors/notion/) · [Confluence](connectors/confluence/) · [Airtable](connectors/airtable/) · [Figma](connectors/figma/) · [Attio](connectors/attio/) · [Pipedrive](connectors/pipedrive/) · [Capsule CRM](connectors/capsulecrm/) |
| 阅读与研究 | [Readwise](connectors/readwise/) · [Readwise Reader](connectors/readwisereader/) · [Instapaper](connectors/instapaper/) · [Miniflux Hosting](connectors/miniflux/) · [Zotero](connectors/zotero/) |
| 书签与收藏 | [Raindrop.io](connectors/raindrop/) · [Karakeep Cloud](connectors/karakeep/) · [Linkhut](connectors/linkhut/) · [Pinboard](connectors/pinboard/) |
| 写作与发布 | [DEV.to](connectors/devto/) · [Mastodon.social](connectors/mastodon/) · [WordPress.com](connectors/wordpress/) |
| 音乐、影音与游戏 | [ListenBrainz](connectors/listenbrainz/) · [Bangumi](connectors/bangumi/) · [Lichess](connectors/lichess/) |
| 时间分配 | [RescueTime](connectors/rescuetime/) · [WakaTime](connectors/wakatime/) · [Harvest](connectors/harvest/) · [Toggl Track](connectors/toggl/) · [Clockify](connectors/clockify/) |
| 运动与健康 | [Hevy](connectors/hevy/) · [Exist](connectors/exist/) |
| 共同开支 | [Splitwise](connectors/splitwise/) |

## 文件导入

<img src="docs/images/file-import.svg" width="20" height="20" align="absmiddle" alt=""> 使用[文件导入](connectors/file-import/README.md#中文指南)保存邮件、备忘录和日历时，可先预览新增、更新和重复的记录。

这些插件读取已导出的记录。要获取新记录，需要再次导出，或自行提供自动更新文件的程序。Slack 和 Discord 新消息可使用上方的频道直连。Python 插件以当前用户权限运行，安装前请审查代码。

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

## 构建自己的市场

从本仓库根目录运行以下命令，生成一个独立的示例市场。可直接把目录加到客户端，也可以只分享打包好的插件。

```sh
python3 -IB scripts/connector.py init ../my-hub garden-log
python3 -IB scripts/connector.py check ../my-hub
python3 -IB scripts/connector.py pack ../my-hub garden-log
```

[开发指南](docs/develop.md) · [申请新采集器](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) · [反馈问题](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml)

## 贡献采集器

参考[文件导入清单](connectors/file-import/connector.json)，说明什么事件会触发采集、保存哪些记录，以及用户如何停止。用虚构数据验证重试和撤销。

[开发指南](CONTRIBUTING.md) · [清单规范](docs/format.md) · [自动检查](https://github.com/2049lab/personos-hub/actions/workflows/checks.yml)

---

[MIT 许可](LICENSE) · [第三方声明](docs/credits.md) · [旧版云账号](connectors/cloud-apps/README.md)
