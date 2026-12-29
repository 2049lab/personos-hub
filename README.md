# PersonOS Hub

[简体中文](README.zh-CN.md) · [Catalog](index.json) · [Format v1](docs/format.md) · [Contribute](CONTRIBUTING.md)

Source connectors for [PersonOS](https://github.com/2049lab/PersonOS). Collectors run on events, on a schedule or while observing an authorized source. PersonOS handles consent, storage, scheduling and revocation. Each build pins a reviewed Hub revision.

## Collectors

| Package | What it does |
| --- | --- |
| [Agent sessions](connectors/agent-sessions/reader) | Read local Codex, Claude Code, DeepSeek Harness, Hermes and OpenClaw sessions, or import a ChatGPT export |
| [Browser](connectors/browser) | Clip a page, selection or screenshot in Chrome and Dia. Opt into bookmarks and conversations by site |
| [Local folder](connectors/local-folder) | Enumerate selected files and apply exclusions |
| [File import](connectors/file-import) | Parse mail, messages, notes, contacts, calendars, health exports and tables |
| [Apple Health](connectors/apple-health) | Map HealthKit types and read authorized changes on iPhone |
| [WeFlow](connectors/weflow) | Read a local client or import selected WeChat exports |

## Companion packages

[Agent access](connectors/agent-access) sends an end-of-turn notification and lets an approved client request excerpts. [Cloud apps](connectors/cloud-apps) and [Sayver](connectors/sayver) preserve existing clients and fixtures. Only packages in `index.json.connectors` count as collectors.

## Use a connector

Open **Connectors** in PersonOS to choose a source and review its scope. For browser setup, follow the [extension guide](connectors/browser/README.md). For agent clients, follow the [access guide](connectors/agent-access/README.md). Collecting sessions and sharing excerpts have separate permissions.

The [catalog](index.json) separates collectors from support packages. Some packages compile into the app. Adding an entry does not install software or grant access. A particular build may expose fewer sources than the catalog.

## Develop

With Python 3.11+ and Node.js 22+ on your path, run the offline checks from this repository.

```sh
python3 -IB scripts/catalog.py
python3 -IB scripts/checks.py
```

Read the [contribution guide](CONTRIBUTING.md) for a first connector, platform tests and the host update process. A separate repository can use the [same catalog format](docs/format.md) without publishing its contents here.

## License

[MIT](LICENSE). Third-party code and artwork retain their own licenses and marks. See the [reader](connectors/agent-sessions/reader/LICENSE), [icon notices](connectors/agent-sessions/icons/LobeIcons-LICENSE) and [cloud icon sources](connectors/cloud-apps/check-icons.py).
