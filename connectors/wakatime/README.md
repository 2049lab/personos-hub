# WakaTime

Daily coding time and language breakdowns in seconds for the last seven days. Uses the start of each active day in the service’s time zone. Excludes project names, file paths, source code and machine details.

Create a [personal OAuth token](https://wakatime.com/oauth) with access to language summaries (`read_summaries.languages`). The plugin API key only supports writes. Use a distinct account label for each login and keep the label when rotating tokens. The API response does not identify the account.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **WakaTime** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://wakatime.com/developers) · [Manifest](connector.json)

## 中文指南

读取近七天每日编程总时长和各语言时长，单位为秒。时间取服务时区内有活动日期的起点。跳过项目名称、文件路径、源码和设备信息。

在[个人 OAuth 页面](https://wakatime.com/oauth)生成可读取语言统计的令牌（`read_summaries.languages`）。编辑器插件的 API key 只能写入。 每个账号使用不同代号，更新令牌时保留原代号。此接口的返回值无法识别账号。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **WakaTime** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://wakatime.com/developers) · [安装清单](connector.json)
