[PersonOS Hub](README.md) · [Collector protocol](docs/format.md) · [Review guide](docs/review.md)

# Contribute to PersonOS Hub

You can open issues and pull requests in English or Chinese. Keep the two project READMEs in sync. For other guides, write each topic once and link to it.

| I want to… | Start here |
| --- | --- |
| Build my own collector | [Create and test a sample](docs/develop.md#first-collector) on Linux or macOS with Git and Python 3.11+. To join the default market, [publish a release](docs/publishing.md) and [submit it for review](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml). |
| Fix a community collector or report missing records | Send the issue or PR to the publisher’s repository, linked in the collector details. Hub generates its copy from a release. |
| Improve an official collector, guide or test | [Fork the Hub](https://github.com/2049lab/personos-hub/fork) and [open a PR](https://github.com/2049lab/personos-hub/compare) against `main`. An issue is optional. |
| Offer a new collector for official maintenance | Open a Hub PR and propose how you and the PersonOS team would share maintenance. |
| Suggest a source or report a Hub issue | [Request a collector](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) or [report a problem](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml). Include a fictional example. |
| Change permissions, record IDs, the runtime or the host | Start a [design discussion](https://github.com/2049lab/personos-hub/issues/new?template=design.yml) covering inputs, outputs and migration. A draft PR is optional. |
| Customize a collector for myself or my team | [Add a record policy](docs/customize.md), [build a ZIP or publish an independent Hub](docs/develop.md). No public review is needed. |
| Report unexpected access or exposure | Use the [private reporting instructions](SECURITY.md). |

## Publish from your own repository

You control your releases. One repository can host several collectors. Each needs its own ID and `connectors/<id>/PERSONOS.json` to authorize distribution. Include a setup guide, MIT license and test results. Hub prepares a [listing](docs/format.md#community-listings) and a copy of that version for review.

Send fixes upstream. After the publisher releases a new stable version, Hub prepares an update for review. Only the publisher and authorized collaborators can publish under that identity. See [publisher transfers](docs/review.md#transfer-or-retire-a-community-package) to change ownership.

## Your first change

For a documentation change, run `python3.11 -IB scripts/check_docs.py` and open a PR. If you edited a connection preview (`disclosure.json`), regenerate the index with `python3.11 -IB scripts/catalog.py --write` first.

For an official collector, use Python 3.11+, Node.js 22+ and Git 2.30+ on macOS or Linux. The Git Activity tests use `/usr/bin/git`. This example changes the Logseq worker in a fork. Add the upstream remote once.

```sh
git remote add upstream https://github.com/2049lab/personos-hub.git
git fetch upstream main
git switch --no-track -c fix/logseq-replay upstream/main
python3.11 -IB tests/test_worker_contract.py --only logseq
```

### Add a collector

Look for an [existing package](connectors/) or [open proposal](https://github.com/2049lab/personos-hub/issues) first. Extend the existing collector when the account and records are the same. Start a new collector with one record type you can test from input to saved result.

| Path in your fork | What to contribute |
| --- | --- |
| `connectors/<id>/connector.json` | [Manifest](docs/format.md), stable ID, version, trigger, sources, minimum permissions and any runtime files. |
| `connectors/<id>/collect.py` | For a scheduled Python worker, read the granted input and emit [six-field records](connectors/task-feed/README.md). See [Logseq](connectors/logseq/) for a directory and [Notes](connectors/apple-notes/) for a Mac app. |
| `connectors/<id>/disclosure.json` | Describe what the worker reads and saves in the [connection preview](docs/format.md#connection-preview). Use `reads`, `saves` and a fictional `example` with only the saved fields. |
| `connectors/<id>/README.md` | Describe connection, prerequisites, saved fields, schedule, window, pagination, edits, disconnect and any provider fees. For an unofficial interface, explain how to reproduce a read and detect a session change. |
| `tests/cases_<group>.py` | Add one entry to `cases()` for every scheduled worker. See [one local reader](tests/cases_logseq.py) and [a group](tests/cases_media.py). Put edge cases in `tests/test_<group>.py`. |
| [Public catalog](scripts/catalog.py) | Include a proposed official ID in `OFFICIAL_COLLECTORS` for review. When retiring a collector, move its ID to `OFFICIAL_UNLISTED` and keep its source and fixtures. Community releases follow the [listing process](docs/publishing.md). |
| [English](README.md) and [Chinese](README.zh-CN.md) homepages | Link the guide in both. Include the account table only when there are official `network` packages, with one directory link per package. Put manual exports under file imports. Update [legacy coverage](docs/coverage.zh-CN.md) only when a legacy entry changes. |

If you used the [standalone tutorial](docs/develop.md), copy the worker, declared modules, preview and guide into your fork. Reuse the [shared publisher](shared/snapshots/publish.py) where possible. Generate the index in your fork. Leave out the tutorial index, personal records, credentials and ZIPs.

### Verify and submit

Bump the version of each installable package whose behavior changes, including packages affected by a shared helper. Declare new files with a placeholder digest of 64 zeros. The update command recalculates hashes for declared files and rebuilds the catalog. For catalog text alone, use `scripts/catalog.py --write`.

```sh
python3.11 -IB scripts/connector.py update .
python3.11 -IB scripts/submit.py verify --base "$(git rev-parse upstream/main)"
python3.11 -IB tests/test_worker_contract.py --only logseq
mkdir -p .build/preview
python3.11 -IB scripts/connector.py pack . logseq --output .build/preview
python3.11 -IB scripts/checks.py
git status --short
```

Replace `logseq` with your collector ID. Like [PR checks](.github/workflows/checks.yml), `verify` reviews the catalog against the target commit. It fetches upstream sources only for changed community listings. For an exact rerun use the base SHA from the failing job. The [single-package test](docs/develop.md#try-the-public-package-test) builds and exercises the ZIP using synthetic inputs.

Try the ZIP in a disposable library when you have a compatible Mac. Report any device checks you skipped. Check that `origin` points to your fork. Stage the implementation, helpers, guide, tests and regenerated index as applicable.

```sh
git add -- connectors/logseq tests/cases_logseq.py index.json
git diff --cached --check
git diff --cached
git commit -m "fix(logseq): keep record IDs stable across retries"
git push -u origin HEAD
```

Open a PR against `2049lab/personos-hub:main`. Use the [template](.github/pull_request_template.md) to show how to reproduce your results. Drafts are welcome.

## Reviewing collector quality

- Show a fictional record from a concrete use case and explain what someone can recall or find from it. A page visit, a visible meeting or an owned file does not establish reading, attendance or authorship.
- Test the first read, an edit or new event, unchanged replay, denied access, revocation and account switching where applicable. Check that empty fields, placeholders and polling times never appear as new activity.
- Separate offline tests from live device or account checks. Share only fictional records and redacted counts.
- Distinguish connected accounts, local data, automatically mirrored files and manual exports. List packages that require repeated exports under file imports. Document coverage, known gaps and the test method.

## What happens next

Maintainers review scope, code, tests and compatibility in the PR. After merge, users can refresh the market and choose whether to install and authorize a compatible package. Host changes and the offline catalog ship when [PersonOS updates its Hub revision](https://github.com/2049lab/PersonOS/blob/main/docs/connector-protocol.md).

See [review, maintenance and retirement](docs/review.md) for the full process. Contributions use the repository's [MIT license](LICENSE). Submit work you can share under that license and preserve [third-party notices](docs/credits.md). Git history and the merged PR credit authors and reviewers.
