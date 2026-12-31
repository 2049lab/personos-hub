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

[Local apps](#local-apps-and-folders) · [Git projects](#git-projects) · [File imports](#file-imports) · [Build a market](#build-your-own-market) · [Catalog](index.json)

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
      <p><a href="connectors/apple-planner/README.md"><img src="docs/images/apple-planner.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Calendar &amp; Reminders</strong></a></p>
      <p>Sync events and tasks from selected calendars and lists.
      <br><sub>Mac · Every 15 minutes when enabled</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-mail/README.md"><img src="docs/images/apple-mail.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Mail</strong></a></p>
      <p>Sync subjects, receipt times and available links back to Mail. Senders are optional.
      <br><sub>Mac · Every 15 minutes when enabled</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-contacts/README.md"><img src="docs/images/apple-contacts.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Contacts</strong></a></p>
      <p>Sync names and organizations for selected contacts. Phone numbers and email addresses are optional.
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
      <p><a href="connectors/weflow/README.md"><img src="docs/images/weflow.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>WeFlow</strong></a> <sub>· Contributed by <a href="https://github.com/zhangjunmengyang">@zhangjunmengyang</a></sub></p>
      <p>Sync selected WeChat conversations or import a WeFlow export.
      <br><sub>Mac · Scheduled sync or import</sub></p>
    </td>
  </tr>
</table>

Sharing excerpts with an agent requires [separate approval](connectors/agent-access/README.md).

## Install from PersonOS Hub

Review the requested access and the code before installation. Python collectors run with your Mac user permissions.

### Local apps and folders

Choose what to follow on this Mac. These connectors read local data without a cloud token or recurring exports. Click **Choose a Notes Folder** or **Choose a Things Project**, allow macOS Automation when prompted, then pick one private folder or project by name.

| Source | What to select |
| --- | --- |
| [Notes](connectors/apple-notes/) | One private folder |
| [Things](connectors/things/) | One project for planned and completed tasks |
| [Zotero Local](connectors/zotero-local/) | Local library, authors, annotation counts and available last-read times |
| [calibre](connectors/calibre/) | Private library, desktop reading positions and annotation counts |
| [Logseq](connectors/logseq/) | A file graph for Markdown or Org journals, pages and tasks |
| [Obsidian](connectors/obsidian/) | One vault for recent Markdown notes |
| [Cursor](connectors/cursor/) · [TRAE IDE](connectors/trae/) | Allow PersonOS to register a local hook for new conversations across workspaces |
| [GitHub Copilot](connectors/copilot/) | A local Copilot CLI or VS Code chat directory |

### Git projects

The [Local commits](connectors/git-activity/README.md) collector checks up to 12 local repositories every 15 minutes. Select your repositories and confirm up to five author email addresses. See your commits from the last 30 days, including work you have yet to push. No hosting account is required.

## File imports

<img src="docs/images/file-import.svg" width="20" height="20" align="absmiddle" alt=""> Press <kbd>⌘</kbd> <kbd>I</kbd> to open [File import](connectors/file-import/README.md). Preview new, changed and duplicate records from mail, notes and calendars before saving.

### Import a folder by format

Choose a format in **File imports**, install the profile and select a dedicated folder. PersonOS checks matching files directly inside it every minute while running. You provide the exports. These profiles have no cloud login or network permission.

| Profile | Files | Example sources |
| --- | --- | --- |
| [Mail exports](connectors/mail-exports/README.md) | EML · MBOX | Gmail, Outlook, Zoho Mail |
| [Calendar exports](connectors/calendar-exports/README.md) | ICS | Google Calendar, Outlook, Zoho Calendar |
| [Contact exports](connectors/contact-exports/README.md) | VCF · VCARD | Google Contacts, Outlook, Zoho Mail |
| [Note exports](connectors/note-exports/README.md) | MD · MARKDOWN · ENEX | Notion, Google Docs, Evernote |
| [Transcript exports](connectors/transcript-exports/README.md) | VTT · SRT | Zoom, Microsoft Teams, Webex |
| [Table exports](connectors/table-exports/README.md) | CSV · TSV | Sheets, Excel, Todoist and other CSV exports |

## Customize what gets saved

Use a [local record policy](docs/customize.md) to keep only the titles of your Logseq pages, for example. Edit one Python function and install the resulting ZIP.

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

[MIT license](LICENSE) · [Third-party notices](docs/credits.md) · [Legacy catalog review](docs/coverage.zh-CN.md)
