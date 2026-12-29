[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# flomo

**Experimental.** Collect recent text notes through the [official flomo MCP service](https://help.flomoapp.com/advance/mcp/). The transport and parser have been tested offline with synthetic replies. An authenticated account has not been tested. Requires flomo Pro or Max and PersonOS for Mac build 22 or later.

1. In flomo, create a dedicated [MCP Token](https://help.flomoapp.com/advance/mcp/token.html). A webhook for posting notes cannot read them. The token can grant write access as well.
2. In **Connectors → PersonOS Hub**, review the [MCP reader](../../shared/cnnotes/flomo_notes.py), install **flomo** and enter the token and a fixed account label. Use a different label when switching accounts and keep it across key rotations. A label separates records but cannot verify identity. The Mac stores the token in Keychain. Python runs with your user permissions.

Every 15 minutes while PersonOS runs, the reader negotiates a session at `https://flomoapp.com/mcp`, verifies the search tool's advertised parameters and calls only `memo_search`. It requests up to 20 notes across today and the previous six local dates. It saves up to 2,048 characters of text, the creation time and a stable memo slug or ID. Dates without an offset use the Mac's local time. It skips deleted notes and empty text. Attachments are never downloaded.

This integration accepts a structured result or a JSON text result. The [public client example](https://github.com/Jack5316/flomo_skill/blob/main/_scripts/flomo_sync.py) illustrates date filters and note fields. A permission failure, unsupported tool schema, unrecognized result or missing identity aborts the batch. No alternative sign-in or write call is attempted.

Edits update the saved note while it remains in the window. Older edits and notes outside the result limit may be missed. Stop the collector in PersonOS or revoke its MCP token in flomo. Previously saved records survive revocation and upstream deletion.

## 中文指南

### flomo 浮墨笔记

**实验性采集器。** 已使用合成数据测试通信和解析，尚未用登录账号验证。需要 flomo Pro 或 Max 会员，以及 Mac 构建号 22 或更新版本。

在 flomo 设置中单独创建[用于读取的 MCP Token](https://help.flomoapp.com/advance/mcp/token.html)。写入笔记的 Webhook 无法读取笔记。MCP Token 可能同时具有写权限。在「连接器 → PersonOS Hub」查看[采集代码](../../shared/cnnotes/flomo_notes.py)，安装 flomo 并填写令牌和固定账号代号。更换令牌时沿用代号，切换账号时另选代号。代号仅用于区分账号，不能核实身份。令牌保存在钥匙串，Python 以当前用户权限运行。

PersonOS 运行期间每 15 分钟连接一次[官方 MCP 服务](https://help.flomoapp.com/advance/mcp/)，核对查询参数后只调用 `memo_search`。按本地日期查询今天和前 6 天内的最多 20 条笔记。保存每条笔记最多 2,048 个字符的文字、创建时间和稳定标识。没有时区的时间按 Mac 本地时区解释。不下载附件，跳过已删除或没有文字的笔记。

仅支持结构化或 JSON 文本结果。授权失效、工具参数不兼容、返回格式不支持或缺少标识时，整批不写入。时间和数量范围内的笔记再次编辑会更新记录，超出范围的修改可能遗漏。可在 PersonOS 停止采集或在 flomo 注销令牌。停用或删除来源笔记不会自动删除已存原件。
