[PersonOS Hub](../README.zh-CN.md) · [原请求逐项记录](../connectors/cloud-apps/review.md)

# 旧目录复核

逐项对照旧版的 158 份云服务定义与当前公开安装包。原配置大多用于账号授权和预览。这里按能否在授权后自动读取个人记录重新判断。测试使用合成响应，尚未逐个连接真实账号。权限、地区、数量上限和停止方式见各插件说明。

| 旧入口的处理 | 数量 | 口径 |
| --- | ---: | --- |
| 已有直连实现 | 57 | 已有可安装的账号采集路径，范围以说明为准 |
| 共用已有实现 | 3 | 机器人或重复授权入口，不重复计数 |
| 仅保留文件导入 | 2 | 不能持续自动取数 |
| 仍未接入 | 96 | 下表逐项说明待验证或需补足的部分 |

[当前账号直连目录](../README.zh-CN.md#账号直连)按清单中的 `network` 权限维护，包含通过本机 CLI 登录的服务和访问本机接口的插件。一个 Microsoft 365 插件覆盖多个旧入口，许多新插件也没有对应的旧入口，因此两种数字不能相加。

## 新增连接方式

本轮新增 7 个使用网络权限的采集器，包括 Memos、linkding、Home Assistant、简悦、V2EX、Audiobookshelf 和 WaniKani。另有 6 个只读选定目录的采集器，包括 Zotero Local、calibre、KOReader、Logseq、VNote TODO 和 Gadgetbridge。异机使用 KOReader 或 Gadgetbridge 时，需要先配置自动同步。详见[当前采集器目录](../README.zh-CN.md)。

构建版本 22 首批 19 个定时采集器使用 [Mac 客户端构建版本 22 新增的连接方式](format.md#connection-forms-in-mac-build-22)。只有 TickTick 对应旧目录中此前未接入的入口。

| 连接方式 | 采集范围 |
| --- | --- |
| 个人令牌 | [滴答清单](../connectors/dida/) 和 [TickTick](../connectors/ticktick/) 各自读取当前待办和近七天的任务完成记录 |
| 知识与写作 | [语雀](../connectors/yuque/) 读取指定知识库中本人最近编辑的文档标题，[知乎](../connectors/zhihu/) 读取本人发布的内容摘要，[flomo](../connectors/flomo/) 通过 MCP 检索近期笔记 |
| 本机 CLI 登录 | [飞书](../connectors/feishu/)、[钉钉](../connectors/dingtalk/) 和 [企业微信](../connectors/wecom/) 读取日程与待办，[腾讯会议](../connectors/tencent-meeting/) 读取会议安排、历史会议及可见的本人会后待办 |
| 本机 API | [思源笔记](../connectors/siyuan/)、[Joplin](../connectors/joplin/) 和 [Anki](../connectors/anki/) 仅连接本机服务，按指定笔记本或牌组采集 |
| 本机应用 | [Apple 备忘录](../connectors/apple-notes/) 选私有文件夹，[Bear](../connectors/bear/) 选标签，[Things](../connectors/things/) 选项目 |
| 选定目录 | [Obsidian](../connectors/obsidian/) 读笔记仓库，[Cursor](../connectors/cursor/) 和 [TRAE IDE](../connectors/trae/) 读钩子启用后保存的新对话，[GitHub Copilot](../connectors/copilot/) 读本机会话目录 |

前四组共 12 个包，列入账号直连目录。后两组共 7 个包，无需网络权限。各包定时读取限定范围内的记录，可能漏掉窗口之外的变化。安装、授权和首次成功同步是三个独立状态。

## 已实现直连

| 旧入口 | 旧版预览 | 现在的处理 |
| --- | --- | --- |
| [Airtable](../connectors/cloud-apps/providers/airtable.json) | 数据库 | [Airtable](../connectors/airtable/README.md) · 指定表近期新建的记录 |
| [Asana](../connectors/cloud-apps/providers/asana.json) | 工作区 | [Asana](../connectors/asana/README.md) · 本人负责的任务 |
| [Attio](../connectors/cloud-apps/providers/attio.json) | 对象类型 | [Attio](../connectors/attio/README.md) · 指定工作区成员的个人任务 |
| [Bitbucket](../connectors/cloud-apps/providers/bitbucket.json) | 工作区 | [Bitbucket Cloud](../connectors/bitbucket/README.md) · 单仓库本人发起的拉取请求 |
| [Box](../connectors/cloud-apps/providers/box.json) | 我的资料 | [Box Live](../connectors/box-live/README.md) · 最近访问的项目 |
| [Cal](../connectors/cloud-apps/providers/cal.json) | 日程类型 | [Cal.com](../connectors/calcom/README.md) · 本人主持的预约 |
| [Calendly](../connectors/cloud-apps/providers/calendly.json) | 可预约的会议类型 | [Calendly](../connectors/calendly/README.md) · 个人日程 |
| [Capsule CRM](../connectors/cloud-apps/providers/capsule_crm.json) | 我的资料 | [Capsule CRM](../connectors/capsulecrm/README.md) · 本人负责的任务 |
| [ClickUp](../connectors/cloud-apps/providers/clickup.json) | 空间 | [ClickUp](../connectors/clickup/README.md) · 本人负责的任务 |
| [Confluence](../connectors/cloud-apps/providers/confluence.json) | 空间 | [Confluence](../connectors/confluence/README.md) · 本人创建的页面标题和片段 |
| [Dart](../connectors/cloud-apps/providers/dart.json) | 任务 | [Dart](../connectors/dart/README.md) · 本人负责的任务 |
| [Discord](../connectors/cloud-apps/providers/discord.json) | 服务器 | [Discord Live](../connectors/discord-live/README.md) · 已授权机器人的指定服务器频道 |
| [Dropbox](../connectors/cloud-apps/providers/dropbox.json) | 文件名 | [Dropbox Live](../connectors/dropbox-live/README.md) · 授权根目录文件 |
| [Eventbrite](../connectors/cloud-apps/providers/eventbrite.json) | 组织 | [Eventbrite](../connectors/eventbrite/README.md) · 个人活动订单 |
| [Exist](../connectors/cloud-apps/providers/exist.json) | 我的资料 | [Exist](../connectors/exist/README.md) · 近期个人指标 |
| [Fathom](../connectors/cloud-apps/providers/fathom.json) | 会议 | [Fathom](../connectors/fathom/README.md) · 本人录制的会议摘要 |
| [Figma](../connectors/cloud-apps/providers/figma.json) | 我的资料 | [Figma](../connectors/figma/README.md) · 指定文件评论 |
| [GitHub](../connectors/cloud-apps/providers/github.json) | 仓库 | [GitHub](../connectors/github/README.md) · 本人创建或被分配的 Issue 和 PR |
| [GitLab](../connectors/cloud-apps/providers/gitlab.json) | 项目 | [GitLab](../connectors/gitlab/README.md) · GitLab.com 或自建 HTTPS 实例上分配给本人的 Issue，以及本人发起或被指定评审的合并请求 |
| [Gmail](../connectors/cloud-apps/providers/gmail.json) | 收件箱邮件标题 | [Gmail](../connectors/gmail/README.md) · 收件箱主题、发件人和时间 |
| [Google Classroom](../connectors/cloud-apps/providers/google_classroom.json) | 课程 | [Google Classroom](../connectors/googleclassroom/README.md) · 指定课程的已发布作业 |
| [Google Calendar](../connectors/cloud-apps/providers/googlecalendar.json) | 日程 | [Google Calendar](../connectors/googlecalendar/README.md) · 未来两周主日历 |
| [Google Docs](../connectors/cloud-apps/providers/googledocs.json) | 文档标题 | [Google Docs](../connectors/googledocs/README.md) · 一个文档首个标签的顶层文字 |
| [Google Drive](../connectors/cloud-apps/providers/googledrive.json) | 文件名 | [Google Drive](../connectors/googledrive/README.md) · 文件元数据 |
| [Google Meet](../connectors/cloud-apps/providers/googlemeet.json) | 会议 | [Google Meet](../connectors/googlemeet/README.md) · 可见的会议起止时间，不能推断出席 |
| [Google Sheets](../connectors/cloud-apps/providers/googlesheets.json) | 电子表格 | [Google Sheets](../connectors/googlesheets/README.md) · 指定单元格范围 |
| [Google Slides](../connectors/cloud-apps/providers/googleslides.json) | 无样例 | [Google Slides](../connectors/googleslides/README.md) · 指定文件的顶层形状文字 |
| [Google Tasks](../connectors/cloud-apps/providers/googletasks.json) | 任务清单 | [Google Tasks](../connectors/googletasks/README.md) · 尚未完成的任务 |
| [Harvest](../connectors/cloud-apps/providers/harvest.json) | 项目 | [Harvest](../connectors/harvest/README.md) · 个人工时 |
| [Hugging Face](../connectors/cloud-apps/providers/hugging_face.json) | 每日论文 | [Hugging Face](../connectors/huggingface/README.md) · 个人收藏集 |
| [Jira](../connectors/cloud-apps/providers/jira.json) | 项目 | [Jira](../connectors/jira/README.md) · 分配给本人的工作项 |
| [Linear](../connectors/cloud-apps/providers/linear.json) | 任务 | [Linear](../connectors/linear/README.md) · 本人工单 |
| [Linkhut](../connectors/cloud-apps/providers/linkhut.json) | 书签 | [Linkhut](../connectors/linkhut/README.md) · 近期书签 |
| [Microsoft 365](../connectors/cloud-apps/providers/microsoft_365.json) | 我的资料 | [Microsoft 365](../connectors/microsoft-365/README.md) · 按需勾选八类摘要，统一登录 |
| [Microsoft Planner](../connectors/cloud-apps/providers/microsoft_planner.json) | 我的计划 | [Microsoft 365](../connectors/microsoft-365/README.md) · 分配给本人的任务 |
| [Microsoft Teams](../connectors/cloud-apps/providers/microsoft_teams.json) | 我的资料 | [Microsoft 365](../connectors/microsoft-365/README.md) · 指定聊天的文字，限工作或学校账号 |
| [Microsoft To Do](../connectors/cloud-apps/providers/microsoft_todo.json) | 任务清单 | [Microsoft 365](../connectors/microsoft-365/README.md) · 默认列表任务 |
| [Monday](../connectors/cloud-apps/providers/monday.json) | 工作区 | [monday.com](../connectors/monday/README.md) · 一个看板的人员列 |
| [Notion](../connectors/cloud-apps/providers/notion.json) | 最近查看的页面 | [Notion](../connectors/notion/README.md) · 共享给集成的页面摘要 |
| [OneDrive](../connectors/cloud-apps/providers/one_drive.json) | 云盘 | [Microsoft 365](../connectors/microsoft-365/README.md) · 根目录文件名和修改时间 |
| [Microsoft OneNote](../connectors/cloud-apps/providers/onenote.json) | 笔记页面 | [Microsoft 365](../connectors/microsoft-365/README.md) · 页面标题和时间 |
| [Outlook](../connectors/cloud-apps/providers/outlook.json) | 收件箱邮件标题 | [Microsoft 365](../connectors/microsoft-365/README.md) · 收件箱主题、发件人和日程 |
| [PagerDuty](../connectors/cloud-apps/providers/pagerduty.json) | 事件 | [PagerDuty](../connectors/pagerduty/README.md) · 美国区本人未解决事件 |
| [Pipedrive](../connectors/cloud-apps/providers/pipedrive.json) | 销售流程 | [Pipedrive](../connectors/pipedrive/README.md) · 本人负责的活动 |
| [Pushbullet](../connectors/cloud-apps/providers/pushbullet.json) | 会话 | [Pushbullet](../connectors/pushbullet/README.md) · 本人发给自己的文字和链接 |
| [Sentry](../connectors/cloud-apps/providers/sentry.json) | 组织 | [Sentry](../connectors/sentry/README.md) · 指定组织分配给我的问题 |
| [Slack](../connectors/cloud-apps/providers/slack.json) | 公开频道 | [Slack Live](../connectors/slack-live/README.md) · 获准频道的近期消息 |
| [Splitwise](../connectors/cloud-apps/providers/splitwise.json) | 支出分类 | [Splitwise](../connectors/splitwise/README.md) · 个人参与的分账和本人份额 |
| [TickTick](../connectors/cloud-apps/providers/ticktick.json) | 项目 | [TickTick](../connectors/ticktick/README.md) · 当前待办和近七天的完成记录。共享清单只保留明确分配给本人的任务 |
| [Todoist](../connectors/cloud-apps/providers/todoist.json) | 项目 | [Todoist](../connectors/todoist/README.md) · 本人负责的任务 |
| [Trello](../connectors/cloud-apps/providers/trello.json) | 看板 | [Trello](../connectors/trello/README.md) · 本人参与的卡片 |
| [WakaTime](../connectors/cloud-apps/providers/wakatime.json) | 目标 | [WakaTime](../connectors/wakatime/README.md) · 本人一周编程时长与语言分布 |
| [Webex](../connectors/cloud-apps/providers/webex.json) | 团队 | [Webex](../connectors/webex/README.md) · 本人主持的已结束会议 |
| [Wrike](../connectors/cloud-apps/providers/wrike.json) | 账号 | [Wrike](../connectors/wrike/README.md) · 本人负责的任务 |
| [Zoho Calendar](../connectors/cloud-apps/providers/zoho_calendar.json) | 日历 | [Zoho Mail & Calendar](../connectors/zoho-office/README.md) · 美国区默认日历 |
| [Zoho Mail](../connectors/cloud-apps/providers/zoho_mail.json) | 书签 | [Zoho Mail & Calendar](../connectors/zoho-office/README.md) · 美国区主邮箱、个人任务与笔记 |
| [Zoom](../connectors/cloud-apps/providers/zoom.json) | 会议 | [Zoom](../connectors/zoom/README.md) · 本人主持的预定会议 |

## 重复入口

| 旧入口 | 旧版预览 | 现在的处理 |
| --- | --- | --- |
| [Discord Bot](../connectors/cloud-apps/providers/discordbot.json) | 服务器 | [Discord Live](../connectors/discord-live/README.md) · 共用授权范围，不计为新插件 |
| [Google Super](../connectors/cloud-apps/providers/googlesuper.json) | Google Contacts 联系人姓名 | [Google Contacts](../connectors/googlecontacts/README.md) · 共用授权范围，不计为新插件 |
| [Slackbot](../connectors/cloud-apps/providers/slackbot.json) | 公开频道 | [Slack Live](../connectors/slack-live/README.md) · 共用授权范围，不计为新插件 |

## 需要自行导出

| 旧入口 | 旧版预览 | 现在的处理 |
| --- | --- | --- |
| [WhatsApp](../connectors/cloud-apps/providers/whatsapp.json) | 商务账号消息模板 | [WhatsApp](../connectors/whatsapp/README.md) · 只处理用户自行导出的记录 |
| [YouTube](../connectors/cloud-apps/providers/youtube.json) | 我的频道 | [YouTube](../connectors/youtube/README.md) · 只处理用户自行导出的记录 |

## 仍未接入

| 旧入口 | 旧版预览 | 现在的处理 |
| --- | --- | --- |
| [Aircall](../connectors/cloud-apps/providers/aircall.json) | 团队 | 按通话参与人限定范围，再处理号码和录音权限 |
| [Apaleo](../connectors/cloud-apps/providers/apaleo.json) | 酒店 | 酒店清单没有个人入住或预订记录 |
| [Basecamp](../connectors/cloud-apps/providers/basecamp.json) | 聊天室 | 需要选项目、聊天室和消息范围，再校验 OAuth 续期 |
| [Blackbaud](../connectors/cloud-apps/providers/blackbaud.json) | 无样例 | 原来没有读取配置，先选具体产品和个人记录 |
| [Boldsign](../connectors/cloud-apps/providers/boldsign.json) | 文档 | 需按签收人限定签署事件，排除未授权的合同内容 |
| [Canva](../connectors/cloud-apps/providers/canva.json) | 设计文件 | 需确认本人设计的版本和编辑时间，排除团队共享目录 |
| [Contentful](../connectors/cloud-apps/providers/contentful.json) | 空间 | 需选空间和环境，再按编辑人过滤内容修改 |
| [Crowdin](../connectors/cloud-apps/providers/crowdin.json) | 项目 | 需把项目里的翻译贡献归属到本人和时间 |
| [Daytona](../connectors/cloud-apps/providers/daytona.json) | 沙箱 | 沙箱列表不代表本人的开发会话 |
| [Dialpad](../connectors/cloud-apps/providers/dialpad.json) | 受众 | 受众列表缺少本人参与的通话 |
| [Dub](../connectors/cloud-apps/providers/dub.json) | 链接 | 工作区短链需按创建人筛选，避免采集访客数据 |
| [Dynamics 365](../connectors/cloud-apps/providers/dynamics365.json) | 预约 | 需配置租户和环境，再校验本人参与的预约 |
| [Excel](../connectors/cloud-apps/providers/excel.json) | 文件 | OneDrive 只覆盖根目录文件名，工作簿读取需要单独的表格范围和权限 |
| [Facebook](../connectors/cloud-apps/providers/facebook.json) | 我的资料 | 个人资料不能替代有授权的动态记录 |
| [Freeagent](../connectors/cloud-apps/providers/freeagent.json) | 我的资料 | 需限制到自己的工时，排除公司账目 |
| [FreshBooks](../connectors/cloud-apps/providers/freshbooks.json) | 企业 | 需选择企业后核验员工与本人计时记录的映射 |
| [Gong](../connectors/cloud-apps/providers/gong.json) | 工作区 | 需核验会议参与关系、转录权限和留存期限 |
| [Google AdSense](../connectors/cloud-apps/providers/google_adsense.json) | 账号 | 广告账户缺少个人活动事件 |
| [Google Analytics](../connectors/cloud-apps/providers/google_analytics.json) | 账号 | 网站指标不能归为用户本人的浏览历史 |
| [Google Business Profile](../connectors/cloud-apps/providers/google_business_profile.json) | 账号 | 商户列表不能代表本人操作 |
| [Google Maps](../connectors/cloud-apps/providers/google_maps.json) | 无样例 | 没有已验证的个人位置时间线读取路径 |
| [Google Search Console](../connectors/cloud-apps/providers/google_search_console.json) | 站点 | 站点搜索表现不能代表个人搜索历史 |
| [Google Ads](../connectors/cloud-apps/providers/googleads.json) | 广告账号 | 广告账户缺少本人明确选定的活动或变更记录 |
| [Google BigQuery](../connectors/cloud-apps/providers/googlebigquery.json) | 项目 | 需确定项目与本人的查询作业，排除 SQL 内容和机密参数 |
| [Google Photos](../connectors/cloud-apps/providers/googlephotos.json) | 相册 | 需确认持续授权的媒体范围，单次选片不能自动追踪图库 |
| [Gorgias](../connectors/cloud-apps/providers/gorgias.json) | 团队 | 需限定本人负责的工单和客户隐私字段 |
| [Greenhouse](../connectors/cloud-apps/providers/greenhouse.json) | 职位 | 公开职位与本人的申请或面试不等价 |
| [Gumroad](../connectors/cloud-apps/providers/gumroad.json) | 商品 | 商品目录缺少本人购买的订单 |
| [HighLevel Location](../connectors/cloud-apps/providers/highlevel_location.json) | 日历 | 需绑定地点、日历和本人预约，避免团队数据混入 |
| [HubSpot](../connectors/cloud-apps/providers/hubspot.json) | 联系人 | 需绑定当前用户与负责人，只保留个人参与的活动 |
| [Instagram](../connectors/cloud-apps/providers/instagram.json) | 我的资料 | 身份信息不足以同步个人媒体或互动 |
| [Intercom](../connectors/cloud-apps/providers/intercom.json) | 常用回复 | 常用回复没有个人会话，另需工单与客户数据授权 |
| [Kit](../connectors/cloud-apps/providers/kit.json) | 广播 | 广播清单需限定本人发布的内容，排除订阅人 |
| [LinkedIn](../connectors/cloud-apps/providers/linkedin.json) | 我的资料 | 个人资料没有可持续的本人发布或互动记录 |
| [Mailchimp](../connectors/cloud-apps/providers/mailchimp.json) | 邮件列表 | 邮件列表涉及第三方订阅人，需选择本人的发送记录 |
| [Meta Ads](../connectors/cloud-apps/providers/metaads.json) | 广告账号 | 共享投放账号缺少本人变更事件 |
| [Microsoft Bookings](../connectors/cloud-apps/providers/microsoft_bookings.json) | 预约业务 | 业务目录没有本人参与的预约记录 |
| [Microsoft Fabric](../connectors/cloud-apps/providers/microsoft_fabric.json) | 工作区 | 工作区缺少本人操作和时间 |
| [Microsoft Power Bi](../connectors/cloud-apps/providers/microsoft_power_bi.json) | 数据集 | 数据集列表缺少个人报告事件 |
| [Microsoft PowerPoint](../connectors/cloud-apps/providers/microsoft_powerpoint.json) | 演示文稿 | 仅有 OneDrive 文件名，尚未实现指定幻灯片正文读取 |
| [Microsoft Word](../connectors/cloud-apps/providers/microsoft_word.json) | 云盘 | 仅有 OneDrive 文件名，尚未实现指定文档正文读取 |
| [Miro](../connectors/cloud-apps/providers/miro.json) | 看板 | 需要明确选中的画板和本人编辑范围 |
| [Moneybird](../connectors/cloud-apps/providers/moneybird.json) | 账套 | 账套列表没有归属到个人的交易 |
| [Mural](../connectors/cloud-apps/providers/mural.json) | 工作区 | 工作区需下钻到指定画布和本人活动 |
| [NotebookLM](../connectors/cloud-apps/providers/notebook_lm.json) | 企业版最近的笔记本 | 需要验证企业版授权和可同步的个人笔记内容 |
| [Omnisend](../connectors/cloud-apps/providers/omnisend.json) | 营销活动 | 营销活动需限定作者或本人执行的操作 |
| [Pinterest](../connectors/cloud-apps/providers/pinterest.json) | 图板 | 需选择个人图板及可稳定重放的收藏记录 |
| [Pinterest Ads](../connectors/cloud-apps/providers/pinterest_ads.json) | 广告账号 | 广告账户无法直接归到个人收藏 |
| [Prisma](../connectors/cloud-apps/providers/prisma.json) | 项目 | 项目清单缺少本人操作记录 |
| [Productboard](../connectors/cloud-apps/providers/productboard.json) | 产品门户 | 门户不代表个人反馈或参与的事项 |
| [QuickBooks](../connectors/cloud-apps/providers/quickbooks.json) | 公司 | 公司目录缺少个人范围和可读的业务事件 |
| [Reddit](../connectors/cloud-apps/providers/reddit.json) | 通知 | 需先验证应用准入、个人消息读取和删除同步规则 |
| [Reddit Ads](../connectors/cloud-apps/providers/reddit_ads.json) | 我的资料 | 广告账号身份没有可读的个人记录 |
| [Resend](../connectors/cloud-apps/providers/resend.json) | 受众 | 受众涉及第三方联系人，需改为个人发送事件 |
| [Roam](../connectors/cloud-apps/providers/roam.json) | 会议 | 需确认本人参加的会议及保留授权 |
| [Salesforce](../connectors/cloud-apps/providers/salesforce.json) | 应用 | 需绑定组织、当前用户和本人拥有的活动类型 |
| [Servicem8](../connectors/cloud-apps/providers/servicem8.json) | 工作单 | 需从工作单中限制到分配给本人的任务 |
| [SharePoint](../connectors/cloud-apps/providers/share_point.json) | 我的资料 | 需要站点和具体文件范围，不能默认读取整个组织 |
| [Shippo](../connectors/cloud-apps/providers/shippo.json) | 物流账号 | 物流账号没有本人明确授权的运单 |
| [Square](../connectors/cloud-apps/providers/square.json) | 商家 | 商家列表没有个人支付事件 |
| [Stack Exchange](../connectors/cloud-apps/providers/stack_exchange.json) | 关联账号 | 需绑定站点和本人 ID，再验证个人问答更新与配额 |
| [Stripe](../connectors/cloud-apps/providers/stripe.json) | 账户与组织 | 账户与组织目录不能推断个人支付历史 |
| [Supabase](../connectors/cloud-apps/providers/supabase.json) | 组织 | 组织清单缺少个人操作记录，项目凭证范围过宽 |
| [Ticketmaster](../connectors/cloud-apps/providers/ticketmaster.json) | 活动 | 公开演出目录没有个人购票记录 |
| [TikTok Ads](../connectors/cloud-apps/providers/tiktok_ads.json) | 广告账号 | 广告账户缺少可归属到本人的操作 |
| [Timely](../connectors/cloud-apps/providers/timely.json) | 账号 | 需绑定工作区身份和本人计时明细 |
| [Twitch](../connectors/cloud-apps/providers/twitch.json) | 我的资料 | 需确认能持续读取的本人活动类型，不能把频道信息当观看记录 |
| [Typeform](../connectors/cloud-apps/providers/typeform.json) | 表单 | 需指定表单并明确答卷授权和第三方隐私边界 |
| [Yandex](../connectors/cloud-apps/providers/yandex.json) | 音乐类型 | 音乐类别没有个人播放事件 |
| [YNAB](../connectors/cloud-apps/providers/ynab.json) | 预算名称 | 需要核对面向第三方应用的授权条件和财务数据用途 |
| [Zendesk](../connectors/cloud-apps/providers/zendesk.json) | 我的资料 | 需配置租户并只读取指派给自己的工单 |
| [Zeplin](../connectors/cloud-apps/providers/zeplin.json) | 项目 | 项目目录缺少本人评审或编辑记录 |
| [Zoho](../connectors/cloud-apps/providers/zoho.json) | 组织 | 通用组织入口，邮件和日历分别映射到对应旧项 |
| [Zoho Analytics](../connectors/cloud-apps/providers/zoho_analytics.json) | 工作区 | 工作区没有本人报表使用记录 |
| [Zoho Bigin](../connectors/cloud-apps/providers/zoho_bigin.json) | 组织 | 需绑定负责人及其个人任务 |
| [Zoho Billing](../connectors/cloud-apps/providers/zoho_billing.json) | 附加服务 | 附加服务目录没有具体订阅事件 |
| [Zoho Bookings](../connectors/cloud-apps/providers/zoho_bookings.json) | 工作区 | 需选择工作区和本人的预约视图 |
| [Zoho Books](../connectors/cloud-apps/providers/zoho_books.json) | 组织 | 需明确账套和个人收支边界 |
| [Zoho BugTracker](../connectors/cloud-apps/providers/zoho_bugtracker.json) | 门户 | 需指定门户及分配给本人的缺陷 |
| [Zoho Campaigns](../connectors/cloud-apps/providers/zoho_campaigns.json) | 邮件列表 | 邮件列表缺少本人发布记录 |
| [Zoho Cliq](../connectors/cloud-apps/providers/zoho_cliq.json) | 频道 | 需限定频道成员关系和消息存档授权 |
| [Zoho Creator](../connectors/cloud-apps/providers/zoho_creator.json) | 应用 | 需用户指定应用、视图和主键 |
| [Zoho Desk](../connectors/cloud-apps/providers/zoho_desk.json) | 部门 | 需限定本人负责的工单，排除客户敏感信息 |
| [Zoho Expense](../connectors/cloud-apps/providers/zoho_expense.json) | 组织 | 需将组织身份绑定到本人的报销单 |
| [Zoho Forms](../connectors/cloud-apps/providers/zoho_forms.json) | 表单 | 需限定表单与答卷授权范围 |
| [Zoho Inventory](../connectors/cloud-apps/providers/zoho_inventory.json) | 我的资料 | 个人资料中没有库存变更事件 |
| [Zoho Invoice](../connectors/cloud-apps/providers/zoho_invoice.json) | 组织 | 需明确组织与发票范围 |
| [Zoho Meeting](../connectors/cloud-apps/providers/zoho_meeting.json) | 我的资料 | 需确认本人参与的会议实例和访问权限 |
| [Zoho People](../connectors/cloud-apps/providers/zoho_people.json) | 组织 | 需验证本人的考勤权限，排除其他员工数据 |
| [Zoho Projects](../connectors/cloud-apps/providers/zoho_projects.json) | 门户 | 需绑定门户、项目和当前用户任务 |
| [Zoho Recruit](../connectors/cloud-apps/providers/zoho_recruit.json) | 组织 | 组织目录未定义可保留的个人招聘活动 |
| [Zoho SalesIQ](../connectors/cloud-apps/providers/zoho_salesiq.json) | 门户 | 门户没有本人处理的会话 |
| [Zoho Sheet](../connectors/cloud-apps/providers/zoho_sheet.json) | 工作簿 | 需选择具体工作簿和单元格范围 |
| [Zoho Sign](../connectors/cloud-apps/providers/zoho_sign.json) | 文件夹 | 文件夹目录无法表示本人的签署事件 |
| [Zoho Survey](../connectors/cloud-apps/providers/zoho_survey.json) | 无样例 | 没有已验证的个人答卷接口 |
| [Zoho WorkDrive](../connectors/cloud-apps/providers/zoho_work_drive.json) | 团队 | 需选择授权的团队文件夹与文件变更范围 |
