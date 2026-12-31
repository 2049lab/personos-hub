[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [Publisher](../../shared/snapshots/publish.py) · [Offline tests](../../shared/snapshots/test_publish.py) · [简体中文](#中文指南)

# Scheduled task feed

The public catalog no longer offers this folder profile. This guide covers the snapshot format for worker authors and existing installations.

Any program that can write a JSON file can publish records. No SDK, agent, model or API key is required by PersonOS. The Mac checks the selected folder once a minute while PersonOS is running. Only `.posfeed` files directly inside it are read.

## Try one record

Run this from `shared/snapshots/` on macOS with Python 3.11 or newer. The optional [publisher](../../shared/snapshots/publish.py) uses only the standard library.

```sh
mkdir -p -m 700 "$HOME/PersonOS-Feeds"
echo '{"source":"garden","account":"garden-1","id":"entry-1","title":"Herbs","text":"Plant mint.","timestamp":"2026-04-02T09:00:00Z"}' |
  python3.11 -IB publish.py "$HOME/PersonOS-Feeds/garden.posfeed"
```

For an existing **Scheduled task feed** installation, select `~/PersonOS-Feeds`. The command writes one local file. PersonOS imports it on the next scan. Run it again with different text and the same ID to update the record.

The publisher accepts a single object or a nonempty array on standard input. Each call replaces the **entire file**. For multiple events, send a complete window in one array so a later write cannot hide earlier events between scans. Give each source and account its own filename. A mismatched account, duplicate ID, invalid row, extra field such as `api_key`, or linked destination stops publication. The last good snapshot stays in place. Review text fields for secrets yourself.

For cron, use absolute paths and run the publisher only after your producer finishes successfully. A failed producer could still emit valid but incomplete JSON. This example publishes an already finished batch.

```sh
python3.11 -IB publish.py "$HOME/PersonOS-Feeds/garden.posfeed" < snapshot.json
```

## Write a file from another application

1. Choose a dedicated folder for your producer in an existing **Scheduled task feed** installation.
2. Write a UTF-8 JSON array to a temporary file, then rename it to a stable name such as `calendar.posfeed`. Publish each record in only one current file. Keep your credentials, command and schedule outside the folder.
3. Confirm that the records appear in PersonOS. Replacing a file updates matching records. Removing a row or a file does not delete anything previously imported. Disconnect the folder to stop collection. Disable the producing job separately.

```json
[
  {
    "source": "calendar",
    "account": "account-1",
    "id": "event-42",
    "title": "Garden club",
    "text": "Meet at the greenhouse",
    "timestamp": "2026-04-02T09:00:00Z"
  }
]
```

The optional [Google Workspace example](google.md) writes a bounded snapshot of inbox metadata or primary calendar events through an already authorized CLI. It runs separately from PersonOS.

## Batch rules

All six fields are required strings. Use a short ASCII source slug and an opaque account reference. Limit `account`, `id` and `title` to 512 UTF-8 bytes each. Use ISO 8601 timestamps with whole seconds and a time zone. Allow at most 512 KiB of text including the `[source]` prefix and newline, with up to 8 MiB and 2,000 records per file. Use the same source, account and upstream ID when an entry changes. A malformed row or duplicate identity rejects that file before import. A producer should publish only completed pages and keep its last good snapshot on failure.

Only select a folder whose writers you trust. Anyone with write access can supply or revise records there. No command, attachment, URL or tool request is executed by this format.

## Install dedicated collectors

For the Mac scheduler, choose a specific plugin in **PersonOS Hub**. You can also use the standalone scripts without an SDK.

[Tasks and documents](apps.md) · [Google](google_extra.md) · [Exported chats](local.md) · [Activity and reading](history.md)

## 中文指南

以下说明供采集器开发者和已安装用户参考。普通脚本、cron 和第三方应用都能写入，不需要 SDK、Agent 或模型。Mac 上进入 `shared/snapshots/`，用 Python 3.11 或更高版本试写一条记录。

```sh
mkdir -p -m 700 "$HOME/PersonOS-Feeds"
echo '{"source":"garden","account":"garden-1","id":"entry-1","title":"香草","text":"种一盆薄荷","timestamp":"2026-04-02T09:00:00Z"}' |
  python3.11 -IB publish.py "$HOME/PersonOS-Feeds/garden.posfeed"
```

公开目录已下架「定时任务」。已安装的用户可以选择 `~/PersonOS-Feeds`。下一次扫描后即可看到这条记录。保持来源、账号和 ID 不变，修改正文再运行，原记录会更新。

[publish.py](../../shared/snapshots/publish.py) 从标准输入读取单条 JSON 或非空数组。**每次写入都会替换同名文件的全部内容**。一分钟内产生多条记录时，请合并为一个完整数组，避免未采集的记录被下一次写入覆盖。每个来源和账号使用独立文件名。账号不符、重复 ID、无效记录、多余的密钥字段或链接路径会阻止写入，保留上一份文件。正文中的敏感信息需要自行移除。

定时任务应使用绝对路径，并在上游任务成功后才发布结果，避免发布格式合法却缺少部分记录的数据。其他语言可直接生成上方的 JSON 数组，先写临时文件，全部写完再原子替换为固定的 `.posfeed` 文件。

PersonOS 运行期间，每分钟检查所选目录第一层。每份文件最多 2,000 条、8 MiB。来源、账号代号和记录 ID 共同决定身份，重放会去重，修改正文会更新。无效记录或批内重复会阻止该文件导入。请勿把凭据或隐私日志放入该目录。

[Google Workspace 示例](google.md)演示了如何复用命令行工具已有的授权，分别导出近期收件箱元数据和主日历事件。示例需要单独配置，不随采集器执行。

断开文件夹或卸载插件会停止读取，已采集资料保留。外部任务的定时器和上游授权由原工具管理，需要另外停止或撤销。
