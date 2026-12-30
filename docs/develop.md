[PersonOS Hub](../README.md) · [Manifest v1](format.md) · [CLI](../scripts/connector.py) · [简体中文](#中文速览)

# Build your own Hub

Use Python 3.11 or newer on macOS or Linux. Run the CLI from a **trusted checkout of this repository**, passing another directory for your own Hub. No account, SDK, model or running Mac client is required to build a ZIP.

## First collector

Pick a unique lowercase ID, for example `garden-log`. Start in a new, nonexistent directory. A parent directory must already exist.

```sh
python3 -IB scripts/connector.py init ../my-hub garden-log
python3 -IB scripts/connector.py check ../my-hub
python3 -IB scripts/connector.py fixture ../my-hub/fixtures/garden-log/expected.posfeed
python3 -IB scripts/connector.py pack ../my-hub garden-log
```

The generated Hub is independent. It contains a manifest, a JSON-to-feed worker, the standard library publisher, a synthetic input and expected output, and a generated index. The ZIP under `../my-hub/dist/` includes only the manifest and declared payload files. A second build with different bytes and the same version refuses to overwrite it.

For a built-in parser, create a declarative package instead. Choose one [supported format family](../scripts/catalog.py). The following ZIP contains only a manifest. The Mac parses the selected folder directly. A synthetic input lives in `fixtures/garden-calendar/sample.ics`, outside the ZIP.

```sh
python3 -IB scripts/connector.py init ../my-calendar garden-calendar --extensions ics
python3 -IB scripts/connector.py pack ../my-calendar garden-calendar
```

## Customize an existing collector

Use a [record policy](customize.md) to select records and change their title or text while reusing authentication, pagination and retries. To change the connection preview, edit [disclosure.json](format.md#connection-preview) and regenerate the index.

## Change the behavior

Edit `connectors/garden-log/collect.py`. A selected-file worker reads one JSON object from stdin. The Mac supplies `id`, an absolute `input` path, an opaque `account` label and a private `output` directory. Only read the selected input. Write visible, regular `.posfeed` files using the [six-field snapshot contract](../connectors/task-feed/README.md). Keep identities stable across retries. Never log message contents, paths or credentials.

The Mac stages declared Python files in a single directory. Use unique basenames and keep the entry point named `collect.py`. Declare each new file under `runtime.files` with its repository-relative path and 64 zeros for its initial SHA-256. Increase `version` before publishing changed bytes. Review all paths before updating.

```sh
python3 -IB scripts/connector.py update ../my-hub
python3 -IB scripts/connector.py check ../my-hub
```

`update` recalculates the digests of declared files and writes `index.json`. It does not discover or add scripts. `check`, `fixture`, `update` and `pack` never run code from the target Hub. A digest detects changes but cannot verify the author's identity.

### Optional execution test

**Review every worker file first.** This command executes Python twice with the full privileges of your user account. A temporary working directory and a minimal environment do not sandbox code. Run this only for code you trust.

```sh
python3 -IB scripts/connector.py test ../my-hub garden-log --trust-worker
```

The runner copies the verified files and `fixtures/garden-log/input.json` to a temporary directory. It uses account `demo`, allows 30 seconds per run and compares each single-file result with `fixtures/garden-log/expected.posfeed`. Use synthetic fixtures. Network workers, repository readers and declarative profiles require their own integration checks. For the [Git repository contract](format.md#selected-git-repositories), run `python3 -IB tests/test_worker_contract.py` from the public Hub root. It builds the Git Activity ZIP and exercises temporary repositories offline.

## Share

Build the ZIP again. Install it locally on a Mac with a compatible PersonOS client, review permissions, connect the fixture file and verify replay. Disconnect to stop future collection. Disconnecting preserves existing records.

To share a source, include `index.json`, manifests, declared files, synthetic fixtures, licensing and setup instructions in your own Git repository. In the connector market, add its HTTPS Git URL or select the Hub directory locally. Installation and granting collection are separate steps. Choose your own repository visibility and never commit credentials or real exports.

## 中文速览

在可信的 PersonOS Hub 工具仓运行上面的命令。`init` 只在新目录创建独立的 Hub。默认生成读取 JSON 的采集器和合成样本，添加 `--extensions ics` 可创建只用系统解析器的日历插件。

修改代码后提高版本，执行 `update` 重算摘要与目录，再执行 `check` 和 `pack`。将 `dist/` 下的 ZIP 拖入 PersonOS，或在市场中添加本地目录及 HTTPS Git 源。安装后还需单独授权。

`fixture` 只验证快照。只有完整指定 `test … --trust-worker` 才会运行目标仓的代码。它有当前用户的完整权限，只对已逐个核对过的可信文件执行。
