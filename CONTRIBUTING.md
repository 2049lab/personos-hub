[PersonOS Hub](README.md) · [Format v1](docs/format.md) · [Catalog](index.json)

# Contributing a connector

Start with the [standalone Hub scaffold](docs/develop.md) or an existing package. Keep each collector focused on one useful operation. For example, an importer reads one user-selected file. A recurring sync also needs a scope, a durable cursor and a replay test. Advance a cursor only after accepted writes. A scheduled snapshot that can only read a bounded window must disclose the window and any gaps. Label it as a snapshot and never claim complete incremental coverage on the strength of replay tests. Use synthetic fixtures throughout.

1. Pick a stable lowercase ID. Create `connectors/<id>/connector.json` using the [format](docs/format.md). The [file importer](connectors/file-import/connector.json) is a small example. Keep the package version independent of any upstream tool or nested extension.
2. Put the adapter and its tests in that directory. Document setup, permissions, saved records and how to stop collection. Link the guide from both the [English](README.md) and [Chinese](README.zh-CN.md) homepages. Retain dependency and license notices.
3. Test invalid input, permission loss and repeated calls offline. Use a temporary home and a fake service for account flows.
4. Run the checks below and send a pull request with the manifest, index, implementation and tests. Explain the scope and list any device or account checks you could not run. Avoid real exports, private endpoints, tokens, screenshots of user data and machine-specific paths.

A catalog entry does not install code or grant access. For an existing [installable format](docs/format.md#installable-packages), validate the manifest, increment its version and test a local ZIP. New native interfaces require a change in [PersonOS](https://github.com/2049lab/PersonOS/tree/feat/personos-hub#build-from-source) that binds the adapter and pins its reviewed commit in the `Hub` submodule. Review the source diff, the permission change and the host tests together. An earlier pin restores the previous sources.

## Admission

A collector must identify the personal record, owner, time and minimum authorized scope. Show how a new event or interval leads to a stored record without a model or chat prompt. Imports and clips require an explicit user action. For a recurring source, document how a retry, account switch, edit, cancellation and permission loss affect the next batch. Persist progress only after acceptance. A listing, login or sample response alone stays outside the collector index.

## Check your changes

Use Python 3.11+, Node.js 22+ and Git 2.30+ at `/usr/bin/git` from the repository root. Regenerate the index after editing a manifest.

```sh
python3 -IB scripts/catalog.py --write
python3 -IB scripts/checks.py
```

For a documentation-only change, run `python3 -IB scripts/check_docs.py`. It verifies local file links, artwork and a homepage entry for each collector. To validate a separate Hub with the same tools, add `--root /path/to/checkout` to the catalog or documentation check.

## Prove collection before listing

Run `python3 -IB scripts/connector.py check .` to validate this checkout without executing a worker. The same command accepts a local checkout of another Hub. Run executable tests only in a reviewed checkout.

For a public snapshot worker, add a synthetic case to `tests/cases_<group>.py`. [The package tests](tests/test_worker_contract.py) discover these files automatically. Each file exports a `cases()` function returning a dictionary keyed by unique package ID. Each case supplies the fields sent by the Mac, an ordered sequence of expected HTTPS or CLI responses or a selected input file, and a distinctive piece of expected content. Use [the Google examples](tests/cases_google.py) or [the file and API examples](tests/cases_media.py). Keep extra reader checks in `tests/test_<group>.py` so the offline suite can run them alongside the shared checks. The test builds a ZIP, stages only its declared modules, and runs the entry point with a fresh output directory each time. It requires useful nonempty output, declared sources, valid records, identical replay and no publication on denied access or missing input. A production run with no new records may still succeed.

Add a matching host test for a file profile, native collector or local client bridge. The Mac suite also imports the synthetic snapshots and repeats the import to check deduplication. Record live authorization and device tests separately. Fixtures alone do not verify a provider's current behavior, token lifetime or uninterrupted operation.

## Where to test

| Surface | Check |
| --- | --- |
| Catalog, browser core, agent clients, WeFlow, cloud icons | `python3 -IB scripts/checks.py` from this checkout |
| Local agent reader | `python3 connectors/agent-sessions/build.py` on macOS with Git, Xcode and Go 1.27.3+ |
| Browser integration | [Temporary Chrome profile and native bridge](connectors/browser/README.md#测试) |
| Swift imports and local sync | `bash Tests/run.sh --imports` and `bash Tests/run.sh` from the PersonOS checkout |
| Cloud and Sayver | `bash Tests/run.sh --cloud` from PersonOS. The host stages the Node adapters together with its locked dependencies and a mock endpoint |
| Agent approval | `bash Tests/run.sh --access` and `bash Tests/run.sh --trust` from PersonOS |
| Mac app activity | [Offline counter checks](connectors/app-activity/README.md#test-the-counter) on macOS 26 with Xcode |
| HealthKit | Generate the iPhone project from PersonOS and build for the simulator. Exercise permission, interruption and resume on a test device |

The [Git Activity](connectors/git-activity/README.md) contract uses real Git commands against disposable local repositories. It exercises author selection, replay and the loss of one repository in a multi-repository grant. The catalog checks do not contact upstream accounts. Go and host builds may download dependencies. Source packages share the host's existing interfaces. A Swift adapter can depend on host types and a Python worker can expect the archive API at runtime. Keep account secrets, user approvals and durable storage in PersonOS.

For a security report, follow the [PersonOS security policy](https://github.com/2049lab/PersonOS/security/policy). Keep sensitive details out of public issues.


## Test a distribution

Run `python3 -IB scripts/bundle.py --output .build/packages` with a new output path. Each archive contains one manifest and its declared files. Verify the archive set with `cd .build/packages && shasum -a 256 -c SHA256SUMS`. On pushes to main, the Checks workflow stores the ZIP set and checksums for that revision for 30 days. CI packaging never executes an installation script.
