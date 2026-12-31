# TRAE IDE

Keep new TRAE IDE exchanges in PersonOS. Each completed pair includes your submitted prompt, the visible reply and the local time of receipt. No transcript export, model key or network call is required. Earlier conversations are not backfilled.

1. Install **TRAE IDE** in PersonOS Hub on Mac 0.2.0 (22). **Connect** separately to approve user-level [hooks](https://docs.trae.cn/ide_hook-configuration-reference) for all local workspaces. Installing the package alone does not register hooks.
2. Review and enable the hooks in TRAE IDE if prompted. Restart the editor if the configuration has not reloaded. The receiver listens for `UserPromptSubmit` and `Stop`, even while PersonOS is closed. While running, PersonOS reads the queue about once a minute.
3. Stop collection or uninstall in **Installed** to remove the managed hooks. Other hook entries remain. Verify the entries were removed before changing profiles. Saved records and completed queue files remain. Delete the local queue after disconnecting if you no longer need that copy.

This supports TRAE IDE China. A Stop event pairs with the latest prompt for that session. A new prompt replaces an unanswered one. Subsequent Stop retries do not create extra turns. The receiver ignores attachment fields, tool events and structured thinking. Anything visibly pasted into the prompt or answer may be saved. The account label `local` refers to this Mac profile. It cannot distinguish separate logins to the editor.

The [installer](../../shared/agenthooks/setup_hook.py) merges commands into `~/.trae-cn/hooks.json` and copies a [standalone receiver](../../shared/agenthooks/receive.py) into `~/.trae-cn/personos-hook-v1/`. It refuses malformed or conflicting configurations. The managed queue is under `~/Library/Application Support/PersonOS Agent Events/trae/.personos-trae-v1/`. It holds plaintext local files with owner-only access, up to 512 completed exchanges or 6 MiB and up to 64 pending prompts or 4 MiB. Oversized messages (over 192 KiB each) are skipped. Long pauses, disabled hooks and incomplete exchanges can leave gaps. Stable turn identifiers allow safe replay.

### Optional manual setup for one project

This is a separate authorization for clients that support selecting a prepared directory. Remove any managed registration first. Do not enable both methods. Run from the repository or unpacked connector ZIP with a persistent Python 3.11+ interpreter. Use a new local directory outside synced folders. Select that directory in PersonOS. With `--project` only events declaring exactly this project as their single workspace root qualify.

```sh
events="$HOME/PersonOS-trae"
mkdir -m 700 "$events"
python3.11 -ISB shared/agenthooks/setup_hook.py install trae "$events" --project "$HOME/path/to/project"
```

To stop manual capture, disconnect in PersonOS and run the command below with the same folder. Removing the connector alone does not remove a manually installed receiver.

```sh
python3.11 -ISB shared/agenthooks/setup_hook.py uninstall trae "$HOME/PersonOS-trae"
```

Python workers run with your user permissions. Review the [manifest](connector.json), [entry point](collect.py), [scope](../../shared/agenthooks/directory_scope.py) and [reader](../../shared/agenthooks/queue_reader.py).

## 中文指南

自动保存 TRAE IDE 的新增问答。每轮记录包含提交的问题、可见回复和本机接收时间。无需导出、模型密钥或网络调用，不补录过去的对话。

1. 在 Mac 版 PersonOS 0.2.0（22）的插件市场安装 **TRAE IDE**，另点「连接」授权为本机当前用户的所有工作区添加 [Hook](https://docs.trae.cn/ide_hook-configuration-reference)。只安装插件不会修改编辑器。
2. 如有提示，请在 TRAE IDE 检查并启用 Hook。配置未刷新时可重启编辑器。接收器监听 `UserPromptSubmit` 和 `Stop`，PersonOS 退出后仍会记录。PersonOS 运行期间约每分钟读取一次队列。
3. 在「已安装」中停止采集或卸载插件，即可移除由客户端管理的 Hook，保留其他配置。切换账号前请确认已移除。已入库记录和已完成的队列文件会保留，不再需要本地副本时可在断开后删除队列。

仅适用于 TRAE IDE 国内版。Stop 事件与同一会话最近的提问配对。新提问会覆盖未答复的提问，重复触发 Stop 不会新增记录。 接收器不保存附件字段、工具事件和结构化推理。直接粘贴到问题或回复里的敏感信息仍可能被保存。账号标为 `local`，对应本机用户，不能区分同一编辑器内的不同登录账号。

[安装脚本](../../shared/agenthooks/setup_hook.py)向 `~/.trae-cn/hooks.json` 合并命令，把[独立接收器](../../shared/agenthooks/receive.py)复制到 `~/.trae-cn/personos-hook-v1/`。原配置格式有误或已存在冲突配置时拒绝写入。客户端管理的队列位于 `~/Library/Application Support/PersonOS Agent Events/trae/.personos-trae-v1/`，仅当前用户可读写，内容在本机明文保存。最多保留 512 轮或 6 MiB 已完成问答，以及 64 条或 4 MiB 待回复问题。跳过单条超过 192 KiB 的消息。长期暂停、未启用 Hook 或问答不完整都可能造成遗漏。按回合标识去重。

### 可选的单项目手动安装

手动授权独立于客户端代管，适用于支持选择已配置目录的客户端。请先移除客户端代管的 Hook，再使用上方命令，避免重复安装。请在源码仓库或解压的插件 ZIP 中使用长期可用的 Python 3.11+，将项目路径替换成真实的绝对路径。用新建的非云同步本地目录作为队列，并在 PersonOS 选择同一目录。`--project` 限制为该项目独占的单根工作区。停用时先断开连接，再使用同一目录执行上方卸载命令。仅移除插件不会移除手动安装的接收器。

Python 采集器以当前用户权限运行。安装前可检查[清单](connector.json)、[入口](collect.py)、[范围检查](../../shared/agenthooks/directory_scope.py)和[读取器](../../shared/agenthooks/queue_reader.py)。
