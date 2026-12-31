[Contribute](../CONTRIBUTING.md) · [Protocol](format.md) · [Private reports](../SECURITY.md)

<a name="中文速览"></a>

# Reviewing a collector

Anyone can reproduce a change. Publishers choose fixes and releases. Hub maintainers decide which versions enter the default catalog. Keep evidence in the relevant issue or PR.

| Change | Where to review |
| --- | --- |
| Official collector, test or guide | Review the Hub PR. Match checks to the change. A spelling fix needs no account test. |
| New collector for official maintenance | Confirm the author requested shared maintenance and PersonOS accepts responsibility. Otherwise recommend [independent publishing](publishing.md). |
| Community collector | Check the [registration and pinned mirror](format.md#community-listings). Send code changes to the publisher. |
| New permission, broader access, identity migration, runtime or host integration | Agree on the [design and migration](https://github.com/2049lab/personos-hub/issues/new?template=design.yml) first. Link the host change and ask a host maintainer to verify compatibility before listing. |
| Personal filter, experiment or team integration | Use a [record policy](customize.md), local ZIP or [independent Hub](develop.md#share). Public submission is optional. |
| Exposed records, credentials or unexpected access | Follow the [private reporting process](../SECURITY.md). |

## Review a community release

1. Confirm the publisher controls the GitHub repository. Check the exact commit, upstream Hub directory and `connectors/<id>/PERSONOS.json` authorization. A recommendation alone gives no publishing rights.
2. Verify the MIT license and attribution. Compare the mirror with the pinned source, including worker bytes, connection form, preview, setup guide and test evidence. Resolve discrepancies upstream and regenerate the mirror.
3. Check the ID against active and retired entries. Several collectors may cover one service. Each independently maintained fork needs its own ID, attribution and a link to the original.
4. Compare updates with the last reviewed release. Check dependencies, account scope, permissions, destinations and record identity. Every [automatically prepared patch](publishing.md#review-a-release) still needs review.

## Decide what belongs in the catalog

Trace one fictional event through the code and compare it with the connection preview. Can a user tell whose record it is, when it happened, what starts capture and which fields reach PersonOS?

- For official account connections, test the browser authorization with the actual requested scopes. A read-only collector must work without write permissions, a separately configured CLI or manually copied keys. If the provider requires broader access, keep the package out of the default market. Preserve the existing worker and fixtures for compatibility.
- For Mac app connections, check that users can select items by name after granting system access. Keep IDs internal. Verify that an empty selection collects nothing and that the reader stays within scope. For Mail and Contacts, check that optional fields stay out of the default records and that changing permissions limits subsequent reads.
- Scheduled and triggered collectors must save useful records without a chat prompt. Classify manual exports as file imports and label the time window of a bounded snapshot. Keep login demos, sample responses and proposed integrations in issues until capture works.
- Prefer extending an existing package for the same account and record family. Give distinct integrations their own stable IDs. Check authorship, dependencies and [license notices](credits.md).
- Before running code, inspect declared files, shared modules, installer inputs, network destinations, credential handling, subprocesses and logs. Compare the granted scope with actual reads and saved fields. Verify how users stop capture. Use fictional inputs in a disposable library.
- For new integrations, ask a contributor or reviewer with access to verify capture through the packaged worker or host. Record the environment and counts. Exclude personal records. Keep unverified integrations in draft or in an independent Hub.

## Reproduce the change

1. Open **Collector changes** in the PR workflow summary. The [comparison](../scripts/review_changes.py) checks current manifests against the base commit. Review each permission change, deletion and shared helper. Inspect the worker for newly accessed data and changes in field meaning.
2. Check the [version rules](format.md#compatibility-and-versioning), generated index, guide and offline suite. Record live account or device checks separately.
3. For a scheduled snapshot, run `python3.11 -IB tests/test_worker_contract.py --only logseq` with the relevant ID. The [runner](../tests/test_worker_contract.py) builds the ZIP, stages the declared files and checks one useful record, identical replay and a denied or missing input. Live runs may succeed with no new items.
4. Test edits, simultaneous events, interrupted pages and account changes as appropriate. Incremental sync should advance only after accepted writes. Verify revocation stops reads and a failed pass publishes no partial batch. Use the [host checks](#where-to-test) for profiles, bridges and native sources.
5. Include steps to reproduce any requested changes. Ask for a fresh review if the scope changes. Merge once the relevant checks and review are complete. Automated checks cannot approve or merge a PR.

## Release and maintenance

After a merge to `main`, compatible clients see the catalog on refresh. Users install and grant access separately. The bundled catalog and native changes ship when [PersonOS updates its Hub revision](https://github.com/2049lab/PersonOS/blob/main/docs/connector-protocol.md). Check the release checksum and test the changed ZIP on a compatible host.

- **Official packages** — Contributors can continue work in the Hub after the original contributor leaves. Preserve attribution, link prior work and include a regression case for each fix.
- **Community packages** — Send issues and fixes upstream. Merged patches earn credit. Release rights require an explicit grant from the publisher.

### Transfer or retire a community package

Review transfers whenever the publisher, repository or upstream directory changes. Changing collaborators under the same publishing identity needs no transfer. Verify the destination, release rights, new commit and higher version.

Record both parties’ approval in a Hub issue. This example uses issue 42 and a Hub at the new repository root. Run it from a clean Hub checkout with the approved values.

```sh
python3.11 -IB scripts/submit.py prepare reading-log --repository https://github.com/new-owner/reading --directory "" --transfer 42
```

Compare the previous and proposed listings in `transfers/<id>/<revision>.json` and read the linked approval. Users must uninstall the old package, install the reviewed version and grant access again.

If the publisher is unreachable, pause updates or delist the package. If a service closes or collection repeatedly fails, document affected versions, evidence and alternatives. Prefer a tested repair. Ship a higher version even for a revert.

For an approved removal, run `python3.11 -IB scripts/submit.py retire reading-log` with the affected ID. Preserve the last approved registration in `retired/<id>.json` and reserve the ID permanently. Independent forks need a new ID.

Review the index, fixtures, homepages and host dependencies together in the removal PR. Include migration instructions and link a replacement if available. Delisting leaves installed copies and offline catalogs intact. For urgent incidents, coordinate a host fix and explain how to disconnect.

## Where to test

| Component | Check |
| --- | --- |
| Catalog, browser core, agent clients, WeFlow, cloud icons | `python3.11 -IB scripts/checks.py` from this checkout |
| Local agent reader | `python3.11 connectors/agent-sessions/build.py` on macOS with Git, Xcode and Go 1.27.3+ |
| Browser integration | [Build the extension](../connectors/browser/README.md#build-from-source) and test the [temporary Chrome profile and native bridge](../connectors/browser/tests/browser.mjs) |
| Mail and Contacts | Run the reader and permission tests in the [Mac host](https://github.com/2049lab/PersonOS/tree/main/Tests). Hub checks only the native manifests and collection previews. |
| Swift imports and local sync | `bash Tests/run.sh --imports` and `bash Tests/run.sh` from the PersonOS checkout |
| Cloud and Sayver | `bash Tests/run.sh --cloud` from PersonOS. The host stages Node adapters with locked dependencies and a mock endpoint. |
| Agent approval | `bash Tests/run.sh --access` and `bash Tests/run.sh --trust` from PersonOS |
| Mac app activity | [Offline counter checks](../connectors/app-activity/README.md#test-the-counter) on macOS 26 with Xcode |
| HealthKit | Generate the iPhone project from PersonOS and build for the simulator. Test permission, interruption and resume on a test device. |

The [Git Activity](../connectors/git-activity/README.md) contract runs Git against disposable local repositories. It checks author selection, replay and loss of one repository in a multi-repository grant.

Offline catalog checks need no account. Verifying a new or updated community listing also reads its public GitHub source. Go and host builds may download dependencies. Swift adapters may rely on host types and Python workers on the archive API. Keep account secrets, user approvals and durable storage in PersonOS.

## Test a distribution

Use a new output directory. Each archive contains one manifest and its declared files.

```sh
python3.11 -IB scripts/bundle.py --output .build/packages
cd .build/packages && shasum -a 256 -c SHA256SUMS
```

On pushes to `main`, the Checks workflow keeps the ZIPs and checksums for 30 days. CI packaging never runs an installation script.
