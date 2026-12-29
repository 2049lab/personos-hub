[PersonOS Hub](../README.md) · [Contribute](../CONTRIBUTING.md) · [Catalog](../index.json)

# Hub catalog v1

A Hub is a Git repository. Each immediate child of `connectors/` is one source package with a `connector.json`. An adapter may support several upstream services. A provider with two capabilities can appear in more than one package. A package ID is unique within its repository. Consumers must keep the repository and revision alongside the ID.

| Field | Required value |
| --- | --- |
| `format` | Integer 1 |
| `id` | Lowercase ASCII letters and digits separated by single hyphens, starts with a letter, matches the directory |
| `name` | Plain display name |
| `version` | Three nonnegative integers, e.g. `0.1.0`. Independent of the host release and any nested browser or Agent package versions |
| `platforms` | Nonempty subset of `macos`, `ios` |
| `kind` | `collector`, `access` or `adapter` |
| `collection` | Collectors declare one or more of `triggered`, `scheduled`, `continuous`. Other packages use `[]` |
| `capabilities` | Collectors choose from `import`, `sync`, `clip`. Access clients choose from `notify`, `request-read`. Each must choose at least one. Compatibility adapters use `[]` |
| `permissions` | Nonempty subset of `selected-files`, `session-files`, `local-client`, `local-bridge`, `network`, `healthkit`, `browser-page`, `approved-excerpts` |
| `sources` | Nonempty list of upstream identifiers. Start with a lowercase letter or digit and use lowercase letters, digits, underscores or hyphens. Source-specific catalogs may list their individual services separately. |

Use a regular UTF-8 file up to 64 KiB. Duplicate keys and symbolic links are rejected. Names contain printable characters with no surrounding whitespace. Lists contain unique strings. Additional fields require a new format.

## What starts collection

| Mode | Trigger | Example |
| --- | --- | --- |
| `triggered` | A discrete source or user event | End of an agent turn, confirmed file import, browser clip |
| `scheduled` | Recurring reconciliation within an authorized scope | A foreground HealthKit poll or WeFlow sync |
| `continuous` | A live subscription that stops with the source or permission | Folder change stream or a page observer |

A collector can use multiple modes, such as a folder watcher backed by a periodic scan. A request to a model, a search, a setup preview or an account check cannot be a collection mode. The host owns scheduling, permission checks, checkpoints and cancellation. A manual retry of scheduled work does not create a new mode.

Use `import` for explicit input, `sync` for ongoing collection and `clip` for browser capture. Access clients may signal the host with `notify`. Pair `request-read` with `approved-excerpts` in both directions. Only the host may release approved excerpts. Permissions describe expected access, they grant none.

Run `python3 -IB scripts/catalog.py --write` to regenerate `index.json`. The index holds `format`, `connectors` for collectors and `support` for all other packages. Both arrays are ordered by ID. Each row repeats the manifest fields and adds the relative `manifest` path. A repository root can also be passed with `--root PATH`. A host can require its selected packages with `--require browser agent-access`. A missing ID fails validation. No network, scripts from package directories or personal data are needed. Commit the generated index with the manifests.

Only ship reviewed source at a pinned revision. Consumers select integrations explicitly. Catalog entries are metadata and never executable instructions. A new index or a different repository cannot replace the code in a host build. Do not put credentials, account details, local profiles, private service endpoints or raw exports in catalog fields or fixtures.
