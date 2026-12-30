[Contribute](../CONTRIBUTING.md) · [中文贡献指南](../CONTRIBUTING.zh-CN.md) · [Protocol](format.md) · [Private reports](../SECURITY.md)

# Reviewing a collector

Anyone can reproduce a change or review its behavior. The publisher chooses which fixes to merge and when to release them. A Hub maintainer decides whether a specific version enters the default catalog. Keep evidence with the issue or PR where the decision was made.

| Change | Review path |
| --- | --- |
| Official collector, test or guide | Review the Hub PR directly. Scope checks to the change. A spelling fix needs no account test. |
| New collector offered for official maintenance | Confirm the contributor requested shared maintenance and PersonOS accepts responsibility. Otherwise direct the author to [independent publishing](publishing.md). |
| Community integration | Review the [registration and pinned mirror](format.md#community-listings). Send code changes to the upstream publisher. |
| New permission, expanded access, identity migration, new runtime or host integration | Agree on the [design and migration](https://github.com/2049lab/personos-hub/issues/new?template=design.yml) first. Link the host change and have a host maintainer verify compatibility before listing. |
| Personal filter, experiment or team integration | Use a [record policy](customize.md), local ZIP or [independent Hub](develop.md). A public submission is optional. |
| Exposure of records, credentials or unexpected access | Follow the [private reporting process](../SECURITY.md). |

## Review a community release

1. Confirm the publisher controls the GitHub repository. Check the exact commit, the upstream Hub directory and the matching `connectors/<id>/PERSONOS.json` authorization. Anyone may suggest a useful project. Recommending it confers no right to publish under its identity.
2. Verify attribution and the MIT license. Compare the generated mirror against the pinned source. Check worker bytes, connection form, preview and test evidence. Keep the author’s guide with the mirror. Resolve discrepancies upstream and regenerate the mirror.
3. Check the ID against active and retired entries. Several collectors may cover one service. Each independently maintained fork needs its own ID, attribution and link to the original.
4. For updates, compare the previous reviewed release with the candidate. Review new dependencies, account scope, permissions, destinations and record identity. A stable release can trigger preparation of an update patch. It still needs review before distribution.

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

For an **official package**, contributors can continue work in the Hub when the original contributor leaves. Preserve attribution, link previous work and add a regression case for a fix.

For a **community package**, send issues and code changes to the publisher. The publisher can authorize other maintainers. A merged patch gives its contributor credit. Only an explicit grant gives that contributor release rights.

### Transfer or retire a community package

A change of publisher, repository or upstream directory requires a transfer review. Record both parties' consent in a Hub issue and verify the destination, release rights, new commit and higher version. A team can change collaborators while retaining its publishing identity.

For example, to prepare a transfer of `reading-log` approved in issue 42 to a new repository with the Hub at its root, run the following in a clean Hub checkout. Replace the example values with the approved change.

```sh
python3.11 -IB scripts/submit.py prepare reading-log --repository https://github.com/new-owner/reading --directory "" --transfer 42
```

The tool records the previous and proposed listings and the issue URL in `transfers/<id>/<revision>.json`. Reviewers must read the issue to verify consent. Tell users to uninstall the old package, install the newly reviewed version and grant access again.

If the original publisher cannot be reached, pause updates or delist the package. For an approved removal, run `python3.11 -IB scripts/submit.py retire reading-log` with the affected ID. Preserve the last approved registration in `retired/<id>.json` and reserve the ID permanently. A new maintainer may start an independent fork under a new ID.

When an upstream service closes or a package consistently fails, document the affected versions, evidence and alternatives. Prefer a tested repair. If collection cannot be restored, review a removal PR that updates the index, fixtures, homepages and any host dependencies together. Leave migration instructions in the PR and link a replacement if available. Never reuse a retired ID for another service. Delisting cannot revoke an existing installation or replace an offline catalog. For an urgent incident, coordinate a host fix and tell affected users how to disconnect. Ship a corrected package at a higher version even when reverting code.

## 中文速览

官方采集器的改动直接向 Hub 提 PR。新包若要纳入官方维护，需要作者明确提出、PersonOS 同意承担维护责任。社区采集器由发布者决定合并与发版。其他人向发布者仓库提交修复，贡献署名和发布权限分别管理。

作者[申请收录](publishing.md#中文指南)后，Hub 维护者核对仓库归属、授权文件、MIT 许可、固定提交和镜像内容，复查采集结果、重放和授权范围。新权限、扩大授权、改变记录标识或宿主协议先讨论设计。自动检查和真实账号或设备验证分开记录，实测附环境和计数即可。后续稳定版的更新补丁也要审核。

合并后，兼容客户端刷新市场即可看到新版本。安装和授权由用户决定。更换发布者、仓库或上游子目录时，双方需在 Hub Issue 中确认，维护者核对新提交和更高版本，单独[审核移交](#transfer-or-retire-a-community-package)。用户先卸载原包，再安装并重新授权。原发布者失联时可以暂停更新或下架。下架后永久保留原 ID。独立分叉使用新 ID 并保留署名。下架时写清受影响版本和迁移办法，已安装的副本仍需用户自行停用。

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

The [Git Activity](../connectors/git-activity/README.md) contract uses real Git commands against disposable local repositories. It exercises author selection, replay and the loss of one repository in a multi-repository grant. Offline catalog checks need no account. Verifying a new or updated community listing also reads its public GitHub source. Go and host builds may download dependencies. Source packages share the host's existing interfaces. A Swift adapter can depend on host types and a Python worker can expect the archive API at runtime. Keep account secrets, user approvals and durable storage in PersonOS.

## Test a distribution

Run `python3.11 -IB scripts/bundle.py --output .build/packages` with a new output path. Each archive contains one manifest and its declared files. Verify the archive set with `cd .build/packages && shasum -a 256 -c SHA256SUMS`. On pushes to main, the Checks workflow stores the ZIP set and checksums for that revision for 30 days. CI packaging never executes an installation script.

## Design references

[Raycast](https://developers.raycast.com/basics/publish-an-extension) uses pull requests for extensions. [HACS](https://www.hacs.xyz/docs/publish/include/) separates inclusion in the default catalog from [custom repositories](https://www.hacs.xyz/docs/faq/custom_repositories/). [ClawHub](https://docs.openclaw.ai/clawhub/publishing) checks the published package. The [DSH community directory](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/blob/main/contributing.md) accepts an entry pointing at the publisher’s repository. PersonOS maintains official source code in the Hub and distributes reviewed mirrors of community releases.
