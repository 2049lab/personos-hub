[PersonOS Hub](../README.md) · [Manifest v1](format.md) · [CLI](../scripts/connector.py) · [简体中文](#中文速览)

# Build and share a collector

Use Python 3.11 or newer on macOS or Linux. Run these commands from a trusted checkout of PersonOS Hub. You can create a local ZIP, publish your own Hub or [apply to the default market](publishing.md) from your own repository.

## First collector

Choose a unique lowercase ID and a new directory under an existing parent. The following example creates a Hub next to this checkout. Its worker converts one selected JSON file to one record. The Mac checks the file for changes every minute while collection is active.

```sh
python3.11 -IB scripts/connector.py init ../my-hub garden-log
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py fixture ../my-hub/fixtures/garden-log/expected.posfeed
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

The last command prints the path to `../my-hub/dist/garden-log-0.1.0.zip`. Drag it into the PersonOS connector market or choose **Local install**. After installation, connect `../my-hub/fixtures/garden-log/input.json` to try the sample. Look for **Window garden** in PersonOS. Disconnect when finished.

To use a built-in parser, pick extensions from one [supported format family](../scripts/catalog.py). This example reads calendar exports from a selected folder. Its ZIP contains just the manifest. To test the import, select the folder `../my-calendar/fixtures/garden-calendar/` containing `sample.ics`.

```sh
python3.11 -IB scripts/connector.py init ../my-calendar garden-calendar --extensions ics
python3.11 -IB scripts/connector.py pack ../my-calendar garden-calendar
```

## Describe the connection

`init` generates `connectors/<id>/disclosure.json` beside `connector.json`. Update the [three preview fields](format.md#connection-preview) together with the implementation and synthetic fixtures. For the JSON worker, the file describes one record in a selected file.

```json
{
  "reads": "One record from a selected JSON file up to 8 MiB",
  "saves": "Title, text, event time, source, account label and record ID",
  "example": "Window garden · Plant basil."
}
```

Write each value on one line. State the actual source and selection in `reads`, the fields persisted in `saves`, and a fictional result in `example`. The Mac adds the schedule. For a folder profile, list only the extensions that the manifest accepts. Keep setup steps in your README.

To see the preview on Mac build 24 or later, add the Hub root as a local market, then open the collector details. After edits, run `update`, then refresh the market. The preview travels in `index.json`. ZIPs contain only the manifest and its declared payloads, so a standalone ZIP cannot carry a custom preview. Existing independent Hubs can keep using the v1 format without a preview. The public Hub requires one for every collector.

## Customize an existing collector

Use a [record policy](customize.md) to select records and change their title or text while reusing authentication, pagination and retries. To change how the source is read, edit your own copy. Send shared improvements to the publisher’s repository, or [open a Hub PR](../CONTRIBUTING.md) for an official package.

## Change the behavior

Edit `connectors/garden-log/collect.py`. A selected-file worker reads one JSON object from stdin. The Mac supplies `id`, an absolute `input` path, an opaque `account` label and a private `output` directory. Read only the selected file. Write visible, regular `.posfeed` files using the [six-field snapshot contract](../connectors/task-feed/README.md). Preserve identities across retries and keep message contents, paths and credentials out of logs.

The Mac stages declared Python files in one directory. Use unique basenames and keep the entry point named `collect.py`. Declare each new file under `runtime.files` with its repository-relative path and 64 zeros for its initial SHA-256. Bump `version` for changes to the manifest or executable files. A preview-only edit leaves a local ZIP unchanged. Publish a higher version for an update to a community listing.

```sh
python3.11 -IB scripts/connector.py update ../my-hub
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

`update` recalculates hashes for declared files, validates previews and regenerates `index.json`. Review the paths and resulting diff. The CLI leaves your preview text intact. Packing different bytes under an existing ZIP filename fails. The `check`, `fixture`, `update` and `pack` commands only inspect files.

### Optional execution test

Review the worker and its dependencies first. The following command runs both attempts with your Mac or Linux user permissions.

```sh
python3.11 -IB scripts/connector.py test ../my-hub garden-log --trust-worker
```

The runner copies verified files and `fixtures/garden-log/input.json` to a temporary directory. It uses account `demo`, allows 30 seconds per run and compares each single-file result with `fixtures/garden-log/expected.posfeed`. Use synthetic fixtures. Network workers, repository readers and declarative profiles need their own integration checks. For the [Git repository contract](format.md#selected-git-repositories), run `python3.11 -IB tests/test_worker_contract.py --only git-activity` from the public Hub root to exercise the Git Activity ZIP against temporary repositories.

## Try the public package test

This exercise uses the **official package** test suite in a disposable fork. Independent publishers can skip it and [apply from their own repository](publishing.md). Copy only `../my-hub/connectors/garden-log` to `connectors/garden-log`. In its manifest, replace the path `shared/publish.py` with `shared/snapshots/publish.py`. The public Hub already includes this module. Add `tests/cases_garden.py` with the following synthetic input.

```python
def cases():
    plant = b'{"id":"garden-1","title":"Window garden","text":"Plant basil.","timestamp":"2026-04-02T09:00:00Z"}'
    return {"garden-log": dict(job={}, file=("plant.json", plant), expected="Plant basil.")}
```

```sh
python3.11 -IB scripts/connector.py update .
python3.11 -IB tests/test_worker_contract.py --only garden-log
```

Expect one record, identical replay and a rejected read with no output. Adapt this case to your own source. The garden fixture is a practice package. To offer a new collector for official maintenance, include a real integration, guide, homepage links and [evidence](../CONTRIBUTING.md#verify-and-submit). For HTTP and CLI fixtures, see [account examples](../tests/cases_google.py).

## Share

- **One ZIP** — distribute the file printed by `pack`. Test installation, replay and disconnection on a compatible Mac. Include the setup guide with the download.
- **Your own Hub** — commit `index.json`, manifests, previews, declared files, synthetic fixtures, licensing and setup instructions. Add the HTTPS Git URL or the local Hub directory in the market. Choose your repository visibility and keep credentials and real exports out of the repository.
- **The default market** — [publish from your own GitHub repository](publishing.md). You maintain the upstream code and control releases. The Hub distributes versions approved for listing.

### Prepare a community release

Keep `README.md`, your MIT `LICENSE` and `connectors/` together at your Hub root. This can be a subdirectory of an existing repository. Preserve third-party notices. For a worker, include the license notice in a declared module so it reaches ZIP users.

Local testing and independent distribution need no registration. When ready to authorize the public Hub to mirror your package, review `connectors/<id>/PERSONOS.example.json` and rename it to `PERSONOS.json`. Each package needs its own authorization. The JSON starter also includes `example.json`. Replace its input and expected text with fictional data that exercise your implementation.

Publish an upstream release and [submit the collector](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml). For example, a Hub at `tools/reading` in your repository uses `tools/reading` as its directory and `garden-log` as the ID of the sample above. Hub tools generate both the mirror and the [registration](format.md#community-listings). Make subsequent changes upstream. See the [publishing guide](publishing.md) for the release and update process.

## 中文速览

在可信的 PersonOS Hub 仓库根目录运行上面的命令。默认的 `init` 示例读取用户选择的一个 JSON 文件。加上 `--extensions ics` 就能使用 Mac 内置的日历导入器。两个示例都自带虚构数据。

每个新采集器都有 `disclosure.json`。用 `reads` 写清实际读取范围，用 `saves` 列出落库字段，用 `example` 展示一条虚构记录。改动采集逻辑时，一起更新说明和样例。只想筛选记录或调整留存字段，可以直接写[本地规则](customize.md#中文指南)。

修改程序或清单后提高版本，依次执行 `update`、`check` 和 `pack`。只改说明时执行 `update` 和 `check` 即可。Mac 构建版 24 起，在市场中添加本地 Hub 根目录或 HTTPS Git 源，刷新后可检查连接预览。单个 ZIP 只含清单和声明的程序文件，可直接拖入市场安装。

`fixture` 校验快照格式。核对过程序后，可用 `test … --trust-worker` 执行两轮样例，验证重放结果。想参与官方项目，可以用[官方测试示例](#try-the-public-package-test)在临时 Fork 演练打包、重放和拒绝读取。

独立开发者可以在自己的 GitHub 仓库或子目录发版。先准备好使用说明、MIT 许可证和虚构测试数据。确认同意 Hub 分发后，将包内的 `PERSONOS.example.json` 改名为 `PERSONOS.json`，随版本一起发布，再[申请收录](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml)。每个包单独授权。后续仍在自己的仓库更新，详见[发布指南](publishing.md#中文指南)。

改进社区采集器，请到发布者仓库提交修改。改进官方采集器，或希望 PersonOS 共同维护新包，请按[贡献指南](../CONTRIBUTING.zh-CN.md)提交 PR。
