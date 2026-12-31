[PersonOS Hub](../README.md) · [Collector development](develop.md)

<a name="中文指南"></a>

# Customize a collector locally

A record policy runs on your Mac after the collector reads the source and before PersonOS imports each record. You can skip records or rewrite their titles and text. The original collector still reads the selected source. Browser sign-in is available only for eligible packages installed from the default market.

## Build a ZIP

Use Python 3.11 or newer. In the Hub checkout, save this function as `record_policy.py`. This example replaces the saved text of each Logseq page or journal with its title. The original notes remain unchanged.

```python
def transform(record):
    record["text"] = record["title"]
    return record
```

```sh
python3.11 -IB scripts/customize.py logseq --policy record_policy.py --output .build/packages
```

The [packager](../scripts/customize.py) checks the original manifest, file hashes and policy syntax without running either program. It keeps the connection modules and renames the original entry point to `base_collect.py`. Review both programs before installation. The [new entry point](../shared/policies/collect.py) runs them with your Mac user permissions.

In **Connectors → Local install**, open the ZIP at the printed path and choose your Logseq graph folder. The custom package replaces the original under the same ID. If you installed it from a different source, uninstall that copy first. Previously imported records stay in your library.

The default version is one patch above the source version. For later edits, set a higher `--version`. Use `--root` to build from another checkout.

```sh
python3.11 -IB scripts/customize.py logseq --root ../personos-hub --policy record_policy.py --version 0.3.0 --output .build/packages
```

## Keep journal entries only

To skip ordinary pages, replace the function in `record_policy.py` and rebuild the ZIP.

```python
def transform(record):
    if record["source"] == "logseq" and not record["title"].startswith("Journal · "):
        return None
    return record
```

## Record contract

- `transform(record)` receives a copy of one [six-field record](../connectors/task-feed/README.md). Return it unchanged, edit `title` and `text`, or return `None` to skip it. Preserve `source`, `account`, `id` and `timestamp`.
- Give the same result for the same input. Retries may repeat a record. If you skip an entire batch, sync still advances. An exception or invalid record discards the batch and leaves the previous checkpoint intact.
- Use one policy file and the Python standard library. The original collector must be a [scheduled Python worker](format.md#scheduled-snapshot-workers) with a `collect.py` entry point. The finished package can contain up to 12 Python files.
