# Contributing a connector

Start with the smallest useful operation. For example, an importer reads one user-selected file. A recurring sync also needs a scope, a durable cursor and a replay test. Use synthetic fixtures throughout.

1. Pick a stable lowercase ID. Create `connectors/<id>/connector.json` using the [format](docs/format.md). The [file importer](connectors/file-import/connector.json) is a small example. Keep the package version independent of any upstream tool or nested extension.
2. Put the adapter and its tests in that directory. Explain the upstream API or file format, the data read, the permission prompt, how to stop access and what happens to saved records. Record third-party licenses and dependencies.
3. Regenerate the index with `python3 -IB scripts/catalog.py --write`. Run `python3 -IB scripts/checks.py`. Include deterministic, offline tests for invalid input, permission loss and repeated calls. Use a temporary home and a fake service for account flows.
4. Send a pull request with the manifest, index, implementation and tests. Explain the scope and list any device or account checks you could not run. Avoid real exports, private endpoints, tokens, screenshots of user data and machine-specific paths.

A manifest is descriptive. A new integration needs an explicit host binding. A PersonOS change can adopt the reviewed Hub commit by updating its `Hub` submodule. Review the source diff, the permission change and the host tests together. An earlier pin restores the previous sources.

## Admission

A collector must identify the personal record, owner, time and minimum authorized scope. Show how a new event or interval leads to a stored record without a model or chat prompt. Imports and clips require an explicit user action. For a recurring source, document how a retry, account switch, edit, cancellation and permission loss affect the next batch. Persist progress only after acceptance. A listing, login or sample response alone stays outside the collector index.

## Where to test

| Surface | Check |
| --- | --- |
| Catalog, browser core, agent clients, WeFlow, cloud icons | `python3 -IB scripts/checks.py` from this checkout |
| Local agent reader | `python3 connectors/agent-sessions/build.py` on macOS with Git, Xcode and Go 1.27.3+ |
| Browser integration | [Temporary Chrome profile and native bridge](connectors/browser/README.md#测试) |
| Swift imports and local sync | `bash Tests/run.sh --imports` and `bash Tests/run.sh` from the PersonOS checkout |
| Cloud and Sayver | `bash Tests/run.sh --cloud` from PersonOS. The host stages the Node adapters together with its locked dependencies and a mock endpoint |
| Agent approval | `bash Tests/run.sh --access` and `bash Tests/run.sh --trust` from PersonOS |
| HealthKit | Generate the iPhone project from PersonOS and build for the simulator. Exercise permission, interruption and resume on a test device |

The catalog checks do not contact upstream accounts. Go and host builds may download dependencies. Source packages share the host's existing interfaces. A Swift adapter can depend on host types and a Python worker can expect the archive API at runtime. Keep account secrets, user approvals and durable storage in PersonOS.

For a security report, follow the [PersonOS security policy](https://github.com/2049lab/PersonOS/security/policy). Keep sensitive details out of public issues.
