[PersonOS Hub](../README.md) · [中文指南](#中文指南) · [Publication form](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml) · [Release proposals](https://github.com/2049lab/personos-hub/actions/workflows/submissions.yml)

# Publish a community collector

Your GitHub repository is the place to develop, review fixes and publish releases. A Hub maintainer reviews specific versions for distribution in the default market. Users can install your ZIP or add [an independent source](develop.md) at any time. Contribute to an official package through [a Hub PR](../CONTRIBUTING.md).

## Author checklist

1. Start with the [independent Hub tutorial](develop.md). Choose an unused stable ID. One repository can hold several packages. A subdirectory can contain a complete Hub.
2. Put a setup guide in the Hub root `README.md`. Describe what the user selects, how records change, the capture schedule, how to stop, and which fields are saved. Keep the three [connection preview](format.md#connection-preview) fields in sync. Include the Hub's [MIT terms](../LICENSE) in `LICENSE` with your own copyright and preserve upstream notices. Use LF text. Keep copyright and license notices in distributed code as well, since standalone ZIPs include only the manifest and declared files.
3. To authorize distribution of **one package**, rename its generated `PERSONOS.example.json` to `PERSONOS.json` beside `connector.json`. For an existing project, add the following file using your own ID. Each submission requires permission from the upstream repository.
4. Run the [package tests](#evidence), commit the changes and publish a stable GitHub release. Keep the numeric package version in `connector.json` independent of repository tags.
5. In PersonOS on Mac, choose the market menu → **发布我的采集器…**, or [open the form](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml). Enter the canonical public repository URL, ID, tag and optional directory containing `connectors/`. Use `latest` for the latest stable GitHub release or supply a full lowercase commit. Add your results, keep the `[Publish]` title prefix and submit on GitHub. Never attach personal exports, credentials or private source addresses.

```json
{
  "id": "garden-log",
  "market": "2049lab/personos-hub",
  "license": "MIT"
}
```

The upstream reader verifies the public repository owner and checks that the commit is reachable from the default branch or matches a stable release among the latest five releases. A submission links to a pinned snapshot, including the guide, permission file and license. The generated mirror moves helpers under the package's directory without changing their bytes. Its [listing](format.md#community-listings) identifies the publisher, exact revision and resulting manifest.

## Evidence

Use synthetic inputs for automated tests. Include a short report of first capture, unchanged replay, denied access and any relevant interrupted-page or account-switch test. For live trials, provide only the version, environment and redacted counts.

- The [selected-file starter](develop.md) provides `connectors/<id>/example.json` for the ZIP runner. Supply a plain data filename, an input string and a short marker expected in the title or text. This file is limited to 64 KiB. Run `python3.11 -IB scripts/connector.py test ../my-hub garden-log --trust-worker` from a trusted Hub checkout after reviewing the worker.
- Network, directory and CLI workers need a reviewed synthetic case in the market's [test suite](../tests/test_worker_contract.py). Share fictional responses so the maintainer can add it with your PR. Automation never copies test programs from upstream.
- Declarative profiles use the host's file parser. Include a sample accepted by that parser and demonstrate the import in a disposable library. New native bridges go through a [design proposal](https://github.com/2049lab/personos-hub/issues/new?template=design.yml).

## Review a release

Opening, reopening or editing a publication issue triggers the [read-only workflow](../.github/workflows/submissions.yml). A daily scan and manual runs check the latest stable releases of listed packages. Each proposed change is a standalone Git patch available for 14 days in the workflow artifacts. Preparations read package files as data. No issue can merge code or install a package. A failed preparation can be retried by editing the issue after fixing the upstream release.

Use a clean checkout on a new branch. Inspect a proposal with `git apply --stat <id>.patch` and read the diff before applying it with `git apply --index <id>.patch`. Alternatively, reproduce the proposal locally. Run these commands at the Hub root with Python 3.11+. Replace the sample values.

```sh
git fetch origin main
git switch --no-track -c review/garden-log origin/main
python3.11 -IB scripts/submit.py prepare garden-log --repository https://github.com/owner/my-hub --ref v1.0.0
git add -- connectors/garden-log listings/garden-log.json index.json README.md README.zh-CN.md
git diff --cached --check
git diff --cached
python3.11 -IB scripts/submit.py verify --base "$(git rev-parse origin/main)"
```

Review the worker before running it, including file access, subprocesses, hosts and account isolation. In a disposable environment run the [package and host checks](review.md#reproduce-the-change). Include the original issue, test results and any additional fixtures in a PR. CI reconstructs changed mirrors from the pinned commit. Maintainers decide which reviewed versions to merge. A public listing doesn't grant access to user records.

| Task | Command from a clean Hub checkout |
| --- | --- |
| New proposal without modifying files | Add `--patch /tmp/garden-log.patch` to `prepare`. Use a new filename. |
| Update one listing | `python3.11 -IB scripts/submit.py prepare garden-log` |
| Scan stable releases | `python3.11 -IB scripts/submit.py updates --output .build/proposals` |
| Transfer after confirming both parties in Hub issue 42 | `python3.11 -IB scripts/submit.py prepare garden-log --repository https://github.com/new-owner/my-hub --directory "" --transfer 42` |
| Withdraw and reserve the ID | `python3.11 -IB scripts/submit.py retire garden-log` |

A transfer requires a higher version, a new commit and a record under `transfers/`. Verify both parties' consent in the linked Hub issue before merging. The client requires an explicit uninstall, install and new authorization when publishers change. A withdrawn ID remains reserved under `retired/`. Removal from the catalog leaves installed copies under the user's control. Publish a fork under a new ID with its original attribution.

## 中文指南

**作者维护和发版，Hub 审核收录，用户决定安装与授权。** 其他人改进社区插件，请向作者仓库提 PR。官方维护的采集器按[中文贡献指南](../CONTRIBUTING.zh-CN.md)提交。只在自己或团队内使用时，直接分享 ZIP 或自建市场即可。

1. 用[脚手架](develop.md#中文速览)新建独立仓库，或在已有仓库的子目录维护多个采集器。每个包有独立 ID、清单和连接预览。根目录提供 `README.md` 和带自己署名的 [MIT 许可证](../LICENSE)，代码保留许可声明。文件使用 LF 换行。
2. 准备公开分发时，在 `connectors/<id>/` 把 `PERSONOS.example.json` 改名为 `PERSONOS.json`。已有项目可照上方 JSON 填写自己的 ID。这个文件只授权该插件进入默认市场。
3. 用虚构数据验证首次采集、重放和拒绝读取。选定文件的采集器可带 `example.json`。账号、目录和 CLI 采集器请提供虚构响应，便于维护者补充受审测试。设备或账号实测只附环境和计数。
4. 在自己的 GitHub 仓库发布正式版。Mac 客户端打开市场名称菜单 → **发布我的采集器…**，也可[直接申请收录](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml)。填公开仓库、ID、版本和可选子目录。默认 `latest` 表示最新正式版，也可填标签或完整提交号。保留标题前缀，在 GitHub 补充实测结果后提交。
5. [收录工作流](https://github.com/2049lab/personos-hub/actions/workflows/submissions.yml)核对公开仓库、提交归属、授权和文件摘要，生成待审补丁。维护者复核并提 PR。审核通过后用户刷新默认市场即可看到。无需添加作者仓库。

后续升级请在作者仓库提高插件版本并发布新的 GitHub 正式版。每日检查会为可用更新准备独立补丁。维护者可以用[上面的命令](#review-a-release)手动指定版本、复核、移交或下架。发布主体变更要由双方确认，用户手动切换并重新授权。下架会保留原 ID，已有安装由用户决定是否移除。独立分叉使用新 ID 并保留署名。
