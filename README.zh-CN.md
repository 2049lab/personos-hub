# PersonOS Hub

[English](README.md) · [机器可读目录](index.json) · [清单规范](docs/format.md) · [贡献指南](CONTRIBUTING.md)

这里维护 [PersonOS](https://github.com/2049lab/PersonOS) 的公开连接器。主程序负责授权、调度、存储和撤销，每个构建固定使用一个经过审核的 Hub 版本。

## 采集器

采集由事件触发、按计划执行或在授权期间持续监听。导入文件和主动剪藏属于用户触发的事件。

| 想做什么 | 从哪里开始 |
| --- | --- |
| 同步 Codex、Claude Code、DeepSeek Harness、Hermes、OpenClaw 会话，或导入 ChatGPT 导出文件 | [Agent 会话](connectors/agent-sessions/reader) |
| 在 Chrome、Dia 剪藏页面、选区和截图，按站点选择是否自动保存对话 | [浏览器扩展](connectors/browser) |
| 持续读取选定目录，或一次性导入邮件、日历、通讯录等文件 | [本地目录](connectors/local-folder) · [文件导入](connectors/file-import) |
| 在 iPhone 上增量读取已授权的健康数据 | [Apple 健康](connectors/apple-health) |
| 通过本机 WeFlow 同步，或导入微信记录 | [WeFlow](connectors/weflow) |

## 配套组件

[Agent 访问](connectors/agent-access)负责通知和申请读取已批准的摘录。[历史云应用](connectors/cloud-apps)与 [Sayver](connectors/sayver) 保留旧账号兼容代码和测试。它们单独列在 `support`，不计入采集器数量。云应用中只保留 Gmail 和 Google 日历作为下一步评估对象。

在 PersonOS 的「连接器」里选择来源并确认范围。采集会话和向 Agent 提供摘录分别授权。目录列出源码包，具体可用项取决于应用版本和配置。Sayver 的示例地址仅用于离线测试。

新增连接器时，在 `connectors/<id>/` 放入实现、测试和 `connector.json`，执行以下命令，再提交 Pull Request。需要 Python 3.11 及以上和 Node.js 22 及以上。

```sh
python3 -IB scripts/catalog.py --write
python3 -IB scripts/checks.py
```

清单只描述能力和权限。把包加入目录不会自动加载代码或授予权限。私有仓可以独立维护自己的索引，使用同一套工具校验。
