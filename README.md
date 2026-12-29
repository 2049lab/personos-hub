<p align="center">
  <img width="100%" src="docs/images/hub.svg" alt="PersonOS Hub · Public connector catalog">
</p>

<p align="center">
  <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/PersonOS">PersonOS</a> &nbsp;·&nbsp;
  <a href="index.json">Catalog</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

## Choose a connector

Open **Connectors → PersonOS Hub** in a market-enabled [Mac build](https://github.com/2049lab/PersonOS/tree/feat/personos-hub). The public catalog is included. Add a trusted Git source, or drop a [local ZIP](docs/format.md#installable-packages) to review it. For a one-time import, press <kbd>⌘</kbd> <kbd>I</kbd>.

<table>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/agent-sessions/README.md"><img src="docs/images/agent-sessions.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Agent chats</strong></a></p>
      <p>Save conversations from Codex, Claude Code and other local agents.
      <br><sub>Mac · Every 5 minutes by default</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/browser/README.md"><img src="docs/images/browser.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Browser clips</strong></a></p>
      <p>Clip pages or opt in to saving chats and visits on selected sites.
      <br><sub>Chrome and Dia · Manual or automatic</sub></p>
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

### Local Git repositories

On Mac, open **GitHub**, **GitLab** or **Bitbucket** to choose cloud activity and local commits independently. Search for **Git** to use only the local reader. Each entry points to the same repository selection. [Git Activity](connectors/git-activity/README.md) checks up to 12 selected repositories every 15 minutes. It saves recent commits matching your author email, including work you have yet to push. No hosting account or file export is required. See the guide for history limits and supported working copies.

### Scheduled account connections

These 74 packages read authorized services every 15 minutes while the Mac app runs. Setup can require a personal token, an OAuth application or an authenticated CLI. No recurring export is required. Each guide describes the data window and required access. Tests use synthetic records. Live account coverage remains unverified.

[Review of all 158 legacy entries](docs/coverage.zh-CN.md) · [Runtime and permissions](docs/format.md#installable-packages)

| Purpose | Connectors |
| --- | --- |
| Messaging and files | [Slack Live](connectors/slack-live/) · [Discord Live](connectors/discord-live/) · [Box Live](connectors/box-live/) · [Dropbox Live](connectors/dropbox-live/) · [Pushbullet](connectors/pushbullet/) |
| Microsoft and Zoho | [Microsoft 365](connectors/microsoft-365/) · [Zoho Mail & Calendar](connectors/zoho-office/) |
| Google Workspace | [Gmail](connectors/gmail/) · [Google Calendar](connectors/googlecalendar/) · [Google Drive](connectors/googledrive/) · [Google Tasks](connectors/googletasks/) · [Google Contacts](connectors/googlecontacts/) · [Google Chat](connectors/googlechat/) · [Google Meet](connectors/googlemeet/) · [Google Classroom](connectors/googleclassroom/) · [Google Docs](connectors/googledocs/) · [Google Sheets](connectors/googlesheets/) · [Google Slides](connectors/googleslides/) |
| Scheduling and meetings | [Cal.com](connectors/calcom/) · [Calendly](connectors/calendly/) · [Zoom](connectors/zoom/) · [Webex](connectors/webex/) · [Fathom](connectors/fathom/) · [Eventbrite](connectors/eventbrite/) |
| Tasks | [Todoist](connectors/todoist/) · [Trello](connectors/trello/) · [Asana](connectors/asana/) · [ClickUp](connectors/clickup/) · [monday.com](connectors/monday/) · [Wrike](connectors/wrike/) · [Dart](connectors/dart/) |
| Planning and habits | [Amazing Marvin](connectors/amazingmarvin/) · [Beeminder](connectors/beeminder/) · [Habitify](connectors/habitify/) · [Habitica](connectors/habitica/) |
| Development and operations | [GitHub](connectors/github/) · [GitHub Notifications](connectors/githubnotifications/) · [GitLab](connectors/gitlab/) · [Bitbucket Cloud](connectors/bitbucket/) · [Linear](connectors/linear/) · [Jira](connectors/jira/) · [Sentry](connectors/sentry/) · [PagerDuty](connectors/pagerduty/) · [Hugging Face](connectors/huggingface/) |
| Documents and teams | [Notion](connectors/notion/) · [Confluence](connectors/confluence/) · [Airtable](connectors/airtable/) · [Figma](connectors/figma/) · [Attio](connectors/attio/) · [Pipedrive](connectors/pipedrive/) · [Capsule CRM](connectors/capsulecrm/) |
| Reading and research | [Readwise](connectors/readwise/) · [Readwise Reader](connectors/readwisereader/) · [Instapaper](connectors/instapaper/) · [Miniflux Hosting](connectors/miniflux/) · [Zotero](connectors/zotero/) |
| Bookmarks | [Raindrop.io](connectors/raindrop/) · [Karakeep Cloud](connectors/karakeep/) · [Linkhut](connectors/linkhut/) · [Pinboard](connectors/pinboard/) |
| Writing and publishing | [DEV.to](connectors/devto/) · [Mastodon.social](connectors/mastodon/) · [WordPress.com](connectors/wordpress/) |
| Music, media and games | [ListenBrainz](connectors/listenbrainz/) · [Bangumi](connectors/bangumi/) · [Lichess](connectors/lichess/) |
| Time tracking | [RescueTime](connectors/rescuetime/) · [WakaTime](connectors/wakatime/) · [Harvest](connectors/harvest/) · [Toggl Track](connectors/toggl/) · [Clockify](connectors/clockify/) |
| Exercise and health | [Hevy](connectors/hevy/) · [Exist](connectors/exist/) |
| Shared expenses | [Splitwise](connectors/splitwise/) |

## File imports

<img src="docs/images/file-import.svg" width="20" height="20" align="absmiddle" alt=""> Use [File import](connectors/file-import/README.md) to preview new, changed and duplicate records from mail, notes and calendars before saving.

The following packages need a new export for new records or a separate program that keeps the file current. Use the channel connectors above for new Slack and Discord messages. Python workers run with your user privileges. Review the code before installing.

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

## Build your own market

Run these commands from the repository root. Add the generated directory to PersonOS or share one installable ZIP.

```sh
python3 -IB scripts/connector.py init ../my-hub garden-log
python3 -IB scripts/connector.py check ../my-hub
python3 -IB scripts/connector.py pack ../my-hub garden-log
```

[Developer guide](docs/develop.md) · [Request a collector](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) · [Report an issue](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml)

## Contribute a connector

Use the [file importer manifest](connectors/file-import/connector.json) as a starting point. Describe what triggers a capture, which records it saves and how people can stop it. Include tests with synthetic data.

[Development guide](CONTRIBUTING.md) · [Manifest format](docs/format.md) · [Automated checks](https://github.com/2049lab/personos-hub/actions/workflows/checks.yml)

---

[MIT license](LICENSE) · [Third-party notices](docs/credits.md) · [Legacy cloud accounts](connectors/cloud-apps/README.md)
