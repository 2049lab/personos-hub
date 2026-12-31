[PersonOS Hub](../README.md) · [Contribute](../CONTRIBUTING.md) · [Catalog](../index.json)

# Hub catalog v1

A Hub is a Git repository or local checkout. Each package has a manifest at `connectors/<id>/connector.json`. IDs are unique within a repository, so clients must store the repository and revision with the ID. One adapter can serve multiple providers, and separate packages can support different features of the same provider.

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

Save the manifest as a regular UTF-8 file of at most 64 KiB. The validator rejects symbolic links and duplicate keys. Use printable names without leading or trailing whitespace, and unique strings in each list. New fields require a new format.

## What starts collection

| Mode | Trigger | Example |
| --- | --- | --- |
| `triggered` | A discrete source or user event | End of an agent turn, confirmed file import, browser clip or new visit to an approved site |
| `scheduled` | Recurring reconciliation within an authorized scope | A foreground HealthKit poll, WeFlow sync or local Git scan |
| `continuous` | A live subscription that stops with the source or permission | Folder change stream, page observer or [foreground app changes](../connectors/app-activity/README.md) |

A collector can use multiple modes. For example, a folder watcher with a periodic scan declares both `continuous` and `scheduled`. A manual retry still counts as scheduled work. Model requests, searches, setup previews and account checks are outside collection. The host handles scheduling, permission checks, checkpoints and cancellation.

Use `import` for explicit input, `sync` for ongoing collection and `clip` for browser capture. Access clients may signal the host with `notify`. Always declare `request-read` and `approved-excerpts` together. The manifest describes the access a package needs. It grants no permissions. Only the host can release approved excerpts.

A native `local-client` collector can expose multiple independently authorized sources. [Calendar & Reminders](../connectors/apple-planner/README.md) declares `calendar` and `reminders` in one Mac package. The host requests each system permission separately and restricts reads to the calendars or lists the user selects. An empty selection returns no items. The catalog declares no executable runtime for this integration.

[Mail](../connectors/apple-mail/README.md) (`apple-mail`, source `mail`) and [Contacts](../connectors/apple-contacts/README.md) (`apple-contacts`, source `contacts`) are separate native Mac collectors. Both declare `scheduled`, `sync` and `local-client` with no `runtime`. The Mac app owns the readers, system permission prompts, selection and 15-minute schedule. Updating the catalog alone cannot enable either reader on an older Mac build.

- Mail starts with the last seven days in the selected mailboxes and follows new messages. It saves subjects, receipt times and links back to Mail when available. Sender is optional. Message bodies and attachments are excluded.
- Contacts checks the selected sources, groups or individual cards. It saves names and organizations. Phone numbers and email addresses have separate opt-ins. Contacts from different accounts keep distinct identities.

## Index

Run `python3.11 -IB scripts/catalog.py --write` to regenerate `index.json`. The top-level `format` stays at 1. The generator groups packages by their declared runtime files. Each row repeats the manifest fields and adds the relative `manifest` path. Each array is ordered by ID, and an ID may occur only once in the entire index.

| Array | Contents |
| --- | --- |
| `connectors` | Collectors that use the existing host contracts. Always present, even when empty. |
| `scoped` | Collectors requiring a [build 22 connection form](#connection-forms-in-mac-build-22). Omit this array if it would be empty. |
| `support` | Access clients and compatibility adapters. Always present, even when empty. |

Older Mac clients can ignore `scoped` and keep reading `connectors`. Newer clients combine `connectors` and `scoped` for discovery, installation and updates. In Python, `catalog.collectors(index)` returns both lists together, sorted by ID. Keep `scoped`, [`disclosures`](#connection-preview) and [`listings`](#community-listings) at the top level.

Pass a repository root with `--root PATH`. A host can require packages across all three arrays with `--require browser agent-access`. A missing ID fails validation. No network, scripts from package directories or personal data are needed. Commit the generated index with the manifests.

The public Hub admits the official collectors in [`OFFICIAL_COLLECTORS`](../scripts/catalog.py) and community releases with validated listings. A change to the official set requires a corresponding review of the list. Access clients and adapters remain in `support`. Independent markets choose their own collectors.

`OFFICIAL_UNLISTED` reserves IDs and keeps their sources available for compatibility and offline regression tests. The public index, connection previews and release bundles omit those IDs. The Mac applies the same policy to cached and refreshed official feeds.

## Community listings

The default market can distribute a collector released by another GitHub user or organization. The [publishing workflow](publishing.md) pins the upstream release, creates a mirror under `connectors/<id>/` and writes one `listings/<id>.json` file. A registration is a regular UTF-8 JSON file up to 4 KiB. It has exactly these six string fields.

| Field | Meaning |
| --- | --- |
| `publisher` | GitHub user or organization that owns the release repository. Match the owner in `repository` exactly. |
| `repository` | Public `https://github.com/owner/repo` URL, without credentials, a `.git` suffix, query or fragment. |
| `directory` | Path to the upstream Hub root within the repository, or `""` at the repository root. For `packages/reading/connectors/bookmarks/connector.json`, use `packages/reading`. |
| `revision` | Full upstream commit ID, 40 lowercase hexadecimal digits. The review applies to these bytes even if a branch or tag moves. |
| `version` | Version in the mirrored `connector.json`. |
| `digest` | Lowercase SHA-256 of the canonical mirrored manifest. Omit the index-only `manifest` path, sort object keys recursively, use compact separators and encode as UTF-8 with non-ASCII text preserved. See `manifest_digest` in the [validator](../scripts/catalog.py). |

The generator puts these objects into the optional top-level `listings` map keyed by collector ID. It omits the map when empty. Each key must identify a collector with a connection preview and either a file profile or a scheduled snapshot worker. The mirror stores runtime files within the package directory, preserving their bytes and unique filenames. Paths in the mirror may differ from those upstream, so compute the digest after generating the mirror.

Clients install the reviewed copy from the selected market. Keep the installed version’s origin with the receipt and distinguish the market from the publisher’s repository. Require the user to confirm any change of source. Catalog labels alone grant no official status, publishing rights or data access. Older clients can ignore `listings` and still read v1 entries. See [review and transfers](review.md#release-and-maintenance).

## Installable packages

Hosts that predate the optional runtime field must keep their previous Hub pin. A newer host still accepts source-only manifests. Native code and new protocols require a reviewed host release. A compatible package can be added without compiling PersonOS.

| Runtime | Contract |
| --- | --- |
| [`file-profile-v1`](../connectors/mail-exports/connector.json) | Declare `extensions` from one family supported by the [validator](../scripts/catalog.py). Use `selected-files`, `scheduled` and `sync`. Only the user can select a folder. The parser runs in the host. |
| [`python-worker-v1`](../connectors/weflow/connector.json) | Declare a `files` map of repository-relative paths and lowercase SHA-256 digests. The host checks the entry protocol and the complete file set. A worker runs with the full permissions of the current user. |

The Mac reads the default index from the app while offline. Refreshing retrieves the public repository index and any user-added HTTPS Git repositories or local checkouts. Installation checks the SHA-256 of the sorted, compact UTF-8 manifest without the index-only path, then checks every declared worker file. A checksum identifies the reviewed bytes. It cannot establish publisher identity. Review the source before installing executable workers.

```sh
python3.11 -IB scripts/catalog.py --write
python3.11 -IB scripts/package.py --output .build/packages mail-exports weflow
```

Each ZIP contains a root `connector.json` and only the listed payloads at their original paths. No extraction scripts are supported. The host also accepts a local manifest or its parent directory. Use a higher version for changed bytes. Updates require confirmation and a new connection. Removing a source keeps installed packages. Uninstalling stops the collector and preserves previously saved records.

Do not put credentials, account details, local profiles, private service endpoints or raw exports in catalog fields or fixtures.

### Host integrations

Every Python package must match one complete entry protocol. The catalog validator, community tool and Mac share the manifest checks. For host-specific bridges, the host must also recognize the exact integration ID and file set before installation. Satisfying the file layout alone never authorizes execution.

| Integration | Required modules | Modes and permissions |
| --- | --- | --- |
| Scheduled snapshot | One `collect.py`, optional helper modules with unique filenames | See below |
| Local client bridge | `connectors/<id>/<id>_sync.py` and `shared/sync_catalog.py` | Scheduled sync, local client only |
| WeFlow bridge | `connectors/weflow/worker/wechat_sync.py` and `connectors/weflow/worker/wechat_reader.py` | Triggered and scheduled, sync and import, local client and selected files |

Bridge workers use a host-specific calling convention and need a matching host integration test. For a new standalone package, use a scheduled snapshot or a file profile.

### Scheduled snapshot workers

The default catalog currently offers local sources and file imports. Existing installations and independent markets may still use the network contracts below. A package ID alone cannot request browser sign-in from the host.

A scheduled collector can ship a new integration without a client rebuild. See [Telegram](../connectors/telegram/connector.json) and [the entry point](../shared/snapshots/collect.py). Only the fixed name `collect.py` is executed. Set `collection` to `["scheduled"]` and `capabilities` to `["sync"]`. Standard snapshots use `["local-client", "selected-files"]` or `["local-client", "network"]`. The [local form](#connection-forms-in-mac-build-22) uses only `local-client`. Use unique basenames. Verified files are staged flat in a private temporary directory for each run.

After installation the user must grant collection separately. The host launches Python 3.11 with `-IB` and sends one JSON object on stdin. Fields include `id` and an absolute `output` directory. A single-file worker receives `input` and an opaque `account` label. A network worker receives the fields for its connection form. Never echo credentials. Write complete [task snapshots](../connectors/task-feed/README.md) into output as visible, regular `.posfeed` files. Exit zero for success, including an empty result, and nonzero to discard the run. Do not start background jobs. A run has 180 seconds. Reuse stable record IDs.

A network snapshot can use an existing local CLI session. Declare both `connectors/<id>/collect.py` and `connectors/<id>/cli_account.py` in `runtime.files`. On compatible Mac builds this pair selects email confirmation in the connection form. The worker receives `id`, `output` and the confirmed email in `account`, with no token from PersonOS. Only `collect.py` runs as the entry point. Use the helper to check the CLI account on each pass. If login expires, identity cannot be verified or the email changes, exit with a failure before writing any records. Document the CLI's read permissions and login steps. Use a different helper name for workers that need a token.

For connectors with extra setup requirements, check the package guide for the required Mac version and supported fields. The generic network form sends a token. Channel, workspace and document selection require a matching setup form.

Legacy [GitLab](../connectors/gitlab/README.md) 0.3.0 installations include `gitlab_instance.py`. An omitted or empty `instance` uses GitLab.com with the original account and record IDs. For a self-managed instance, the host must bind an HTTPS base URL to the token and send both together. Never pass a self-managed token to an older worker or host that lacks the instance field.

Some legacy forms send both `token` and `account`. For [Habitica](../connectors/habitica/README.md), `account` is the service's user ID. For [Habitify](../connectors/habitify/README.md), the response lacks a stable account ID. The user supplies a unique label for each account and keeps it across key rotations. A label separates records but cannot verify the signed-in user. Never derive a record ID from a credential.

Only explicitly supported OAuth workers receive a private stdout pipe. When the provider replaces a refresh token, emit exactly one ASCII JSON line containing only `refreshToken` and flush before reading data. The host limits this line to 8 KiB, replaces the matching Keychain entry and never imports the line. Keep stdout empty otherwise. Microsoft device sign-in and renewal stay with the host. Its worker only receives the short-lived access token, identity pin and selected scope.

While running, the Mac checks selected exports and directory snapshots about once a minute. Local app snapshots such as Notes and Things, along with selected Git repositories, run about every 15 minutes. Updating or removing a plugin revokes its grant. A Python worker is **not sandboxed**. Review all files, permissions and provenance before trusting a worker. A checksum alone cannot authenticate the author.

### Connection forms in Mac build 22

A scheduled `python-worker-v1` snapshot selects one of the following forms by including the corresponding helper module alongside `collect.py` in `runtime.files`. The helper and entry point may live under `shared/` or `connectors/<id>/`. The host matches the basename and stages the declared bytes using the usual digest checks. Only `collect.py` runs as the entry point. The generator places these workers in `scoped`.

| Helper | Exact permissions | Fields in addition to `id` and `output` |
| --- | --- | --- |
| `local_scope.py` | `local-client` | `account` identifies the local scope, such as a folder, tag or project. No token. |
| `session_scope.py` | `local-client`, `network` | `account` identifies the expected signed-in CLI user. Verify the active session on every run. No token. |
| `directory_scope.py` | `local-client`, `selected-files` | `input` is the absolute path of the selected directory. `account` is the fixed string `local`. No token. |
| `account_scope.py` | `local-client`, `network` | `account` is a stable label or resource ID. `token` contains the credential. Anki permits an empty token if no API key is configured. |

The four helpers are mutually exclusive. A worker using one of them cannot also declare `cli_account.py`, `repository_scope.py` or `gitlab_instance.py`. Declare only the permissions in the table. If a session expires, the identity changes or a selected directory is unavailable, fail the run before publishing. Never fall back to a different account, folder or service. Test directory readers against a disposable directory. The single-file fixture runner cannot grant a directory.

### Instance connections

The following examples describe legacy installations and independent markets.

[Memos](../connectors/memos/) and [Audiobookshelf](../connectors/audiobookshelf/) are account workers. In build 23 the user enters a base HTTPS address and, where required, a separate scope. Changing the address clears the token. For build 22, supply the combined value in the account field.

| Package | Example of the `account` field sent to the worker |
| --- | --- |
| Memos | `https://notes.example.org` |
| [Audiobookshelf](../connectors/audiobookshelf/) | `https://listen.example.org` |
| linkding | `https://books.example.org/prefix#reader` |
| Home Assistant | `https://house.example.org:8123#light.study,sensor.study_temperature` |

The scope after `#` is parsed locally. Only fixed API paths on this server receive a credential. No redirect is followed. The authority, path prefix and service are part of every account identity. Audiobookshelf checks the signed-in listener before and after fetching sessions. Memos checks the authenticated author. linkding uses a user-supplied account label. Home Assistant identifies the selected home and its devices, which may be shared.

### Selected Git repositories

[Git Activity](../connectors/git-activity/README.md) uses the scheduled `python-worker-v1` contract with `local-client` and `selected-files`. Its `runtime.files` includes both `connectors/<id>/collect.py` and `connectors/<id>/repository_scope.py`. Compatible Mac builds show a repository picker. A grant covers 1–12 selected working copies and one author email by default. With build 23 and Git Activity 0.2 or newer a user can enter up to five emails. Each matched commit retains the account identity derived from its actual author email. The collector reads local Git objects directly, including commits that have not been pushed.

| Input | Value |
| --- | --- |
| `id` | `git-activity` |
| `output` | Absolute path to a private directory for the current run |
| `account` | One author email or a comma-separated list of explicitly chosen addresses |
| `repositories` | A string containing a JSON array of absolute repository root paths |

Only `collect.py` runs as the entry point. It checks every selected root before publishing a batch. If any selection becomes unavailable, the run fails without publishing a partial result. A run with no matches succeeds without a feed. Each match uses the commit SHA as its record ID, so a repeated scan or a commit shared across branches keeps the same identity.

## Connection preview

In this Hub, place `disclosure.json` beside each collector’s manifest. Other Hubs may omit it. Write one line of plain text per field and keep setup instructions in the guide.

| Field | What to show | Character limit |
| --- | --- | ---: |
| `reads` | What the worker actually reads | 62 |
| `saves` | Fields saved to the library | 66 |
| `example` | One fictional record using those fields | 72 |

The generator stores the preview in `index.disclosures[collectorID]`. Editing it alone leaves the package digest and permissions unchanged. The host reads the schedule from the active runtime. A local ZIP can reuse a bundled preview only when the full manifest matches.

## Processing records

A scheduled worker can apply a [record policy](customize.md) to each six-field record before publishing. The function may skip a record or rewrite its title and text. It must preserve the record ID, source, account and timestamp. The policy ships with the reviewed package and runs with the worker’s permissions.

## Mail progress for Mac build 24 and later

For legacy Gmail, Microsoft 365 and Zoho Office installations, the host sets `PERSONOS_MAIL_CURSOR=1` on packages that declare `shared/mail/mail_cursor.py`. Gmail 0.3.0 saves the subject, receipt time and a link to the original message by default. It sets `PERSONOS_MAIL_SUBJECT_ONLY=1` to omit sender details. In this mode the Gmail text field contains the title and link. The optional sender setting, existing grants and locally customized policies use the original metadata feed. With mail selected, the worker reads the last accepted `.mail-state.json` in the private output folder, if present, and writes `.mail-next.json` on success, including empty batches. Each file is a JSON object with integer `version` 1, an opaque account identifier `owner`, an object `state` and boolean `more`, up to 160 KiB. Use only paging state, IDs and timestamps. Keep credentials out of progress files.

The host accepts progress after all visible feeds import successfully under the same grant. If a run fails, replay from the last accepted progress using the same record identities. A backlog schedules another check after 30 seconds. Normal checks run every 15 minutes. A new grant starts a fresh seven-day mail window. Older hosts use the existing snapshot interface.

## Compatibility and versioning

The [public submission process](../CONTRIBUTING.md) uses this v1 contract. Anyone can implement a compatible collector without an agent SDK. Choose a [record policy](customize.md) to change which records to keep, a scheduled worker to read a new source through a supported connection, or a profile to reuse a file parser. Discovery reads the index and manifests without running the collector. A listing, example or ZIP grants no access.

Keep the package ID stable across releases. Record identity must survive retries and remain scoped to the authorized account. Preserve the meanings of the source, account and record ID. Review a migration before changing them. Document whether a source is an import, bounded snapshot or incremental sync. A checkpoint represents accepted writes.

Use a numeric `major.minor.patch` package version independent of the catalog format and upstream version. Increment the patch for a compatible fix, minor for a compatible feature and major for an incompatible contract change with a migration. A major version cannot grant new access. Any wider scope needs a design review and explicit user approval before collection.

For public PRs, the [change check](../scripts/review_changes.py) rejects collector downgrades and requires a higher version for changes to an installable collector's manifest fields other than its display name. This includes hashes of shared files. For official packages, guide and connection preview edits alone can keep the version. For a community update, publish a higher version upstream and follow the [listing workflow](publishing.md). Regenerate the index after manifest or preview edits. New collectors need a preview, and removing an existing preview fails the check. Reviewers assess changes to actual behavior and any removals using the [review guide](review.md).
