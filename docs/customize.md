[PersonOS Hub](../README.md) · [Collector development](develop.md) · [简体中文](#中文指南)

# Customize a collector locally

Use a Python function to choose which records reach PersonOS and what each title and text contain. PersonOS uses the same connection form and schedule. The original collector reads the source. The policy runs on your Mac after retrieval and before import.

## Build a ZIP

From a Hub checkout with Python 3.11 or newer, save this file as `record_policy.py`. This example keeps the title as the only descriptive content. PersonOS requires both fields to have a value.

```python
def transform(record):
    record["text"] = record["title"]
    return record
```

```sh
python3.11 -IB scripts/customize.py gmail --policy record_policy.py --output .build/packages
```

In **Connectors → Local install**, select the ZIP at the printed path and connect the account. The package keeps the original ID and replaces that collector. If the original is installed from a different source, remove it first. Previously imported records stay in your library.

Each build defaults to the next patch of the source version. Use `--version` for subsequent edits and `--root` to read another Hub checkout.

```sh
python3.11 -IB scripts/customize.py gmail --root ../personos-hub --policy record_policy.py --version 0.3.0 --output .build/packages
```

## Filter promotional mail

Replace the first function with this example. Edit the sender and subject patterns for your mailbox.

```python
def transform(record):
    if record["source"] == "gmail":
        sender = record["text"].casefold()
        subject = record["title"].casefold()
        if "offers@example.invalid" in sender or subject.startswith(("[promo]", "限时优惠")):
            return None
    return record
```

## Record contract

- `transform(record)` receives a copy of one [six-field record](../connectors/task-feed/README.md). Return it unchanged, edit `title` and `text`, or return `None` to drop it. Preserve `source`, `account`, `id` and `timestamp`.
- Use a deterministic function. A retry can deliver the same record again. Filtering out a whole batch still completes that batch. On an exception or invalid record, the host discards the output and retains its previous checkpoint.
- The [packager](../scripts/customize.py) verifies the original manifest and file hashes, checks the policy syntax, and builds a ZIP without running either program. It keeps connection modules and renames the original entry to `base_collect.py`. The [new entry](../shared/policies/collect.py) runs both programs using your Mac account. Review the code before installing.
- Use the Python standard library. The package includes one policy file. This works with [scheduled Python collectors](format.md#scheduled-snapshot-workers) that use `collect.py`, within the 12-file package limit.

## 中文指南

在 Mac 上用一段 Python 决定哪些记录写入 PersonOS，以及标题和内容如何保存。原采集器负责登录和读取数据，规则在数据写入前执行。

1. 在 Hub 仓库下新建 `record_policy.py`，选择上方一个示例。第一个示例只保留标题，将内容也设为标题。第二个示例按发件人和主题过滤 Gmail 推广邮件。
2. 用 Python 3.11 或更新版本运行 `python3.11 -IB scripts/customize.py gmail --policy record_policy.py --output .build/packages`。
3. 在「连接器」里选择本地安装，打开命令输出的 ZIP，再连接账号。定制包沿用原插件 ID。若已从其他来源安装同名插件，先卸载原插件。已导入的记录会保留。
4. 再次改动规则时，用 `--version` 指定更高版本。可用 `--root` 指向另一个 Hub 仓库。

`transform(record)` 每次接收一条记录的副本。可以修改 `title` 和 `text`，或返回 `None` 跳过。来源、账号、记录 ID 和时间保持不变。重试时同一条记录会再次进入规则，建议让相同输入产生相同结果。

整批过滤完成后，邮件同步会继续向前。规则报错或输出无效时，整批作废，保留上次的同步进度。打包时只检查文件和语法，安装后规则与采集器以当前 Mac 用户权限运行。请先检查两份代码。

支持以 `collect.py` 为入口的定时 Python 采集器。规则使用 Python 标准库，打包时包含一个规则文件，插件最多包含 12 个 Python 文件。
