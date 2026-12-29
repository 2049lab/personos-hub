[PersonOS Hub](../README.md) · [Contribute](../CONTRIBUTING.md) · [Catalog](../index.json)

# Hub catalog v1

A Hub is a Git repository or a local checkout. Each immediate child of `connectors/` is one source package with a `connector.json`. An adapter may support several upstream services. A provider with two capabilities can appear in more than one package. A package ID is unique within its repository. Consumers must keep the repository and revision alongside the ID.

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
| `runtime` | Optional for macOS collectors. Supported contracts are listed below. Omit for host-native packages. |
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

## Installable packages

Hosts that predate the optional runtime field must keep their previous Hub pin. A newer host still accepts source-only manifests. Native code and new protocols require a reviewed host release. A compatible package can be added without compiling PersonOS.

| Runtime | Contract |
| --- | --- |
| [`file-profile-v1`](../connectors/mail-exports/connector.json) | Declare `extensions` from one family supported by the [validator](../scripts/catalog.py). Use `selected-files`, `scheduled` and `sync`. Only the user can select a folder. The parser runs in the host. |
| [`python-worker-v1`](../connectors/weflow/connector.json) | Declare a `files` map of repository-relative paths and lowercase SHA-256 digests. The host accepts only known package IDs and exact file sets. A worker runs with the full permissions of the current user. |

The Mac reads the default index from the app while offline. Refreshing retrieves the public repository index and any user-added HTTPS Git repositories or local checkouts. Installation checks the SHA-256 of the sorted, compact UTF-8 manifest without the index-only path, then checks every declared worker file. A checksum identifies the reviewed bytes. It cannot establish publisher identity. Review the source before installing executable workers.

```sh
python3 -IB scripts/catalog.py --write
python3 -IB scripts/package.py --output .build/packages mail-exports weflow
```

Each ZIP contains a root `connector.json` and only the listed payloads at their original paths. No extraction scripts are supported. The host also accepts a local manifest or its parent directory. Use a higher version for changed bytes. Updates require confirmation and a new connection. Removing a source keeps installed packages. Uninstalling stops the collector and preserves previously saved records.

Do not put credentials, account details, local profiles, private service endpoints or raw exports in catalog fields or fixtures.
