[PersonOS Hub](README.md) · [简体中文](CONTRIBUTING.zh-CN.md) · [Collector protocol](docs/format.md) · [Review guide](docs/review.md)

# Contribute to PersonOS Hub

**Keep your own repository and release schedule.** To reach users of the default market, [submit a collector](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml) for review. English and Chinese are welcome.

| I want to… | Start here |
| --- | --- |
| Publish my own collector | Follow the [publishing guide](docs/publishing.md). Hub reviews one version at a time. You keep control of the source and releases. |
| Fix a community collector or report missing records | Open the publisher's repository from the collector's details. Send the issue or PR there. The Hub copy is generated. |
| Improve an official collector, guide or test | [Fork the Hub](https://github.com/2049lab/personos-hub/fork) and [open a PR](https://github.com/2049lab/personos-hub/compare) against `main`. An issue is optional. |
| Offer a new collector for official maintenance | Open a Hub PR explicitly asking PersonOS to share maintenance. Describe what you will maintain and what the project would take on. |
| Suggest a source or report a Hub issue | [Request a collector](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) or [report a problem](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml). Include a fictional example. |
| Introduce a permission, expand an existing grant, change record identity or add host behavior | Start a [design discussion](https://github.com/2049lab/personos-hub/issues/new?template=design.yml) with the proposed input, output and migration. A draft PR can accompany it. |
| Filter my mail, experiment or share with a team | [Add a record policy](docs/customize.md), [build a ZIP or publish an independent Hub](docs/develop.md). These paths need no public review. |
| Report unexpected access or exposure | Use the [private reporting instructions](SECURITY.md). |

## Publish from your own repository

For example, Lin maintains a reading highlights collector in one subdirectory of a GitHub repository. Lin publishes a release with a guide, MIT license, tests, and permission to distribute that collector in `connectors/<id>/PERSONOS.json`. Once Lin applies, Hub tools generate a [registration](docs/format.md#community-listings) and prepare a mirror for review. Lin can release other collectors from the same repository.

Kai finds a duplicate record and submits a fix to Lin. Lin merges the change and publishes a new version. Hub checks for stable releases and prepares an update for review. Kai gets credit for the contribution. Lin and authorized collaborators retain publishing rights. See the [publishing guide](docs/publishing.md) for updates and the [transfer rules](docs/review.md#transfer-or-retire-a-community-package) for changes of publisher.

## Your first change

The steps below are for **official Hub contributions**. For a community package, use the publisher's contribution instructions.

Use Python 3.11+, Node.js 22+ and Git 2.30+ on macOS or Linux. The Git Activity tests use `/usr/bin/git`. In your fork, start from the current upstream branch. Add the remote once. Examples below use the existing V2EX worker.

```sh
git remote add upstream https://github.com/2049lab/personos-hub.git
git fetch upstream main
git switch --no-track -c fix/v2ex-replay upstream/main
python3.11 -IB tests/test_worker_contract.py --only v2ex
```

For a documentation fix, edit the guide and run `python3.11 -IB scripts/check_docs.py`. You can skip the worker steps. A change to `disclosure.json` also needs a regenerated index.

### Add a collector

Look for an [existing package](connectors/) or [open proposal](https://github.com/2049lab/personos-hub/issues) first. Extend the existing collector when the account and records are the same. A new package should capture one useful personal record end to end.

| Path in your fork | What to contribute |
| --- | --- |
| `connectors/<id>/connector.json` | [Manifest](docs/format.md), stable ID, version, trigger, sources, smallest usable permissions and any runtime files. |
| `connectors/<id>/collect.py` | For a scheduled Python worker, read the granted input and emit [six-field records](connectors/task-feed/README.md). Compare [V2EX](connectors/v2ex/) for an account, [KOReader](connectors/koreader/) for a directory, [Gmail](connectors/gmail/) for a host-supported checkpoint. |
| `connectors/<id>/disclosure.json` | Write [the three preview fields](docs/format.md#connection-preview) in plain language for the Mac UI. Give a fictional example with only the fields the worker saves. |
| `connectors/<id>/README.md` | Describe connection, prerequisites, saved fields, schedule, window, pagination, edits, disconnect and any provider fees. For an unofficial interface, explain how to reproduce a read and detect a session change. |
| `tests/cases_<group>.py` | Add one entry to `cases()` for every scheduled worker. See [a single service](tests/cases_v2ex.py) and [a group](tests/cases_media.py). Put edge cases in `tests/test_<group>.py`. |
| [English](README.md) and [Chinese](README.zh-CN.md) homepages | Link the guide in both. For `network` packages add the directory link exactly once in each account table. Put manual exports under file imports. Update [legacy coverage](docs/coverage.zh-CN.md) only when a legacy entry changes. |

For a separate playground, follow the [standalone tutorial](docs/develop.md). When moving a worker into this fork, bring its declared modules, preview and guide. Reuse [the shared publisher](shared/snapshots/publish.py) where possible. Generate the public index from this fork. Keep the playground's index, credentials, fixtures with personal data and ZIPs out of the PR.

### Verify and submit

Increase the package version before changing installable behavior. Review every affected package if a helper is shared. The update command recomputes the hashes of **declared** files and the catalog. For a new file, declare its path with 64 zeros first. Use `scripts/catalog.py --write` when only catalog text changed.

```sh
python3.11 -IB scripts/connector.py update .
python3.11 -IB scripts/review_changes.py --base "$(git rev-parse upstream/main)"
python3.11 -IB tests/test_worker_contract.py --only v2ex
mkdir -p .build/preview
python3.11 -IB scripts/connector.py pack . v2ex --output .build/preview
python3.11 -IB scripts/checks.py
git status --short
```

Replace `v2ex` with your ID. Test the ZIP in a disposable library. Include the regenerated `index.json`, implementation, declared helpers, guide and tests in your commit. Push your branch to your fork and open a PR against `2049lab/personos-hub:main`. The [template](.github/pull_request_template.md) asks for one example and evidence. Use a draft for work in progress.

A reviewer should be able to reproduce the result from the ZIP. Include first capture, unchanged replay, an edit or new event, denied access and account isolation where relevant. Separate fixture results from tests with a device or live account. Share only synthetic records and redacted counts.

[Try a new collector in a disposable fork](docs/develop.md#try-the-public-package-test). For a V2EX fix, stage the changed paths and adjust the example for your tests and documentation. Check that `origin` is your fork.

```sh
git add -- connectors/v2ex tests/cases_v2ex.py index.json
git diff --cached --check
git diff --cached
git commit -m "fix(v2ex): keep record IDs stable across retries"
git push -u origin HEAD
```

## Reviewing collector quality

- Show a fictional record from a concrete use case and explain what someone can recall or find from it. A page visit, a visible meeting or an owned file does not establish reading, attendance or authorship.
- Test the first read, changed input, replay and revocation. Check actual fields. Empty content, placeholder bodies and polling timestamps must not appear as new activity.
- Distinguish connected accounts, local data, automatically mirrored files and manual exports. List packages that require repeated exports under file imports. Document coverage, known gaps and the test method.

## What happens next

Maintainers check scope, implementation, verification and compatibility. Respond in the same PR so the updated checks and review stay together. A compatible package becomes discoverable on market refresh after merge. Users choose when to install and authorize it. Host changes and the offline catalog ship with a reviewed [PersonOS pin](https://github.com/2049lab/PersonOS/blob/feat/personos-hub/docs/connector-protocol.md).

See [review, maintenance and retirement](docs/review.md) for the full process. Contributions use the repository's [MIT license](LICENSE). Submit work you can share under that license and preserve [third-party notices](docs/credits.md). Git history and the merged PR credit authors and reviewers.
