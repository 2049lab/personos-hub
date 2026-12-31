[PersonOS Hub](../README.md) · [Protocol v1](format.md) · [CLI](../scripts/connector.py) · [Publish](publishing.md)

<a name="中文速览"></a>

# Build and share a collector

Use Git and Python 3.11 or newer on macOS or Linux. For a supported connection, you can build an installable ZIP without an agent SDK or a client rebuild. New native events and live subscriptions need [host support](format.md#host-integrations).

<a name="创建第一个采集器"></a>

## First collector

Run the examples from a trusted Hub checkout. If you need one, clone it in a writable directory. Substitute your Python executable for `python3.11` if needed.

```sh
git clone https://github.com/2049lab/personos-hub.git
cd personos-hub
```

Choose an unused lowercase ID. The tools stay in `personos-hub`. The first command creates your project in a new sibling directory, `my-hub`, under an existing parent.

```sh
python3.11 -IB scripts/connector.py init ../my-hub garden-log
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py fixture ../my-hub/fixtures/garden-log/expected.posfeed
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

`fixture` validates the expected record. `pack` prints the path to `garden-log-0.1.0.zip`. These commands leave the worker unexecuted. The generated `../my-hub/README.md` gives the equivalent commands from inside your project.

### Optional execution test

Review `../my-hub/connectors/garden-log/collect.py` and `../my-hub/shared/publish.py` before testing or installing. The test runs the code with your **full user permissions**. It needs no Mac app or account.

```sh
python3.11 -IB scripts/connector.py test ../my-hub garden-log --trust-worker
```

Expect `PASS garden-log, 1 synthetic record, stable replay and no feed for missing input`. The runner copies verified modules and `fixtures/garden-log/input.json` into a temporary directory. Each run uses account `demo`, a fresh output directory and a 30-second timeout.

| Run | Expected result |
| --- | --- |
| First read | One visible file matching `fixtures/garden-log/expected.posfeed` with **Window garden** and **Plant basil.** |
| Same input | The same six fields and values, including the record ID |
| Temporary input removed | Exit status 1 and no `.posfeed` file |

Removing the copy simulates a lost input. Test actual permission changes on the target device separately. For directories, network services and repositories, use the [package tests](#try-the-public-package-test) with a matching case. File profiles use the [built-in parser](#use-a-built-in-parser).

<a name="本地试装与升级"></a>

### Install on Mac

In **Connectors → PersonOS Hub**, choose one installation source.

- **ZIP** — Drag `../my-hub/dist/garden-log-0.1.0.zip` into the market or choose **Local install** and open the path printed by `pack`.
- **Local market** — Open the market menu, choose **Manage markets** and select the local directory `my-hub`. Click **+** beside Garden Log.

Confirm installation, select `../my-hub/fixtures/garden-log/input.json` and allow collection. While PersonOS is running, Garden Log checks the selected JSON file every minute. Look for one record titled **Window garden**. Disconnect when finished. See [how to update the package](#change-the-behavior) before switching sources.

### Use a built-in parser

For a folder of calendar exports, choose extensions from one [supported format family](../scripts/catalog.py). The resulting ZIP contains only the manifest.

```sh
python3.11 -IB scripts/connector.py init ../my-calendar garden-calendar --extensions ics
python3.11 -IB scripts/connector.py pack ../my-calendar garden-calendar
```

Install Garden Calendar and select `../my-calendar/fixtures/garden-calendar/`, which contains `sample.ics`.

<a name="协议与示例"></a>

## Protocol and examples

| Task | Contract | Example |
| --- | --- | --- |
| Make a package installable | [Manifest](format.md#hub-catalog-v1) · [Runtimes](format.md#installable-packages) | [Logseq manifest](../connectors/logseq/connector.json) |
| Read local notes on a schedule | [Workers](format.md#scheduled-snapshot-workers) · [Triggers](format.md#what-starts-collection) | [Logseq worker](../connectors/logseq/collect.py) · [Offline tests](../tests/cases_logseq.py) |
| Read a selected folder | [Connection forms](format.md#connection-forms-in-mac-build-22) | [calibre](../connectors/calibre/) |
| Reuse a file parser | [File profiles](format.md#installable-packages) | [Calendar exports](../connectors/calendar-exports/connector.json) |
| Write records | [Six-field snapshots](../connectors/task-feed/README.md) | [Writer and validator](../shared/snapshots/publish.py) |
| Explain what gets saved | [Connection preview](format.md#connection-preview) | [Logseq preview](../connectors/logseq/disclosure.json) |
| Distribute updates | [Index](format.md#index) · [Versions](format.md#compatibility-and-versioning) | [Community publishing](publishing.md) |

## Describe the connection

`init` writes `connectors/<id>/disclosure.json` beside `connector.json`. Garden Log's [connection preview](format.md#connection-preview) describes one record from a selected file.

```json
{
  "reads": "One record from a selected JSON file up to 8 MiB",
  "saves": "Title, text, event time, source, account label and record ID",
  "example": "Window garden · Plant basil."
}
```

Use one line per value. Name the source and selection in `reads`, list the saved fields in `saves` and give a fictional result in `example`. For folders, list only accepted extensions. Keep setup instructions in the README. The Mac adds the schedule.

On Mac build 24 or later, [add the local market](#install-on-mac) and open the collector details. After edits, run [`update`](#change-the-behavior) and refresh the market. Previews travel in `index.json`. A standalone ZIP contains only the manifest and declared files. Independent v1 Hubs may omit previews. The public Hub requires one per collector.

## Customize an existing collector

Use a [record policy](customize.md) to filter records or rewrite titles and text while keeping the original authentication, pagination and retries. To change how the collector reads the source, edit your own copy. Send shared fixes to the publisher's repository or [open a Hub PR](../CONTRIBUTING.md) for an official package.

## Change the behavior

Edit `../my-hub/connectors/garden-log/collect.py`, its synthetic fixtures and the preview together. For this `python-worker-v1` example, the Mac sends one JSON object on stdin with `id`, an absolute `input` path, an opaque `account` label and a private `output` directory. Account workers receive fields specific to their [connection form](format.md#connection-forms-in-mac-build-22).

Read only the selected file. Write complete snapshots to visible, regular `.posfeed` files in `output`. Each record needs `source`, `account`, `id`, `title`, `text` and `timestamp`. Keep the first three stable across retries. Use whole seconds and a time zone, as in `2026-04-02T09:00:00Z`. Keep message contents, paths and credentials out of logs.

The Mac stages Python files in one directory. Give each a unique basename and keep `collect.py` as the entry point. Add each helper to `runtime.files` in `connector.json` with its repository-relative path and 64 zeros for the initial SHA-256.

For a manifest or code change, keep the ID and raise `version`, for example from `0.1.0` to `0.1.1`. Preview-only edits leave local ZIPs unchanged. Community listings require a higher version for every update.

```sh
python3.11 -IB scripts/connector.py update ../my-hub
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

`update` recalculates declared file hashes, validates previews without rewriting them and regenerates `index.json`. Review the paths and diff, then [test the worker](#optional-execution-test). Packing different bytes under the same ZIP filename fails.

Refresh the original market or manually select the new local ZIP. Confirm the update and reconnect. To switch sources for the same ID, uninstall the old package first. Previously saved records stay in PersonOS.

## Try the public package test

Use a disposable fork to practice the **official package** tests. Independent publishers can [submit directly](publishing.md).

Copy only `../my-hub/connectors/garden-log` into `connectors/garden-log`. In its manifest, change `shared/publish.py` to the Hub's existing `shared/snapshots/publish.py`. In this practice fork, add `"garden-log"` to `OFFICIAL_COLLECTORS` in [scripts/catalog.py](../scripts/catalog.py) so the public catalog check can verify the new ID. Add this synthetic case to `tests/cases_garden.py`.

```python
def cases():
    plant = b'{"id":"garden-1","title":"Window garden","text":"Plant basil.","timestamp":"2026-04-02T09:00:00Z"}'
    return {"garden-log": dict(job={}, file=("plant.json", plant), expected="Plant basil.")}
```

```sh
python3.11 -IB scripts/connector.py update .
python3.11 -IB tests/test_worker_contract.py --only garden-log
```

Expect one record, identical replay and no output on a denied read. Adapt the case to your source. For HTTP and CLI fixtures, see the [account examples](../tests/cases_google.py). For [Git Activity](format.md#selected-git-repositories), use `--only git-activity` to test the ZIP against temporary repositories. To propose official maintenance, include a working integration, guide, homepage links and [test evidence](../CONTRIBUTING.md#verify-and-submit).

<a name="发布与协作"></a>

## Share

- **One ZIP** — Test installation, replay and disconnection on a compatible Mac. Share the file printed by `pack` with its setup guide.
- **Your own Hub** — Publish the contents of `my-hub` at the root of your default branch. Include `index.json`, manifests, previews, declared files, synthetic fixtures, licensing and setup instructions. Choose the repository's visibility and exclude credentials and real exports. One repository can host several collectors.
- **Default market** — [Submit a community release](#prepare-a-community-release). You control releases and Hub maintainers review each version.

To add a Git market on Mac, open **Connectors → PersonOS Hub → Manage markets**, paste the repository's HTTPS URL (the `.git` suffix is optional) and choose **Add market**. Click **+** beside a collector and confirm installation.

### Prepare a community release

Local use and independent distribution need no registration. For the default market, follow the [author checklist](publishing.md#author-checklist) to add your guide, MIT license and per-package `PERSONOS.json`. Include the license notice in a declared worker module so ZIP users receive it. Replace the starter’s `example.json` input and expected text with fictional data for your implementation.

Publish a release in your repository and [submit the collector](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml). Hub tools generate the mirror and [registration](format.md#community-listings). Make later changes upstream.
