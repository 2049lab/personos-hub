[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Apple Calendar and Reminders

Bring upcoming events and recently completed tasks into PersonOS from the calendars and reminder lists you already use on your Mac. The collector ships with compatible Mac builds and is off by default. No developer account, API key or file export is required.

## Choose what to sync

1. Open **Connectors → PersonOS Hub** and select **Apple Calendar and Reminders**.
2. Grant access to Calendars, Reminders or both. macOS asks separately for each. The reader uses full access to read items and never changes them.
3. Select the calendars or reminder lists to include. An empty selection collects nothing. Check the titles in shared calendars before including them.

While PersonOS runs on an unlocked Mac, it checks the selected sources every 15 minutes. Dates follow the Mac’s local calendar. The window covers the previous seven days, today and the next 14 days.

| Source | Included items | Saved details |
| --- | --- | --- |
| Calendar | Events overlapping the window, excluding cancelled events | Title, start and end times, all-day status |
| Reminders | Open reminders due in the window and reminders completed since the start of the window | Title and status, with the due date for open tasks or the completion time for finished ones |

Each pass takes up to 500 items closest to now per source. Titles are limited to 256 characters and may contain sensitive information. Notes and locations are excluded. Items outside the window or limit may never be saved.

Changes to items still in scope update their summaries. Stop collection in PersonOS or revoke either system permission in **System Settings → Privacy & Security**. Removing a selection, revoking permission or deleting the original item in Calendar or Reminders leaves previously saved records in the PersonOS library.

## Check the reader

On macOS 26 with Xcode, run these offline checks from the Hub root.

```sh
dir=$(mktemp -d)
xcrun swiftc -swift-version 5 -parse-as-library -target "$(uname -m)-apple-macosx26.0" \
  connectors/apple-planner/mac/PlannerReader.swift \
  connectors/apple-planner/tests/PlannerCheck.swift -o "$dir/check" && "$dir/check"
rm "$dir/check" && rmdir "$dir"
```

## 中文指南

### Apple 日历与提醒事项

在 Mac 上打开「连接器 → PersonOS Hub」，选择「Apple 日历与提醒事项」。支持此功能的 Mac 客户端已内置采集器，默认关闭。无需开发者账号、密钥或导出文件。

日历和提醒事项分别授权，可以只开其中一项。系统要求授予完全访问权限，采集器只读取，不修改原有日程或提醒。授权后选择要同步的日历或清单，未选择就不会采集。共享日历的标题也可能包含敏感信息。

Mac 已解锁且 PersonOS 正在运行时，每 15 分钟检查一次。按 Mac 本地日期计算，范围覆盖过去 7 天、今天和未来 14 天。

- **日历**收录与这 22 天有交集且未取消的日程，保存标题、起止时间及是否全天。
- **提醒事项**收录这段时间内到期的未完成事项，以及从窗口起点至今已完成的事项。保存标题和状态，未完成的事项记录到期时间，已完成的事项记录完成时间。

每类每轮最多保存距当前时间最近的 500 项，标题最多保留 256 个字符，跳过正文、备注和地点。超出时间或数量范围的记录可能遗漏。仍在范围内的事项有变化时会更新摘要。

可以在 PersonOS 中取消选择或停止采集，也可以在「系统设置 → 隐私与安全性」中单独撤销日历或提醒事项的权限。停止、撤权或在来源应用中删除事项，都不会自动删除已存入 PersonOS 原件库的记录。
