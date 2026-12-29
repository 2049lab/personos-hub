[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Agent sessions

Keep a local history of conversations from Codex, Claude Code, DeepSeek Harness, Hermes, OpenClaw, OpenCode, Gemini CLI and Kimi CLI. You can also import a ChatGPT export once.

## Get started

1. On your Mac, open **Connectors → Agent** and check which sessions PersonOS can find.
2. Enable sync for the agents you choose. PersonOS checks every five minutes by default while running. Codex and Claude Code plugins can also signal the end of a turn without sending its contents.
3. For ChatGPT, press **⌘I**, select **ChatGPT** and choose the unzipped export folder.

Hermes reads `~/.hermes/state.db`. OpenCode reads `~/.local/share/opencode/opencode.db` (SQLite v1 and v2). Choose each source separately. The reader excludes child sessions and synthetic OpenCode text. Custom database locations and older OpenCode JSON directories are outside this scope.

Gemini CLI follows `~/.gemini/tmp/<project>/chats/session-*.json` and `.jsonl`. Kimi CLI follows `<workspace>/<session>/wire.jsonl` and `<workspace>/<session>/agents/main/wire.jsonl` under `~/.kimi/sessions` and `~/.kimi-code/sessions`. Keep these transcripts in place. Only the main agent is included. Neither connector needs a model, API key or manual export.

## What gets saved

PersonOS saves visible conversation text with speaker roles and timestamps. The reader skips tool results and internal reasoning. Disconnect an agent to stop further sync. Saved conversations remain in your library. Sharing excerpts requires separate approval.

[Session sources](mac/AgentSources.swift) · [Reader notes](reader/README.md) · [Agent access](../agent-access/README.md)

## 中文指南

### 开始同步

在 Mac 上打开「连接器 → Agent」，选择要保存会话的应用，开启正文同步。PersonOS 运行时默认每 5 分钟检查一次。Codex 和 Claude Code 还可安装插件，在一轮对话结束时通知 PersonOS。通知本身不发送正文。

使用 ChatGPT 导出文件时，按 **⌘I** 选择 ChatGPT，再选解压后的目录。这是一次性导入。

Hermes 和 OpenCode 可分别开启，仅读取默认路径 `~/.hermes/state.db` 与 `~/.local/share/opencode/opencode.db`。OpenCode 支持 SQLite v1 和 v2，跳过子会话和合成文本。自定义路径和旧版 JSON 目录暂不支持。

Gemini CLI 读取 `~/.gemini/tmp/<项目>/chats/` 下名称以 `session-` 开头的 JSON 和 JSONL 会话。Kimi CLI 读取 `~/.kimi/sessions` 和 `~/.kimi-code/sessions` 中工作区下的主会话，支持 `<工作区>/<会话>/wire.jsonl` 和 `<工作区>/<会话>/agents/main/wire.jsonl`。请将会话保留在原目录。两个来源均可独立开启，无需模型、API 密钥或手动导出。

### 保存与停止

记录保留可见发言、角色和时间，跳过工具结果及内部推理。断开后停止同步，已存会话保留在本机。向其他应用分享摘录需要[单独授权](../agent-access/README.md)。

[返回采集器目录](../../README.zh-CN.md)
