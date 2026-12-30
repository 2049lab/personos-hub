[PersonOS Hub](../README.md) · [Protocol v1](format.md) · [CLI](../scripts/connector.py) · [Publish](publishing.md) · [简体中文](#中文速览)

# Build and share a collector

Use Python 3.11 or newer on macOS or Linux. Run these commands from a trusted checkout of PersonOS Hub. You can create a local ZIP, publish your own Hub or [apply to the default market](publishing.md) from your own repository.

## First collector

For a fresh checkout, run the following in a workspace where you can create two sibling folders. The tools stay in `personos-hub`. Your independent project goes in `my-hub`.

```sh
git clone https://github.com/2049lab/personos-hub.git
cd personos-hub
```

Choose a unique lowercase ID and a new directory under an existing parent. The following example creates a Hub next to this checkout. Its worker converts one selected JSON file to one record. The Mac checks the file for changes every minute while collection is active.

```sh
python3.11 -IB scripts/connector.py init ../my-hub garden-log
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py fixture ../my-hub/fixtures/garden-log/expected.posfeed
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

The last command prints the path to `../my-hub/dist/garden-log-0.1.0.zip`. Drag it into the PersonOS connector market or choose **Local install**. After installation, connect `../my-hub/fixtures/garden-log/input.json` to try the sample. Look for **Window garden** in PersonOS. Disconnect when finished.

[Scheduled worker contract](format.md#scheduled-snapshot-workers) · [Account example](../connectors/v2ex/) · [Directory example](../connectors/koreader/) · [Record format](../connectors/task-feed/README.md) · [Test the worker](#optional-execution-test)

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

The Mac stages declared Python files in one directory. Use unique basenames and keep the entry point named `collect.py`. Declare each new file under `runtime.files` with its repository-relative path and 64 zeros for its initial SHA-256. Bump `version` for changes to the manifest or executable files. A preview-only edit leaves a local ZIP unchanged. Publish a higher version for an update to a community listing. Keep the same package ID and installation source. For a market install, refresh that market. For a local ZIP, select the new ZIP manually. Confirm the update and reconnect. Switching to a different market for the same ID requires removing the previous installation first.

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
- **Your own Hub** — commit `index.json`, manifests, previews, declared files, synthetic fixtures, licensing and setup instructions. Publish the contents of `my-hub` at the root of your default branch. In **连接器 → PersonOS Hub → 管理市场**, paste the HTTPS repository URL, select **添加市场**, then click **＋** beside the collector and confirm installation. The `.git` suffix is optional. You can also select a local Hub directory. Choose your repository visibility and keep credentials and real exports out of the repository.
- **The default market** — [publish from your own GitHub repository](publishing.md). You maintain the upstream code and control releases. The Hub distributes versions approved for listing.

### Prepare a community release

Keep `README.md`, your MIT `LICENSE` and `connectors/` together at your Hub root. This can be a subdirectory of an existing repository. Preserve third-party notices. For a worker, include the license notice in a declared module so it reaches ZIP users.

Local testing and independent distribution need no registration. When ready to authorize the public Hub to mirror your package, review `connectors/<id>/PERSONOS.example.json` and rename it to `PERSONOS.json`. Each package needs its own authorization. The JSON starter also includes `example.json`. Replace its input and expected text with fictional data that exercise your implementation.

Publish an upstream release and [submit the collector](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml). For example, a Hub at `tools/reading` in your repository uses `tools/reading` as its directory and `garden-log` as the ID of the sample above. Hub tools generate both the mirror and the [registration](format.md#community-listings). Make subsequent changes upstream. See the [publishing guide](publishing.md) for the release and update process.

## 中文速览

**[创建第一个采集器](#创建第一个采集器) · [协议与示例](#协议与示例) · [本地试装与升级](#本地试装与升级) · [发布到默认市场](publishing.md#中文指南)**

用自己的仓库维护采集器，无需 Agent SDK。已有连接方式能满足需求时，可以直接安装 ZIP，无需重新编译客户端。只想筛掉推广邮件或调整保存的内容，可以写[本地筛选规则](customize.md#中文指南)。

### 创建第一个采集器

在 macOS 或 Linux 准备 Git 和 Python 3.11 或更高版本。在一个可写的工作目录运行下面的命令。已有 Hub 工具仓库时，在仓库根目录从第三行开始执行。下文用 `python3.11`，安装了更高版本时换成对应命令。

```sh
git clone https://github.com/2049lab/personos-hub.git
cd personos-hub
python3.11 -IB scripts/connector.py init ../my-hub garden-log
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py fixture ../my-hub/fixtures/garden-log/expected.posfeed
```

`personos-hub/` 提供开发工具，旁边新建的 `my-hub/` 是你的项目。请用一个尚不存在的目录。这个示例把用户选定的 JSON 文件转成一条记录。检查生成的 `../my-hub/connectors/garden-log/collect.py` 和 `../my-hub/shared/publish.py` 后，再执行以下两条命令。

```sh
python3.11 -IB scripts/connector.py test ../my-hub garden-log --trust-worker
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

`fixture` 只校验样例格式。`test` 会用当前用户权限执行两轮采集，两轮都要与预期文件一致。`pack` 输出 `../my-hub/dist/garden-log-0.1.0.zip`。

### 协议与示例

[Hub 协议 v1](format.md) 定义字段和兼容规则。开发时按任务查阅下表。

| 你要实现什么 | 看哪段规范 | 参考代码 |
| --- | --- | --- |
| 让客户端识别并安装采集器 | [清单字段](format.md#hub-catalog-v1) · [可安装包](format.md#installable-packages) | [V2EX 清单](../connectors/v2ex/connector.json) |
| 定时读取账号数据 | [定时采集入口](format.md#scheduled-snapshot-workers) · [连接参数](format.md#connection-forms-in-mac-build-22) | [V2EX 采集代码](../connectors/v2ex/collect.py) · [离线用例](../tests/cases_v2ex.py) |
| 扫描用户指定的目录 | [目录选择](format.md#connection-forms-in-mac-build-22) | [KOReader](../connectors/koreader/) |
| 复用内置文件解析器 | [文件类型与运行方式](format.md#installable-packages) | [日历 ICS 清单](../connectors/calendar-exports/connector.json) |
| 生成采集记录 | [六字段快照](../connectors/task-feed/README.md#中文指南) | [写入与校验](../shared/snapshots/publish.py) |
| 展示读取范围和留存字段 | [连接预览](format.md#connection-preview) | [V2EX 预览](../connectors/v2ex/disclosure.json) |
| 分发和升级 | [目录索引](format.md#index) · [版本规则](format.md#compatibility-and-versioning) | [独立发布指南](publishing.md#中文指南) |

上面的示例使用 `python-worker-v1`。Mac 定时启动 `collect.py`，通过标准输入发送一份 JSON。脚本从 `input` 读取授权文件，用 `account` 区分账号，将完整的 `.posfeed` 文件写到 `output` 目录。账号采集器收到的参数取决于连接方式。

每条记录包含 `source`、`account`、`id`、`title`、`text` 和 `timestamp` 六个字段。前三项共同确定记录身份，重复采集同一条时保持不变。时间精确到秒并注明时区，例如 `2026-04-02T09:00:00Z`。

如果只需导入 ICS 日历文件，可用 `python3.11 -IB scripts/connector.py init ../my-calendar garden-calendar --extensions ics` 生成文件型采集器，直接复用客户端的解析器。要引入新的原生事件或持续订阅接口，需要客户端配合支持，先看[触发方式](format.md#what-starts-collection)与[宿主集成](format.md#host-integrations)。

### 本地试装与升级

在 Mac 的「连接器」里选择一种方式试装。

- **从仓库安装**　把 `my-hub` 中的索引、清单、预览和程序文件提交到仓库默认分支，确保打开仓库就能看到 `index.json`。在「连接器 → PersonOS Hub → 管理市场」粘贴仓库首页的 HTTPS 地址（末尾可带 `.git`），点「添加市场」，再点 Garden Log 旁的「＋」并确认安装。一个仓库可以放多个采集器，无需申请官方收录。
- **开发调试**　打开市场菜单 →「管理市场」→「选择本地目录」，添加 `my-hub` 根目录。安装 Garden Log，选择 `fixtures/garden-log/input.json` 并允许采集。PersonOS 运行期间每分钟检查该文件，成功后可找到标题为 **Window garden** 的记录。
- **分享单个包**　将生成的 ZIP 拖入市场并确认安装。ZIP 只含清单与声明的程序文件。要查看自己编写的连接预览，请添加整个市场，预览随 `index.json` 分发。

修改采集逻辑时，更新 `collect.py`、测试样例和 `disclosure.json`。预览里用 `reads` 写实际读取范围，`saves` 列保存字段，`example` 展示一条虚构结果。新增辅助模块时，先在 `connector.json` 的 `runtime.files` 中登记相对路径和 64 个零。

试发修订版时，打开 `../my-hub/connectors/garden-log/connector.json`，保留原插件 ID，把 `version` 从 `0.1.0` 提升到 `0.1.1`，再从工具仓库根目录运行以下命令。

```sh
python3.11 -IB scripts/connector.py update ../my-hub
python3.11 -IB scripts/connector.py check ../my-hub
python3.11 -IB scripts/connector.py test ../my-hub garden-log --trust-worker
python3.11 -IB scripts/connector.py pack ../my-hub garden-log
```

`update` 重算已声明文件的摘要并生成索引。通过市场安装的同一 ID 在原市场刷新后可升级，本地 ZIP 需要手动选择新包。升级时用户确认并重新授权。若要切换同一 ID 的安装来源，先卸载旧包。已保存的记录会保留。

### 发布与协作

- **独立分发**　分享 ZIP 或把自己的 Hub 根目录作为 Git 仓库发布，用户可以自行添加市场。
- **申请默认市场收录**　按[中文发布指南](publishing.md#中文指南)准备使用说明、MIT 许可证和测试证据。确认授权后将包内的 `PERSONOS.example.json` 改名为 `PERSONOS.json`，在自己的仓库发版，再[提交收录申请](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml)。
- **参与维护**　社区插件的修改提交给原作者。官方维护的采集器按[贡献指南](../CONTRIBUTING.zh-CN.md)提 PR。
