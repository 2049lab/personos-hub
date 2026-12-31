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

[本机应用](#本机应用与目录) · [Git 项目](#git-项目) · [文件导入](#文件导入) · [构建自己的市场](#构建自己的市场) · [采集目录](index.json)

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
      <p><a href="connectors/apple-planner/README.md#中文指南"><img src="docs/images/apple-planner.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>日历与提醒事项</strong></a></p>
      <p>同步所选日历的日程和所选清单的提醒事项。
      <br><sub>Mac · 开启后每 15 分钟同步</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-mail/README.md#中文指南"><img src="docs/images/apple-mail.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>邮件</strong></a></p>
      <p>同步主题、收件时间和可用的原邮件链接，可选发件人。
      <br><sub>Mac · 开启后每 15 分钟同步</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-contacts/README.md#中文指南"><img src="docs/images/apple-contacts.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>通讯录</strong></a></p>
      <p>按来源、分组或联系人同步姓名和组织，电话和邮箱可分别开启。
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
      <p><a href="connectors/weflow/README.md#中文指南"><img src="docs/images/weflow.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>WeFlow</strong></a> <sub>· 个人贡献 <a href="https://github.com/zhangjunmengyang">@zhangjunmengyang</a></sub></p>
      <p>同步选定的微信会话，也可以导入 WeFlow 导出的聊天记录。
      <br><sub>Mac · 定时同步或单次导入</sub></p>
    </td>
  </tr>
</table>

采集会话和向外部应用分享摘录需要分别授权。[了解 Agent 访问与审批](connectors/agent-access/README.md)

## 从市场安装

安装前请核对采集范围和权限。Python 插件以当前用户的权限运行。

### 本机应用与目录

选定范围后，以下插件直接读取本机数据，无需云端令牌或重复导出。点「选择备忘录文件夹」或「选择 Things 项目」，按系统提示允许自动化访问，再按名称选择一个私人文件夹或项目。

| 来源 | 选择范围 |
| --- | --- |
| [备忘录](connectors/apple-notes/) | 一个未共享的私人文件夹 |
| [Things](connectors/things/) | 一个项目的待办和完成记录 |
| [Zotero Local](connectors/zotero-local/) | 本机个人书目、作者、批注计数和已有的最近阅读时间 |
| [calibre](connectors/calibre/) | 私人书库、桌面阅读位置和批注计数 |
| [Logseq](connectors/logseq/) | 文件图谱中的 Markdown 或 Org 日记、页面和任务状态 |
| [Obsidian](connectors/obsidian/) | 一个仓库里近期编辑的 Markdown 笔记 |
| [Cursor](connectors/cursor/) · [TRAE IDE](connectors/trae/) | 授权后自动配置本机钩子，接收各工作区的新对话 |
| [GitHub Copilot](connectors/copilot/) | Copilot CLI 或 VS Code 的本机会话目录 |

### Git 项目

[本地提交](connectors/git-activity/README.md#中文指南)每 15 分钟检查最多 12 个本地仓库。选择仓库并确认本人提交时使用的邮箱，最多可填 5 个。可查看近 30 天的提交，包括尚未推送的工作。无需登录代码托管平台。

## 文件导入

<img src="docs/images/file-import.svg" width="20" height="20" align="absmiddle" alt=""> 按 <kbd>⌘</kbd> <kbd>I</kbd> 打开[文件导入](connectors/file-import/README.md#中文指南)，保存邮件、备忘录和日历前可预览新增、更新和重复的记录。

### 按格式导入文件夹

在 Mac 客户端的「文件导入」分类中选择格式并安装，然后选择一个专用文件夹。PersonOS 运行期间每分钟检查一次，仅读取该目录第一层中格式匹配的文件。你需要自行导出，采集器无需登录云账号或申请网络权限。

| 采集器 | 文件格式 | 导出来源示例 |
| --- | --- | --- |
| [邮件导出文件](connectors/mail-exports/README.md#中文指南) | EML · MBOX | Gmail、Outlook、Zoho Mail |
| [日历导出文件](connectors/calendar-exports/README.md#中文指南) | ICS | Google 日历、Outlook、Zoho 日历 |
| [通讯录导出文件](connectors/contact-exports/README.md#中文指南) | VCF · VCARD | Google 通讯录、Outlook、Zoho Mail |
| [笔记导出文件](connectors/note-exports/README.md#中文指南) | MD · MARKDOWN · ENEX | Notion、Google 文档、Evernote |
| [字幕与逐字稿](connectors/transcript-exports/README.md#中文指南) | VTT · SRT | Zoom、Microsoft Teams、Webex |
| [表格导出文件](connectors/table-exports/README.md#中文指南) | CSV · TSV | Google 表格、Excel、Todoist 等 |

## 自定义保留的记录

用一个 Python 函数编写[本地筛选规则](docs/customize.md#中文指南)，例如只保留 Logseq 页面标题。打包后在客户端安装 ZIP。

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

[MIT 许可](LICENSE) · [第三方声明](docs/credits.md) · [旧目录复核](docs/coverage.zh-CN.md)
