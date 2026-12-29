[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Calendar exports

**ICS** · macOS · Selected folder

Export an ICS snapshot from [Google Calendar](https://support.google.com/calendar/answer/37111?hl=en), [Outlook](https://support.microsoft.com/en-us/outlook/export-an-outlook-calendar-to-google-calendar) or [Zoho Calendar](https://www.zoho.com/calendar/help/import-export-calendars.html). Unzip first and copy only the calendars you intend to save.

Each VEVENT becomes a record with its summary, times, location, description and recurrence details when present. Recurrences stay as rules. The reader skips alarms and does not infer cancellations from missing entries.

## Start and stop

Install this profile in the marketplace, then select a dedicated folder. PersonOS checks its top level every minute while running. Only place finished exports there, up to 20 MiB per file. It never signs in to the source. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

从 Google 日历、Outlook 或 Zoho 日历导出 ICS。先解压，只放入选定的日历。每条日程保存标题、时间、地点、描述与重复规则，忽略提醒，不展开重复规则，记录消失不会触发删除。

在 Mac 插件市场安装「日历导出文件」后选择专用文件夹。仅放入已导出完成的普通文件，每份不超过 20 MiB。PersonOS 运行期间每分钟检查目录第一层，不登录云账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
