<p align="center">
  <img width="100%" src="docs/images/hub.svg" alt="PersonOS Hub · 公开采集器目录">
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp;
  <a href="https://github.com/2049lab/PersonOS">PersonOS</a> &nbsp;·&nbsp;
  <a href="index.json">采集目录</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md">贡献指南</a>
</p>

## 选择采集器

在 PersonOS 的「连接器」里选择来源和保存范围。单次导入文件请在 Mac 上按 <kbd>⌘</kbd> <kbd>I</kbd>。

<table>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/agent-sessions/README.md#中文指南"><img src="docs/images/agent-sessions.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Agent 会话</strong></a></p>
      <p>同步 Codex、Claude Code 等本机会话，也可以导入 ChatGPT 记录。
      <br><sub>Mac · 默认每 5 分钟同步</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/browser/README.md#中文指南"><img src="docs/images/browser.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>浏览器剪藏</strong></a></p>
      <p>在 Chrome 和 Dia 保存网页、选区和截图，按站点开启对话自动保存。
      <br><sub>浏览器 · 手动或自动</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/local-folder/README.md#中文指南"><img src="docs/images/local-folder.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>本地文件夹</strong></a></p>
      <p>跟踪选定文件夹里的变化，保存新增或修改的文档、图片和代码。
      <br><sub>Mac · 持续监听和定时补扫</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/file-import/README.md#中文指南"><img src="docs/images/file-import.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>文件导入</strong></a></p>
      <p>导入邮件、备忘录或日历，先预览新增、更新和重复的记录。
      <br><sub>Mac · 单次导入</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="connectors/apple-health/README.md#中文指南"><img src="docs/images/apple-health.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>Apple 健康</strong></a></p>
      <p>在 iPhone 上选择允许读取的健康数据，开启同步后传到已配对的 Mac。
      <br><sub>iPhone · 前台定时同步</sub></p>
    </td>
    <td width="50%" valign="top">
      <p><a href="connectors/weflow/README.md#中文指南"><img src="docs/images/weflow.svg" width="32" height="32" align="absmiddle" alt="">&nbsp; <strong>WeFlow</strong></a></p>
      <p>同步选定的微信会话，也可以导入 WeFlow 导出的聊天记录。
      <br><sub>Mac · 定时同步或单次导入</sub></p>
    </td>
  </tr>
</table>

采集会话和向外部应用分享摘录需要分别授权。[了解 Agent 访问与审批](connectors/agent-access/README.md)

## 贡献采集器

参考[文件导入清单](connectors/file-import/connector.json)，说明什么事件会触发采集、保存哪些记录，以及用户如何停止。用虚构数据验证重试和撤销。

[开发指南](CONTRIBUTING.md) · [清单规范](docs/format.md) · [自动检查](https://github.com/2049lab/personos-hub/actions/workflows/checks.yml)

---

[MIT 许可](LICENSE) · [第三方声明](docs/credits.md) · [旧版云账号](connectors/cloud-apps/README.md)
