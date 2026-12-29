[PersonOS Hub](../../README.md) · [任务格式](README.md) · [本地转换器](../../shared/snapshots/local.py) · [离线测试](../../shared/snapshots/test_local.py)

# 从聊天导出文件同步

选择一份已经导出的文件。转换器只读取其中可识别的文字，不登录账号、打开链接或加载附件。**它只能看到导出时的内容**。要采集新消息，需要上游重新导出。请只选有权处理的聊天，导出前尽量缩小范围。文字本身可能含有个人信息和凭据。

## 命令行

在 macOS 上使用 Python 3.11 或更高版本，进入 `shared/snapshots/`。以下每行可独立执行。先解压导出包，把示例路径替换为实际文件。每个账号给一个固定的非敏感代号，每个文件使用独立的输出名。

```sh
out="$HOME/PersonOS-Feeds"
mkdir -p -m 700 "$out"
python3.11 -IB local.py telegram result.json "$out/telegram.posfeed" --account a1
python3.11 -IB local.py slack team/2026-01-01.json "$out/team-01.posfeed" --account a1 --chat team
python3.11 -IB local.py discord channel.json "$out/discord.posfeed" --account a1
python3.11 -IB local.py whatsapp _chat.txt "$out/group.posfeed" --account a1 --chat group --timezone Asia/Shanghai --date-order dmy
python3.11 -IB local.py chatgpt conversations.json "$out/chatgpt.posfeed" --account a1
python3.11 -IB local.py claude conversations.json "$out/claude.posfeed" --account a1
```

用「定时任务」采集器授权输出目录。计划任务使用绝对路径，在上游成功导出后执行同一条命令。如果已通过客户端直接选择了导出文件，无需再手动运行相同任务。

| 来源 | 接受的文件 | 写入范围 |
| --- | --- | --- |
| [Telegram Desktop](https://github.com/telegramdesktop/tdesktop/blob/dev/Telegram/SourceFiles/export/output/export_output_json.cpp) | 单个对话或包含 `chats.list` 的 JSON | 发送者、正文和发出时间。跳过系统事件、验证码专用会话及已离开频道列表 |
| [Slack](https://slack.com/help/articles/220556107-How-to-read-Slack-data-exports) | 一个频道的一份每日 JSON 数组 | 用户 ID、可见文字和原时间。同一文件内合并修改，忽略删除记录及被删内容。不同日期文件之间无法还原全部修改历史 |
| [DiscordChatExporter](https://github.com/Tyrrrz/DiscordChatExporter/blob/249c59864b73d0b3b46ac664d33d68479a34bc3d/DiscordChatExporter.Core/Exporting/JsonMessageWriter.cs) | 单频道 JSON | 非机器人作者的普通消息和回复，跳过引用预览和附件 |
| [WhatsApp](https://faq.whatsapp.com/1180414079177245/) | UTF-8 聊天 TXT | 数字日期、方括号或短横线格式、多行正文，支持 24 小时或英文 AM/PM |
| ChatGPT | 含 `mapping` 与 `current_node` 的单个会话数组文件 | 只取当前分支的用户和助手可见文本、语音转写。跳过系统、工具、推理和其他分支 |
| [Claude](https://support.claude.com/en/articles/9450526-export-your-claude-data) | 含 `chat_messages` 的会话数组文件 | human 和 assistant 的文本块。早期格式读取纯文本字段，跳过结构化思考和工具块 |

Slack 和 WhatsApp 的 `--chat` 默认取文件名去掉扩展名。建议手动指定不会变化的频道或会话代号，避免同名文件混淆。WhatsApp 必须指定导出所在时区。日月年顺序使用 `dmy`，月日年使用 `mdy`，年月日使用 `ymd`。无法区分夏令时重复时刻时会报错。TXT 没有消息 ID，按会话、时间、发件人和同一时刻出现的顺序识别。导出范围、发送者名称或排序变化可能影响匹配。请检查纯文本中类似时间戳的内容和本地化系统提示。

## 重放与停止

每份输入最多 128 MiB，拒绝符号链接、硬链接和读取中发生变化的文件。单条正文含来源标识上限为 512 KiB。每片最多 2,000 条、8 MiB，依次写到原名、`-0002.posfeed` 等文件。隐藏的 `.parts` 清单用于核对归属和回收多余分片，和输出一起保留。不要手工修改同名分片或把同一条记录交给两个任务。

每次先校验全部分片，再逐文件原子替换。相同内容不重写，空结果、无效消息或文件冲突会保留上次结果。多文件间没有事务保证，意外中断后用同一份输入重跑。已导入的记录不会因源文件删行而自动删除。停用计划任务并在 PersonOS 断开目录即可停止后续采集。

用 `python3.11 -IB test_local.py` 运行合成样本测试。
