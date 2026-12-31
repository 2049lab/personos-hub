[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Calendar exports

**ICS** · macOS · Selected folder

Export an ICS snapshot from [Google Calendar](https://support.google.com/calendar/answer/37111?hl=en), [Outlook](https://support.microsoft.com/en-us/outlook/export-an-outlook-calendar-to-google-calendar) or [Zoho Calendar](https://www.zoho.com/calendar/help/import-export-calendars.html). Unzip first and copy only the calendars you intend to save.

PersonOS saves the title, times, location, description and recurrence rule for each event. It keeps the rule without generating individual occurrences and skips alarms.

PersonOS skips events marked `STATUS:CANCELLED` on import. If a later export marks an event as cancelled or leaves it out, its saved record stays in your library.

Each ICS file can contain up to 2,000 events and must fit within 20 MiB. Each record can hold up to 512 KiB of text.

## Start and stop

Install this profile in the marketplace and select a dedicated folder. Place finished ICS files directly in it. While running, PersonOS checks the folder every minute, skips hidden files and subfolders, and never signs in to your calendar account. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

从 Google 日历、Outlook 或 Zoho 日历导出 ICS。先解压，只保留要导入的日历。每条日程保存标题、时间、地点、描述与重复规则，忽略提醒，不展开重复规则。

导入时会跳过标记为 `STATUS:CANCELLED` 的日程。已保存的日程即使在后续导出中标为已取消或不再出现，也不会自动删除。

每份 ICS 文件不超过 20 MiB，最多 2,000 条日程。每条记录的文字上限为 512 KiB。

在 Mac 插件市场安装「日历导出文件」后选择专用文件夹，将导出完成的 ICS 文件直接放入其中。PersonOS 运行期间每分钟检查一次，跳过隐藏文件和子目录，无需登录日历账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
