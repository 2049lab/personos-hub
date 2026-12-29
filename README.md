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
      <p>Clip a page or capture conversations on sites you choose.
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
      <p><a href="connectors/file-import/README.md"><img src="docs/images/file-import.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>File import</strong></a></p>
      <p>Preview mail, notes or calendar events before you import them.
      <br><sub>Mac · One-time import</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-health/README.md"><img src="docs/images/apple-health.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Apple Health</strong></a></p>
      <p>Choose health categories on iPhone and sync them to a paired Mac.
      <br><sub>iPhone · Syncs in the foreground</sub></p>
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

Install each connector separately. A token or Google Workspace CLI authorizes a connected account. File collectors watch the export you choose. Install only trusted workers, which run with your user permissions.

| Input | Collectors |
| --- | --- |
| Connected accounts | [GitHub](connectors/github/) · [GitLab](connectors/gitlab/) · [Linear](connectors/linear/) · [Todoist](connectors/todoist/) · [Notion](connectors/notion/) · [Trello](connectors/trello/) · [Asana](connectors/asana/) · [ClickUp](connectors/clickup/) |
| Google Workspace | [Gmail](connectors/gmail/) · [Google Calendar](connectors/googlecalendar/) · [Google Drive](connectors/googledrive/) · [Google Tasks](connectors/googletasks/) · [Google Contacts](connectors/googlecontacts/) |
| Chat exports | [Telegram](connectors/telegram/) · [Slack](connectors/slack/) · [Discord](connectors/discord/) · [WhatsApp](connectors/whatsapp/) · [ChatGPT](connectors/chatgpt/) · [Claude](connectors/claude/) |
| Personal exports | [Spotify](connectors/spotify/) · [YouTube](connectors/youtube/) · [Chrome](connectors/chrome/) · [Safari](connectors/safari/) · [Strava](connectors/strava/) |
| Reading and time | [Raindrop.io](connectors/raindrop/) · [GitHub Notifications](connectors/githubnotifications/) · [Toggl Track](connectors/toggl/) · [Clockify](connectors/clockify/) · [Harvest](connectors/harvest/) |

## Collect exported files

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
