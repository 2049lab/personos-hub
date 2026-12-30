[Contribute](../CONTRIBUTING.md) · [中文贡献指南](../CONTRIBUTING.zh-CN.md) · [Protocol](format.md) · [Private reports](../SECURITY.md)

# Reviewing a collector

Anyone can submit a PR, reproduce a change or review its behavior. A Hub maintainer decides whether to merge it into the default catalog. Keep discussion and test results on the PR so another contributor can pick up an unfinished change.

| Change | Review path |
| --- | --- |
| A fix, test, guide, or collector using an existing contract | Review the PR directly. Scope checks to the change. A spelling fix needs no account test. |
| New permission, expanded access, identity migration, new runtime or host integration | Agree on the [design and migration](https://github.com/2049lab/personos-hub/issues/new?template=design.yml) first. Link the host change and have a host maintainer verify compatibility before listing. |
| Personal filter, experiment or team integration | Use a [record policy](customize.md), local ZIP or [independent Hub](develop.md). A public submission is optional. |
| Exposure of records, credentials or unexpected access | Follow the [private reporting process](../SECURITY.md). |

## Decide what belongs in the catalog

Start with one fictional event. Can a user tell whose record this is, when it happened, what starts capture and which fields reach PersonOS? Verify the answer against the implementation and the connection preview.

- A scheduled or triggered collector must save useful records without a chat prompt. Manual exports belong under file imports. Label a bounded snapshot with its window. A login, sample response or future integration belongs in an issue until there is a working path.
- Prefer extending an existing package for the same account and record family. Give a distinct integration its own stable ID. Check authorship, upstream dependencies and [license notices](credits.md).
- Read the implementation before running it locally. Inspect declared files, shared modules, installer inputs, network destinations, credential handling, subprocesses and logs. Compare granted scope with actual reads and saved fields. Check how a user stops capture. Use a disposable library with fictional inputs.
- For a new integration, look for evidence of a successful capture from the source through the packaged worker or host. A contributor or reviewer with access can reproduce it. Record the environment and counts, never personal records. Keep an unverified integration in draft or an independent Hub if the core behavior is still in doubt.

## Reproduce the change

1. Inspect **Collector changes** in the PR workflow summary. The [comparison](../scripts/review_changes.py) uses the base commit and the current manifests. Review every permission change, deletion and shared helper. It cannot infer new reads hidden inside a worker or the meaning of a field.
2. Check the [version rules](format.md#compatibility-and-versioning), generated index, guide and offline suite. A green check covers the tested inputs. Record live account or device checks separately.
3. For a scheduled snapshot, run `python3.11 -IB tests/test_worker_contract.py --only v2ex` with the package ID substituted. The [runner](../tests/test_worker_contract.py) builds the ZIP, stages its declared files, tests a useful record and identical replay, and checks a denied or missing input. A real run can succeed with no new items.
4. Exercise relevant edge cases. Check edits, two events with the same timestamp, interrupted pages and account changes. For incremental sync, advance progress only after accepted writes. Confirm revocation stops reads and that a failed pass publishes no partial batch. Use the matching host checks for profiles, bridges and native sources.
5. Leave a reproducible reason if changes are needed. Merge after the relevant checks pass and review is complete. Ask for a fresh review if the scope changes. An automated check never approves or merges a PR.

## Release and maintenance

A merge to `main` publishes the catalog for compatible clients on refresh. Installation and granting access are separate user actions. The bundled catalog and native changes ship through a reviewed [PersonOS pin](https://github.com/2049lab/PersonOS/blob/feat/personos-hub/docs/connector-protocol.md). Check the release artifact against its checksum and verify the changed ZIP on a compatible host.

Anyone can maintain a collector, including after the original author leaves. Link the previous issue or PR, preserve attribution, and add a regression case for the failure. Keep unrelated changes separate.

When an upstream service closes or a package consistently fails, document the affected versions, evidence and alternatives. Prefer a tested repair. If collection cannot be restored, review a removal PR that updates the index, fixtures, homepages and any host dependencies together. Leave migration instructions in the PR and link a replacement if available. Never reuse a retired ID for another service. Delisting cannot revoke an existing installation or replace an offline catalog. For an urgent incident, coordinate a host fix and tell affected users how to disconnect. Ship a corrected package at a higher version even when reverting code.

## 中文速览

普通改动直接提 PR，任何人都能复测和参与评审。维护者核对采集结果、读取范围、升级影响和验证记录后合并。新权限、扩大授权、改变记录身份或宿主协议先讨论设计。自动检查会列出变更，真实账号或设备的验证结果单列，附环境和计数即可。

合并后，兼容客户端刷新市场即可看到新版本。安装和授权由用户决定。旧维护者离开后，其他人可以继续修复。持续失效的采集器先尝试修复，确认无法恢复再提下架 PR，写清受影响版本和迁移办法。下架不会停用用户已安装的副本。

## Where to test

| Surface | Check |
| --- | --- |
| Catalog, browser core, agent clients, WeFlow, cloud icons | `python3.11 -IB scripts/checks.py` from this checkout |
| Local agent reader | `python3.11 connectors/agent-sessions/build.py` on macOS with Git, Xcode and Go 1.27.3+ |
| Browser integration | [Temporary Chrome profile and native bridge](../connectors/browser/README.md#测试) |
| Swift imports and local sync | `bash Tests/run.sh --imports` and `bash Tests/run.sh` from the PersonOS checkout |
| Cloud and Sayver | `bash Tests/run.sh --cloud` from PersonOS. The host stages the Node adapters together with its locked dependencies and a mock endpoint |
| Agent approval | `bash Tests/run.sh --access` and `bash Tests/run.sh --trust` from PersonOS |
| Mac app activity | [Offline counter checks](../connectors/app-activity/README.md#test-the-counter) on macOS 26 with Xcode |
| HealthKit | Generate the iPhone project from PersonOS and build for the simulator. Exercise permission, interruption and resume on a test device |

The [Git Activity](../connectors/git-activity/README.md) contract uses real Git commands against disposable local repositories. It exercises author selection, replay and the loss of one repository in a multi-repository grant. The catalog checks do not contact upstream accounts. Go and host builds may download dependencies. Source packages share the host's existing interfaces. A Swift adapter can depend on host types and a Python worker can expect the archive API at runtime. Keep account secrets, user approvals and durable storage in PersonOS.

## Test a distribution

Run `python3.11 -IB scripts/bundle.py --output .build/packages` with a new output path. Each archive contains one manifest and its declared files. Verify the archive set with `cd .build/packages && shasum -a 256 -c SHA256SUMS`. On pushes to main, the Checks workflow stores the ZIP set and checksums for that revision for 30 days. CI packaging never executes an installation script.

## Design references

[Raycast](https://developers.raycast.com/basics/publish-an-extension) uses pull requests for extensions. [HACS](https://www.hacs.xyz/docs/publish/include/) separates inclusion in the default catalog from [custom repositories](https://www.hacs.xyz/docs/faq/custom_repositories/). [ClawHub](https://docs.openclaw.ai/clawhub/publishing) checks the published package. PersonOS uses a single public PR for source and catalog, plus independent distribution for local use.
