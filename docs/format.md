# Hub catalog v1

A Hub is a Git repository. Each immediate child of `connectors/` is one source package with a `connector.json`. An adapter may support several upstream services. A provider with two capabilities can appear in more than one package. A package ID is unique within its repository. Consumers must keep the repository and revision alongside the ID.

| Field | Required value |
| --- | --- |
| `format` | Integer 1 |
| `id` | Lowercase ASCII letters and digits separated by single hyphens, starts with a letter, matches the directory |
| `name` | Plain display name |
| `version` | Three nonnegative integers, e.g. `0.1.0`. Independent of the host release and any nested browser or Agent package versions |
| `platforms` | Nonempty subset of `macos`, `ios` |
| `capabilities` | Nonempty subset of `import`, `sync`, `clip`, `preview`, `query`, `notify`, `request-read` |
| `permissions` | Nonempty subset of `selected-files`, `session-files`, `local-client`, `local-bridge`, `network`, `healthkit`, `browser-page`, `approved-excerpts` |
| `sources` | Nonempty list of upstream identifiers. Start with a lowercase letter or digit and use lowercase letters, digits, underscores or hyphens. Source-specific catalogs may list their individual services separately. |

Use a regular UTF-8 file up to 64 KiB. Duplicate keys and symbolic links are rejected. Names contain printable characters with no surrounding whitespace. Lists contain unique strings. Additional fields require a new format. Use `import` for an explicit input, `sync` for ongoing collection, `clip` for a browser capture, `preview` for a sample, `query` for on-demand upstream reads and `notify` for signaling the host. Pair `request-read` with `approved-excerpts` in both directions. Only the host may release approved excerpts. Permissions describe expected access, they grant none.

Run `python3 -IB scripts/catalog.py --write` to regenerate `index.json`. The index holds `format` and `connectors`, ordered by ID. Each row repeats the manifest fields and adds the relative `manifest` path. A repository root can also be passed with `--root PATH`. No network, scripts from package directories or personal data are needed. Commit the generated index with the manifests.

Only ship reviewed source at a pinned revision. Consumers select integrations explicitly. Catalog entries are metadata and never executable instructions. A new index or a different repository cannot replace the code in a host build. Do not put credentials, account details, local profiles, private service endpoints or raw exports in catalog fields or fixtures.
