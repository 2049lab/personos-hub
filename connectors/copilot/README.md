# GitHub Copilot

PersonOS checks one local Copilot folder for visible prompt and reply pairs about once a minute while running. No GitHub token, model request, hook or export is needed. This connector sees local conversations only.

1. Install **GitHub Copilot** in PersonOS Hub on Mac 0.2.0 (22) and choose **Connect**. Choose a detected session folder and confirm access. To choose another folder, use **⇧⌘G** in the folder picker.
2. Select [Copilot CLI session state](https://docs.github.com/en/copilot/how-tos/copilot-cli/cli-best-practices) at `~/.copilot/session-state`, or the corresponding folder in a custom Copilot home. This includes sessions created in VS Code when they use the same CLI store.
3. Alternatively, select a single VS Code workspace's `chatSessions` directory under `~/Library/Application Support/Code/User/workspaceStorage/<workspace-id>/`. The selected folder replaces the prior selection. Only saved requests explicitly attributed to the GitHub Copilot extension are eligible. Remote-only sessions and unrecognized editor formats are outside this scope.

The [reader](copilot_reader.py) recognizes CLI `<session-uuid>/events.jsonl` and VS Code `<session-uuid>.json` or `.jsonl`. It pairs displayed prompts with visible text, skipping tool events, structured reasoning, attachments, marked subagent output and attributed multiplayer prompts. It does not infer your GitHub login. Use a personal profile. The account label is `local`. Content can still include secrets pasted into chat.

The reader checks up to 128 recently modified files (32 MiB each, 64 MiB total). Each snapshot publishes at most 512 recent pairs or 7 MiB. Individual messages over 192 KiB are skipped. Identifiers derive from the session and request so replay is stable. Format changes, very active periods or long pauses may leave gaps. Malformed or changing inputs fail the run for a later retry. Disabling collection in **Installed** stops reads without deleting previous records.

Review the [manifest](connector.json), [entry point](collect.py), [directory checks](../../shared/agenthooks/directory_scope.py), [GitHub event types](https://github.com/github/copilot-sdk/blob/main/nodejs/src/generated/session-events.ts) and [VS Code journal format](https://github.com/microsoft/vscode/blob/main/src/vs/workbench/contrib/chat/common/model/objectMutationLog.ts). Python workers run with your user permissions.

## 中文指南

PersonOS 运行期间约每分钟检查一次所选本地 Copilot 目录，读取提问与回复。无需 GitHub 令牌、模型调用、Hook 或手动导出。

1. 在 Mac 版 PersonOS 0.2.0（22）的插件市场安装 **GitHub Copilot**，点击「连接」，核对检测出的会话目录并确认授权。也可在目录选择器按 **⇧⌘G** 输入其他路径。
2. 选择 [Copilot CLI 会话目录](https://docs.github.com/en/copilot/how-tos/copilot-cli/cli-best-practices) `~/.copilot/session-state`，自定义主目录时选择其下的同名目录。VS Code 写入同一 CLI 目录的会话也在范围内。
3. 也可选择某个 VS Code 工作区的 `~/Library/Application Support/Code/User/workspaceStorage/<工作区标识>/chatSessions`。新选择会替换原目录。只读取明确标有 GitHub Copilot 扩展身份的请求，不覆盖纯云端对话和无法识别的编辑器格式。

[读取器](copilot_reader.py)处理 CLI 的 `<会话 UUID>/events.jsonl` 以及 VS Code 的 `<会话 UUID>.json` 或 `.jsonl`。只保存可见问答，排除工具事件、结构化推理、附件、已标记的子代理和带协作者身份的多人提问。账号标为 `local`，不推断 GitHub 登录身份。请使用独立个人配置，粘贴到聊天中的敏感内容也可能入库。

每次检查最近修改的最多 128 个文件，单文件不超过 32 MiB，总计 64 MiB。每批最多发布近期 512 轮或 7 MiB，跳过单条超过 192 KiB 的消息。按会话和请求标识去重。格式变化、短期大量对话或长期暂停可能造成遗漏。遇到损坏或正在变化的文件时本轮失败，稍后重试。在「已安装」停用即停止读取，已有记录保留。

Python 采集器以当前用户权限运行。安装前可检查[清单](connector.json)、[入口](collect.py)和[目录检查](../../shared/agenthooks/directory_scope.py)。
