# Google Calendar

Every 15 minutes, PersonOS checks your primary calendar for events in progress and those starting in the next 14 days. It saves each occurrence’s title, start time and end time when specified. All-day events show the dates covered, including the last day.

Cancelled occurrences are skipped. If a previously saved event is cancelled later, its earlier record remains in PersonOS.

1. Install the [Google Workspace CLI](https://github.com/googleworkspace/cli) and sign in with read access to your calendar.
2. Open **Connectors → PersonOS Hub**, install **Google Calendar** and choose **Connect**. Enter your primary email address.
3. To stop syncing, open **Installed**. PersonOS keeps the records already saved.

The [worker](collect.py) uses the [Google reader](../../shared/snapshots/google.py) to follow [Calendar page tokens](https://developers.google.com/workspace/calendar/api/v3/reference/events/list). It checks the account before and after reading. If another page remains after 2,000 events or 50 pages, the sync reports the limit and keeps the last complete result.

[Manifest](connector.json) · [Offline tests](../../tests/test_googlecalendar.py)

## 中文指南

PersonOS 每 15 分钟检查一次主日历，同步正在进行和未来 14 天的日程。每场日程保存标题、开始时间和已指定的结束时间。全天日程显示实际覆盖的起止日期，重复日程按场次分别记录。

采集时会跳过已取消的场次。如果日程在保存后才取消，PersonOS 会保留原记录。

1. 安装 [Google Workspace CLI](https://github.com/googleworkspace/cli)，登录并授予日历读取权限。
2. 在「连接器 → PersonOS Hub」安装 **Google Calendar**，点「连接」并填写主邮箱地址。
3. 在「已安装」中可以停止同步，PersonOS 会保留已保存的记录。

[插件](collect.py)通过 [Google 读取模块](../../shared/snapshots/google.py)逐页获取日程，读取前后会核对账号。读到 2,000 场或 50 页后若还有下一页，本轮会提示超限，并保留上次完整的结果。

[安装清单](connector.json) · [离线测试](../../tests/test_googlecalendar.py)
