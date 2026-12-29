[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Scheduled task feed

Use an authorized CLI, cron job or Agent schedule to write records to a dedicated local directory. A deterministic job can run without a model. The Mac checks the directory once a minute while PersonOS is running. Only files ending in `.posfeed` directly inside it are read.

1. Install **Scheduled task feed** in **Connectors → Plugin Market**. Choose a dedicated folder for your producer.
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

All six fields are required strings. Use a short ASCII source slug and an opaque account reference. Keep `account`, `id` and `title` under 512 UTF-8 bytes each. Use ISO 8601 timestamps with whole seconds and a time zone. Keep each record below 512 KiB and the file within 8 MiB and 2,000 records. Use the same source, account and upstream ID when an entry changes. A malformed row or duplicate identity rejects that file before import. A producer should publish only completed pages and keep its last good snapshot on failure.

Only select a folder whose writers you trust. Anyone with write access can supply or revise records there. No command, attachment, URL or tool request is executed by this format.

## 中文指南

在 Mac 的「连接器 → 插件市场」安装「定时任务」并选择一个专用文件夹。让已有授权的工具或 Agent 定时任务把记录按上方格式写到临时文件，完成后原子替换为固定文件名，例如 `calendar.posfeed`。任务可以直接执行只读脚本，不需要模型回答，也无需把账号密码交给 PersonOS。

PersonOS 运行期间，每分钟检查所选目录第一层。每份文件最多 2,000 条、8 MiB。来源、账号代号和记录 ID 共同决定身份，重放会去重，修改正文会更新。无效记录或批内重复会阻止该文件导入。请勿把凭据或隐私日志放入该目录。

[Google Workspace 示例](google.md)演示了如何复用命令行工具已有的授权，分别导出近期收件箱元数据和主日历事件。示例需要单独配置，不随采集器执行。

断开文件夹或卸载插件会停止读取，已采集资料保留。外部任务的定时器和上游授权由原工具管理，需要另外停止或撤销。
