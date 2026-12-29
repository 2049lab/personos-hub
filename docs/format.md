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
| `sources` | Nonempty list of upstream identifiers. Start with a lowercase letter or digit and use lowercase letters, digits, underscores or hyphens. For scheduled snapshots include each emitted `source` value. Keep any upstream aliases needed for discovery. Source-specific catalogs may list their individual services separately. |

Use a regular UTF-8 file up to 64 KiB. Duplicate keys and symbolic links are rejected. Names contain printable characters with no surrounding whitespace. Lists contain unique strings. Additional fields require a new format.

## What starts collection

| Mode | Trigger | Example |
| --- | --- | --- |
| `triggered` | A discrete source or user event | End of an agent turn, confirmed file import, browser clip or new visit to an approved site |
| `scheduled` | Recurring reconciliation within an authorized scope | A foreground HealthKit poll, WeFlow sync or local Git scan |
| `continuous` | A live subscription that stops with the source or permission | Folder change stream, page observer or [foreground app changes](../connectors/app-activity/README.md) |

A collector can use multiple modes, such as a folder watcher backed by a periodic scan. A request to a model, a search, a setup preview or an account check cannot be a collection mode. The host owns scheduling, permission checks, checkpoints and cancellation. A manual retry of scheduled work does not create a new mode.

Use `import` for explicit input, `sync` for ongoing collection and `clip` for browser capture. Access clients may signal the host with `notify`. Pair `request-read` with `approved-excerpts` in both directions. Only the host may release approved excerpts. Permissions describe expected access, they grant none.

A native `local-client` collector can expose multiple independently authorized sources. [Apple Calendar and Reminders](../connectors/apple-planner/README.md) declares `calendar` and `reminders` in one Mac package. The host requests each system permission separately and restricts reads to the calendars or lists the user selects. An empty selection grants access to no items. The catalog declares no executable runtime for this integration.

Run `python3 -IB scripts/catalog.py --write` to regenerate `index.json`. The index holds `format`, `connectors` for collectors and `support` for all other packages. Both arrays are ordered by ID. Each row repeats the manifest fields and adds the relative `manifest` path. A repository root can also be passed with `--root PATH`. A host can require its selected packages with `--require browser agent-access`. A missing ID fails validation. No network, scripts from package directories or personal data are needed. Commit the generated index with the manifests.

## Installable packages

Hosts that predate the optional runtime field must keep their previous Hub pin. A newer host still accepts source-only manifests. Native code and new protocols require a reviewed host release. A compatible package can be added without compiling PersonOS.

| Runtime | Contract |
| --- | --- |
| [`file-profile-v1`](../connectors/mail-exports/connector.json) | Declare `extensions` from one family supported by the [validator](../scripts/catalog.py). Use `selected-files`, `scheduled` and `sync`. Only the user can select a folder. The parser runs in the host. |
| [`python-worker-v1`](../connectors/weflow/connector.json) | Declare a `files` map of repository-relative paths and lowercase SHA-256 digests. The host checks the entry protocol and the complete file set. A worker runs with the full permissions of the current user. |

The Mac reads the default index from the app while offline. Refreshing retrieves the public repository index and any user-added HTTPS Git repositories or local checkouts. Installation checks the SHA-256 of the sorted, compact UTF-8 manifest without the index-only path, then checks every declared worker file. A checksum identifies the reviewed bytes. It cannot establish publisher identity. Review the source before installing executable workers.

```sh
python3 -IB scripts/catalog.py --write
python3 -IB scripts/package.py --output .build/packages mail-exports weflow
```

Each ZIP contains a root `connector.json` and only the listed payloads at their original paths. No extraction scripts are supported. The host also accepts a local manifest or its parent directory. Use a higher version for changed bytes. Updates require confirmation and a new connection. Removing a source keeps installed packages. Uninstalling stops the collector and preserves previously saved records.

Do not put credentials, account details, local profiles, private service endpoints or raw exports in catalog fields or fixtures.


### Host integrations

Every Python package must match one complete entry protocol. The catalog validator, community tool and Mac share the manifest checks. A host must also recognize the exact integration ID and file set before installation. Satisfying the file layout alone never authorizes execution.

| Integration | Required modules | Modes and permissions |
| --- | --- | --- |
| Scheduled snapshot | One `collect.py`, optional helper modules with unique filenames | See below |
| Local client bridge | `connectors/<id>/<id>_sync.py` and `shared/sync_catalog.py` | Scheduled sync, local client only |
| WeFlow bridge | `connectors/weflow/worker/wechat_sync.py` and `connectors/weflow/worker/wechat_reader.py` | Triggered and scheduled, sync and import, local client and selected files |

Bridge workers use a host-specific calling convention and need a matching host integration test. For a new standalone package, use a scheduled snapshot or a file profile.

### Scheduled snapshot workers

A scheduled collector can ship a new integration without a client rebuild. See [Telegram](../connectors/telegram/connector.json) and [the entry point](../shared/snapshots/collect.py). Only the fixed name `collect.py` is executed. Set `collection` to `["scheduled"]`, `capabilities` to `["sync"]` and `permissions` to `["local-client", "selected-files"]` or `["local-client", "network"]`. Use unique basenames. Verified files are staged flat in a private temporary directory for each run.

After installation the user must grant collection separately. The host launches Python 3.11 with `-IB` and sends one JSON object on stdin. Fields include `id` and an absolute `output` directory. A single-file worker receives `input` and an opaque `account` label. Network workers receive `token`, or service-specific credentials from the connection form. Never echo credentials. Write complete [task snapshots](../connectors/task-feed/README.md) into output as visible, regular `.posfeed` files. Exit zero for success, including an empty result, and nonzero to discard the run. Do not start background jobs. A run has 180 seconds. Reuse stable record IDs.

A network snapshot can use an existing local CLI session. Declare both `connectors/<id>/collect.py` and `connectors/<id>/cli_account.py` in `runtime.files`. On compatible Mac builds this pair selects email confirmation in the connection form. The worker receives `id`, `output` and the confirmed email in `account`, with no token from PersonOS. Only `collect.py` runs as the entry point. Use the helper to check the CLI account on each pass. If login expires, identity cannot be verified or the email changes, exit with a failure before writing any records. Document the CLI's read permissions and login steps. Use a different helper name for workers that need a token.

For connectors with extra setup requirements, check the package guide for the required Mac version and supported fields. The generic network form sends a token. Channel, workspace and document selection require a matching setup form.

Some forms send both `token` and `account`. For [Habitica](../connectors/habitica/README.md), `account` is the service's user ID. For [Habitify](../connectors/habitify/README.md) and [RescueTime](../connectors/rescuetime/README.md), the response lacks a stable account ID. The user supplies a unique label for each account and keeps it across key rotations. A label separates records but cannot verify the signed-in user. Never derive a record ID from a credential.

Only explicitly supported OAuth workers receive a private stdout pipe. When the provider replaces a refresh token, emit exactly one ASCII JSON line containing only `refreshToken` and flush before reading data. The host limits this line to 8 KiB, replaces the matching Keychain entry and never imports the line. Keep stdout empty otherwise. Microsoft device sign-in and renewal stay with the host. Its worker only receives the short-lived access token, identity pin and selected scope.

Mac checks a selected export every minute and runs connected accounts and selected repositories every 15 minutes while the host is available. Updating or removing a plugin revokes its grant. A Python worker is **not sandboxed**. Review all files, permissions and provenance before trusting a worker. A checksum alone cannot authenticate the author.

### Selected Git repositories

[Git Activity](../connectors/git-activity/README.md) uses the scheduled `python-worker-v1` contract with `local-client` and `selected-files`. Its `runtime.files` includes both `connectors/<id>/collect.py` and `connectors/<id>/repository_scope.py`. Compatible Mac builds show a repository picker. A grant covers 1–12 selected working copies and one author email. The collector reads local Git objects directly, including commits that have not been pushed.

| Input | Value |
| --- | --- |
| `id` | `git-activity` |
| `output` | Absolute path to a private directory for the current run |
| `account` | The author email used to filter commits |
| `repositories` | A string containing a JSON array of absolute repository root paths |

Only `collect.py` runs as the entry point. It checks every selected root before publishing a batch. If any selection becomes unavailable, the run fails without publishing a partial result. A run with no matches succeeds without a feed. Each match uses the commit SHA as its record ID, so a repeated scan or a commit shared across branches keeps the same identity.
