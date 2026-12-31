[PersonOS Hub](../README.md) · [Publication form](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml) · [Release proposals](https://github.com/2049lab/personos-hub/actions/workflows/submissions.yml)

<a name="中文指南"></a>

# Publish a community collector

You review fixes and publish releases in your GitHub repository. Hub maintainers review each version for the default market. For personal or team use, you can [share a ZIP or run your own Hub](develop.md#share) directly. Send changes to official packages through [a Hub PR](../CONTRIBUTING.md).

One repository can contain multiple collectors in separate `connectors/<id>/` directories. Each has its own version, distribution permission and review. To keep development private, submit only the files intended for public distribution from a public release repository. Never put private credentials or private links in a listing.

A bundled integration such as [WeFlow](../connectors/weflow/README.md) uses host-specific code. Its public source is reviewed here and its personal contributor is credited in the bundled catalog. It cannot be installed from a private repository through the public listing workflow.

## Author checklist

1. [Create a Hub](develop.md#first-collector) at the repository root or in a subdirectory. Each collector needs an unused, stable ID, a manifest and a [connection preview](format.md#connection-preview).
2. Write a `README.md` at the Hub root. Explain what users select, when collection runs, which fields it saves, how updates affect records and how to stop. Keep the three preview fields current.
3. Add a `LICENSE` with the [Hub's MIT terms](../LICENSE) and your copyright. Preserve upstream notices. Include license notices in the distributed code, since ZIPs contain only the manifest and declared files. Use LF line endings.
4. To authorize the Hub to distribute **one collector**, rename `connectors/<id>/PERSONOS.example.json` to `PERSONOS.json`. For an existing package, create the file beside `connector.json` using your own ID.

```json
{
  "id": "garden-log",
  "market": "2049lab/personos-hub",
  "license": "MIT"
}
```

Run the [package tests](#evidence), commit your changes and publish a stable GitHub release. The numeric version in `connector.json` is independent of the repository tag.

### Submit the release

Open the form from the market menu on Mac or [on GitHub](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml). Keep the `[Publish]` title prefix.

| Field | What to enter |
| --- | --- |
| Repository | Canonical public URL, such as `https://github.com/owner/my-hub` |
| Collector ID | The ID in `connector.json`, such as `garden-log` |
| Release | `latest` for the latest stable release, a tag or a full 40-character lowercase commit SHA |
| Directory | Path containing `connectors/`, such as `tools/reading`. Leave blank for the repository root. |
| Verification | [Test results](#evidence). Exclude personal exports, credentials and private source addresses. |

Choose a commit reachable from the default branch or a stable release among the five most recent releases. The workflow checks ownership, permission and file hashes, then prepares a [listing](format.md#community-listings) with the publisher, revision and manifest digest. The mirror includes the pinned guide, permission file and license. It moves helpers into the package directory without changing their bytes.

After a maintainer merges the PR, users can refresh the default market, install the collector and grant access without adding your repository. For updates, raise the package version and publish a new stable release upstream.

## Evidence

Use fictional data. Show the first capture, an unchanged replay and a denied read. Test interrupted pages and account switches where relevant. For live trials, report only the version, environment and redacted counts.

- **Selected file** — The [starter](develop.md#first-collector) includes an optional `connectors/<id>/example.json` for the ZIP runner. Provide a plain data filename, an input string and a short marker expected in the title or text. Keep the file within 64 KiB. After reviewing the worker, run the [three local checks](develop.md#optional-execution-test) and include the PASS line. Report device permission tests separately.
- **Network, directory or CLI** — Share synthetic responses so a maintainer can add a reviewed case to the [Hub test suite](../tests/test_worker_contract.py) with the PR. Automation never copies upstream test programs.
- **File profile** — Include a sample the host parser accepts and demonstrate the import in a disposable library. For a new native bridge, start with a [design proposal](https://github.com/2049lab/personos-hub/issues/new?template=design.yml).

## Review a release

The [read-only workflow](../.github/workflows/submissions.yml) runs when someone opens, reopens or edits a publication issue. Daily and manual runs check for stable updates. Each proposal stays available as a Git patch for 14 days. The workflow never runs, installs or merges packages. If preparation fails, fix the upstream release and edit the issue to retry.

Start in a clean Hub checkout with Python 3.11 or newer. Replace the sample values with the release under review.

```sh
git fetch origin main
git switch --no-track -c review/garden-log origin/main
```

Inspect the workflow artifact with `git apply --stat garden-log.patch` and read the diff before running `git apply --index garden-log.patch`. To reproduce the proposal locally instead, run these commands.

```sh
python3.11 -IB scripts/submit.py prepare garden-log --repository https://github.com/owner/my-hub --ref v1.0.0
git add -- connectors/garden-log listings/garden-log.json index.json README.md README.zh-CN.md
```

For either path, review the staged changes and verify the mirror against the pinned commit.

```sh
git diff --cached --check
git diff --cached
python3.11 -IB scripts/submit.py verify --base "$(git rev-parse origin/main)"
```

Inspect file access, subprocesses, network hosts and account isolation before running the [package and host checks](review.md#reproduce-the-change) in a disposable environment. Link the issue and include results and fixtures in the PR. CI rebuilds changed mirrors from the pinned commit.

| Task | Command from a clean Hub checkout |
| --- | --- |
| Save a proposal without changing the checkout | Add `--patch /tmp/garden-log.patch` to `prepare`. Use a new filename. |
| Update one listing | `python3.11 -IB scripts/submit.py prepare garden-log` |
| Scan stable releases | `python3.11 -IB scripts/submit.py updates --output .build/proposals` |

See [transfer and retirement commands](review.md#transfer-or-retire-a-community-package) to change publishers, move a package or withdraw it.
