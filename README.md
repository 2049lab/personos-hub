<p align="center">
  <img width="100%" src="docs/images/hub.svg" alt="PersonOS Hub · Public connector catalog">
</p>

<p align="center">
  <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/PersonOS">PersonOS</a> &nbsp;·&nbsp;
  <a href="docs/develop.md">Build a collector</a> &nbsp;·&nbsp;
  <a href="docs/format.md">Protocol v1</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/personos-hub/issues/new?template=publish.yml">Publish a collector</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

## Choose a connector

Open **Connectors → PersonOS Hub** on [Mac](https://github.com/2049lab/PersonOS/tree/main). The public catalog is built in. You can also add a trusted Git repository or drop a [local ZIP](docs/format.md#installable-packages) to review it before installation.

[Local apps](#local-apps-and-folders) · [Git projects](#git-projects) · [Account connections](#scheduled-account-connections) · [File imports](#file-imports) · [Build a market](#build-your-own-market) · [Catalog](index.json)

<table>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/agent-sessions/README.md"><img src="docs/images/agent-sessions.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Agent chats</strong></a></p>
      <p>Save conversations from Codex, Claude Code and other local agents.
      <br><sub>Mac · Every 5 minutes by default</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/browser/README.md"><img src="docs/images/browser.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Browser clips</strong></a></p>
      <p>Save pages and selections locally. Optionally save chats and new bookmarks.
      <br><sub>Chrome and Dia · <a href="docs/browser-privacy.md#chrome-extension-privacy-policy">Chrome extension privacy policy (0.5.2–0.5.3)</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/local-folder/README.md"><img src="docs/images/local-folder.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Local folders</strong></a></p>
      <p>Watch a folder for new or updated documents, images and code.
      <br><sub>Mac · Live updates and periodic scans</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/app-activity/README.md"><img src="docs/images/app-activity.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>macOS App Activity</strong></a></p>
      <p>See active time by app, with daily totals on your timeline.
      <br><sub>Mac · Off by default</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-health/README.md"><img src="docs/images/apple-health.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Apple Health</strong></a></p>
      <p>Choose health categories on iPhone and sync them to a paired Mac.
      <br><sub>iPhone · Syncs in the foreground</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-planner/README.md"><img src="docs/images/apple-planner.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Apple Calendar and Reminders</strong></a></p>
      <p>Sync events and tasks from selected calendars and lists.
      <br><sub>Mac · Every 15 minutes when enabled</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/file-import/README.md"><img src="docs/images/file-import.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>File import</strong></a></p>
      <p>Preview new, changed and duplicate items before saving.
      <br><sub>Mac · One-time import</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/weflow/README.md"><img src="docs/images/weflow.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>WeFlow</strong></a></p>
      <p>Sync selected WeChat conversations or import a WeFlow export.
      <br><sub>Mac · Scheduled sync or import</sub></p>
    </td>
  </tr>
</table>

Sharing excerpts with an agent requires [separate approval](connectors/agent-access/README.md).

## Install from PersonOS Hub

Use **Mac build 22 or later** for the new [connection forms](docs/format.md#connection-forms-in-mac-build-22) and self-managed GitLab. Review each Python worker before installation. It runs with your Mac user permissions.

### Local apps and folders

Choose what to follow on this Mac. These thirteen connectors read local data without a cloud token or recurring exports.

| Source | What to select |
| --- | --- |
| [Apple Notes](connectors/apple-notes/) · [Bear](connectors/bear/) | One private Notes folder or one exact Bear tag |
| [Things](connectors/things/) | One Things 3 project for planned and completed tasks |
| [Zotero Local](connectors/zotero-local/) | Local library, authors, annotation counts and available last-read times |
| [calibre](connectors/calibre/) | Private library, desktop reading positions and annotation counts |
| [KOReader](connectors/koreader/) | The statistics directory or a synced copy for daily reading by book |
| [VNote TODO](connectors/vnote/) | Open tasks, due dates and completions in a selected planner folder |
| [Gadgetbridge](connectors/gadgetbridge/) | Mi Band 1–6 daily steps from an automatic Android backup mirrored to the Mac |
| [Logseq](connectors/logseq/) | A file graph for Markdown or Org journals, pages and tasks |
| [Obsidian](connectors/obsidian/) | One vault for recent Markdown notes |
| [Cursor](connectors/cursor/) · [TRAE IDE](connectors/trae/) | Allow PersonOS to register a local hook for new conversations across workspaces |
| [GitHub Copilot](connectors/copilot/) | A local Copilot CLI or VS Code chat directory |

### Git projects

[Git Activity](connectors/git-activity/README.md) scans up to 12 selected repositories every 15 minutes. With build 23 and Git Activity 0.2, select up to five author addresses. It matches the author email and includes commits you have yet to push. Open **GitHub**, **GitLab** or **Bitbucket** to connect a hosting account independently.

GitLab.com is selected by default. For **GitLab Self-Managed**, choose the self-managed option, then enter the instance’s HTTPS root before adding its token. If the server picker is missing, update the Mac app first.

### Scheduled account connections

The packages below check for updates while PersonOS runs. Most run every 15 minutes. Zhihu requires billing consent and runs at most once every 24 hours. Connect once with a token, OAuth or an existing CLI login. SiYuan, Joplin, SimpRead and Anki use the network permission only for `127.0.0.1`. Keep the corresponding local service running.

Check each guide for permissions, limits and any API charges. Tests use synthetic data. Live account access varies by plan and organization.

[Review of 158 legacy entries](docs/coverage.zh-CN.md) · [Runtime and permissions](docs/format.md#installable-packages)

| Purpose | Connectors |
| --- | --- |
| Self-hosted services | [Audiobookshelf](connectors/audiobookshelf/) · [Memos](connectors/memos/) · [linkding](connectors/linkding/) · [Home Assistant](connectors/home-assistant/) |
| Study, reading and community | [WaniKani](connectors/wanikani/) · [SimpRead](connectors/simpread/) · [V2EX reply and mention alerts](connectors/v2ex/) |
| Work calendars and meetings via CLI | [Feishu](connectors/feishu/) · [DingTalk](connectors/dingtalk/) · [WeCom](connectors/wecom/) · [Tencent Meeting](connectors/tencent-meeting/) |
| Notes and study via local API | [SiYuan](connectors/siyuan/) · [Joplin](connectors/joplin/) · [Anki](connectors/anki/) |
| Tasks and completions | [Dida (滴答清单)](connectors/dida/) · [TickTick](connectors/ticktick/) |
| Personal writing | [Yuque document title updates](connectors/yuque/) · [flomo (experimental)](connectors/flomo/) · [Zhihu](connectors/zhihu/) |
| Messaging and files | [Slack Live](connectors/slack-live/) · [Discord Live](connectors/discord-live/) · [Pushbullet](connectors/pushbullet/) |
| Microsoft and Zoho | [Microsoft 365](connectors/microsoft-365/) · [Zoho Mail & Calendar](connectors/zoho-office/) |
| Google Workspace | [Gmail](connectors/gmail/) · [Google Calendar](connectors/googlecalendar/) · [Google Drive file metadata](connectors/googledrive/) · [Google Tasks](connectors/googletasks/) · [Google Contacts](connectors/googlecontacts/) · [Google Chat](connectors/googlechat/) · [Google Classroom](connectors/googleclassroom/) |
| Google editors | [Google Docs](connectors/googledocs/) · [Google Sheets](connectors/googlesheets/) · [Google Slides](connectors/googleslides/) |
| Scheduling and meetings | [Cal.com](connectors/calcom/) · [Calendly](connectors/calendly/) · [Zoom hosted meeting schedules](connectors/zoom/) · [Webex](connectors/webex/) · [Fathom](connectors/fathom/) · [Eventbrite](connectors/eventbrite/) |
| Tasks | [Todoist](connectors/todoist/) · [Trello](connectors/trello/) · [Asana](connectors/asana/) · [ClickUp](connectors/clickup/) · [monday.com](connectors/monday/) · [Wrike](connectors/wrike/) · [Dart](connectors/dart/) |
| Planning and habits | [Amazing Marvin](connectors/amazingmarvin/) · [Beeminder](connectors/beeminder/) · [Habitify](connectors/habitify/) · [Habitica](connectors/habitica/) |
| Code and reviews | [GitHub](connectors/github/) · [GitHub Notifications](connectors/githubnotifications/) · [GitLab](connectors/gitlab/) · [Bitbucket Cloud](connectors/bitbucket/) · [Hugging Face](connectors/huggingface/) |
| Issues and on-call | [Linear](connectors/linear/) · [Jira](connectors/jira/) · [Sentry](connectors/sentry/) · [PagerDuty](connectors/pagerduty/) |
| Documents and teams | [Notion](connectors/notion/) · [Confluence](connectors/confluence/) · [Airtable](connectors/airtable/) · [Figma](connectors/figma/) |
| Customer relationships | [Attio](connectors/attio/) · [Pipedrive](connectors/pipedrive/) · [Capsule CRM](connectors/capsulecrm/) |
| Reading and research | [Readwise](connectors/readwise/) · [Readwise Reader](connectors/readwisereader/) · [Instapaper](connectors/instapaper/) · [Miniflux Hosting](connectors/miniflux/) · [Zotero](connectors/zotero/) |
| Bookmarks | [Raindrop.io](connectors/raindrop/) · [Karakeep Cloud](connectors/karakeep/) · [Linkhut](connectors/linkhut/) · [Pinboard](connectors/pinboard/) |
| Writing and publishing | [DEV.to](connectors/devto/) · [Mastodon.social](connectors/mastodon/) · [WordPress.com](connectors/wordpress/) |
| Music, media and games | [ListenBrainz](connectors/listenbrainz/) · [Bangumi](connectors/bangumi/) · [Lichess](connectors/lichess/) |
| Time tracking | [RescueTime](connectors/rescuetime/) · [WakaTime](connectors/wakatime/) · [Harvest](connectors/harvest/) · [Toggl Track](connectors/toggl/) · [Clockify](connectors/clockify/) |
| Exercise and health | [Hevy](connectors/hevy/) · [Exist](connectors/exist/) |
| Shared expenses | [Splitwise](connectors/splitwise/) |

### Supplementary records

These sources provide limited metadata. Search by name on Mac or manage an existing installation in **Installed**.

| Source | What gets saved |
| --- | --- |
| [Google Meet](connectors/googlemeet/) | Space IDs and times for visible conferences. Visibility does not establish attendance. |
| [Dropbox](connectors/dropbox-live/) | Root file names, IDs and server modification times, including changes by collaborators. |
| [Box](connectors/box-live/) | File name, last interaction and time per recent file. A comment records the action only. |

## File imports

<img src="docs/images/file-import.svg" width="20" height="20" align="absmiddle" alt=""> Press <kbd>⌘</kbd> <kbd>I</kbd> to open [File import](connectors/file-import/README.md). Preview new, changed and duplicate records from mail, notes and calendars before saving.

The following packages need a new export for new records or a separate program that keeps the file current. Use the channel connectors above for new Slack and Discord messages.

[Telegram](connectors/telegram/) · [Slack](connectors/slack/) · [Discord](connectors/discord/) · [WhatsApp](connectors/whatsapp/) · [ChatGPT](connectors/chatgpt/) · [Claude](connectors/claude/)

[Spotify](connectors/spotify/) · [YouTube](connectors/youtube/) · [Chrome](connectors/chrome/) · [Safari](connectors/safari/) · [Strava](connectors/strava/)

### Import a folder by format

Install a profile in the Mac marketplace and choose a dedicated folder. PersonOS checks matching files directly inside it every minute while running. You provide the exports. These profiles have no cloud login or network permission.

| Profile | Files | Example sources |
| --- | --- | --- |
| [Mail exports](connectors/mail-exports/README.md) | EML · MBOX | Gmail, Outlook, Zoho Mail |
| [Calendar exports](connectors/calendar-exports/README.md) | ICS | Google Calendar, Outlook, Zoho Calendar |
| [Contact exports](connectors/contact-exports/README.md) | VCF · VCARD | Google Contacts, Outlook, Zoho Mail |
| [Note exports](connectors/note-exports/README.md) | MD · MARKDOWN · ENEX | Notion, Google Docs, Evernote |
| [Transcript exports](connectors/transcript-exports/README.md) | VTT · SRT | Zoom, Microsoft Teams, Webex |
| [Table exports](connectors/table-exports/README.md) | CSV · TSV | Sheets, Excel, Todoist and other CSV exports |

## Scheduled tasks

[Task feed](connectors/task-feed/README.md) imports records produced by an authorized CLI or scheduled job. The job retains its own credentials. PersonOS reads a dedicated local folder once a minute.

## Customize what gets saved

Keep just the subject of each email or filter promotions with a [local record policy](docs/customize.md). Edit one Python function and install the resulting ZIP. The original collector still handles login and pagination. Mac build 24 adds collection previews and resumable inbox sync for Gmail, Microsoft 365 and Zoho Office.

## Build your own market

Run these commands from the repository root. Add the generated directory to PersonOS or share one installable ZIP.

```sh
python3.11 -IB scripts/connector.py init ../my-hub garden-log
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

[Developer guide](docs/develop.md) · [Request a collector](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) · [Report an issue](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml)

## Contribute a connector

**[Publish your collector](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml)** from your own GitHub repository. You choose what to release. Hub maintainers review which versions to list in the default market. [Publishing guide](docs/publishing.md)

To improve a community collector, send changes to its publisher's repository. For an official collector, [open a Hub PR](https://github.com/2049lab/personos-hub/compare). [Discuss the design](https://github.com/2049lab/personos-hub/issues/new?template=design.yml) first for new permissions, wider access, identity changes or host contracts.

[First contribution](CONTRIBUTING.md) · [Manifest format](docs/format.md) · [Review and maintenance](docs/review.md) · [Automated checks](https://github.com/2049lab/personos-hub/actions/workflows/checks.yml)

---

[MIT license](LICENSE) · [Third-party notices](docs/credits.md) · [Legacy cloud accounts](connectors/cloud-apps/README.md)
