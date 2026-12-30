# Chrome extension privacy policy

[简体中文](#personos-浏览器扩展隐私政策)

PersonOS · Chrome extension 0.5.2–0.5.3 · Updated December 30, 2026

This policy covers only the official PersonOS Chrome extension, its local connector and optional clip sync. It excludes other PersonOS modules and third-party modifications.

Chrome Native Messaging connects the extension to the authorized connector on this Mac. Clips are saved locally first. No PersonOS sign-in or paired device is required. This version does not read Chrome browsing history or log ordinary site visits.

### Previews and manual clips

Clicking the toolbar icon opens a preview of the authorized page. The side panel may refresh the preview when tabs change or a page loads. It may read the full article even when saving a selection. Manual clips require confirmation.

- Clips may include the title, text, author, publication date, images, links, notes, tags and source URL. The extension removes fragments and most query parameters. Paths and content IDs may remain.
- Selections include brief surrounding text to locate the passage. Screenshots capture the visible tab area. Check for sensitive information before saving.
- Video clips may include playback position and current captions. The extension does not download media streams. Conversation clips may include loaded messages, roles and order.

Previews may request images over HTTPS before saving. Image hosts see the image URL and source IP address. Requests omit credentials and the referring page and reject redirects. Manual clips try to save images offline by default. The extension requests temporary site access as needed and attempts to release unused permissions afterward. Disabling offline images under More → Save images offline (更多 → 离线保存图片) does not stop preview requests.

### Automatic saving

Both features are off by default. Authorize or disable each separately under More → Automatic saving (更多 → 自动保存设置).

- <strong>Conversations.</strong> Approve ChatGPT, Claude or Gemini individually. The extension monitors the active conversation for changes. When updates stop, it checks the saved version and attempts to save the title, URL and loaded messages. Unloaded messages may be missing.
- <strong>New bookmarks.</strong> Only the title and cleaned URL of each new web bookmark are saved. The extension does not scan existing bookmarks or open bookmarked pages.

### Local storage and access

Chrome stores settings and a log of the last 40 save attempts locally until changed, overwritten or removed with the extension. The log contains time, type, outcome and applicable chat service, excluding titles, URLs and content. Deduplication hashes and IDs clear on restart. If a local save fails, the extension does not persist the content for retry.

The connector logs access. The authorized side panel can search up to 50 recent browser clips, retrieve details and open originals. Upgrades preserve older records, including previously saved visits that the panel may still retrieve. Authorized apps and devices can access records under library permissions. The app lock protects only the interface. Programs with file access may still read the library.

### Optional personal host sync

PersonOS Node sends eligible manual clips in the background only after separate host pairing, permission to receive clips and activation of clip sync. Only new manual clips are included by default. Earlier clips are optional. Local saving continues offline and Node retries when the connection returns.

Sync may include titles, URLs, content, notes, tags and archived attachments from Chrome and Dia clips in the same library. Automatically saved conversations and new bookmarks are excluded. Disable sync on the sending Mac or revoke permission on the host. Read access is managed separately.

### Permissions and deletion

Revoke permissions in Chrome or pause connector access on the Mac under Authorization → Access permissions → Browser extension (授权 → 访问权限 → 浏览器插件). Previews remain available while paused. Removing the extension clears its local storage. Disabling or uninstalling it leaves library records in place until deleted on the Mac under Record actions → Delete (记录操作 → 删除).

Local deletion or disabling sync cannot recall shared or exported copies. Delete copies separately on each current or previously paired host. Backups, other devices and older attachments may need separate cleanup.

### Limited Use and contact

The extension complies with the Limited Use requirements of the [Chrome Web Store User Data Policy](https://developer.chrome.com/docs/webstore/program-policies/policies). Chrome user data is used only for clipping, retrieval and authorized sync. It is never sold, used for advertising, credit assessment or lending decisions, or provided to developers for human review.

For general questions, use [PersonOS Hub Issues](https://github.com/2049lab/personos-hub/issues). For privacy or security concerns, follow the [private reporting guidance](https://github.com/2049lab/personos-hub/security/policy). Keep clips, screenshots, credentials and logs private.

## PersonOS 浏览器扩展隐私政策

[English](#chrome-extension-privacy-policy)

PersonOS · Chrome 扩展 0.5.2–0.5.3 · 2026 年 12 月 30 日更新

本政策仅涵盖 PersonOS 官方 Chrome 扩展、本机连接器及可选剪藏同步，不适用于其他模块或第三方修改版。

扩展通过 Chrome 原生消息调用已授权的 Mac 本机连接器。剪藏先存入本机资料库，无需登录 PersonOS 或配对设备。本版不读取 Chrome 浏览历史，不记录日常网站访问。

### 预览与手动剪藏

点击工具栏图标预览获准网页。切换标签页或加载完成时可刷新预览。仅剪藏选文时也可能预读全文。手动剪藏经确认才入库。

- 剪藏可含标题、正文、作者、发布日期、图片、链接、批注、标签及网址。网址去除片段和多数查询参数，可能保留路径及内容标识。
- 选文附少量上下文供定位。截图包含当前标签页可见内容，请先检查敏感信息。
- 视频页可保存播放位置和当前字幕，不下载音视频流。对话页可保存已加载的消息、角色和顺序。

保存前预览可能通过 HTTPS 请求图片。图片站点可见图片地址和来源 IP。图片请求不带登录凭据或来源页，且拒绝重定向。手动剪藏默认尝试离线存图，按需申请站点临时权限，用后尝试撤销不再需要的权限。关闭「更多 → 离线保存图片」不影响预览请求。

### 自动保存

默认关闭，在「更多 → 自动保存设置」分别授权或停用。

- <strong>对话。</strong>逐站授权 ChatGPT、Claude 或 Gemini。扩展监测当前对话，更新停止后比对已有版本，尝试保存标题、网址及已加载消息。未加载消息可能缺失。
- <strong>新增书签。</strong>仅保存新建网页书签的标题和清理后的网址，不扫描已有书签或打开网页。

### 本机存储与访问

Chrome 本地保存设置和最近 40 次保存日志，直至更改、覆盖或卸载。日志含时间、类型、结果及相关对话服务名，不含标题、网址或正文。重启浏览器清除去重摘要和标识。本机写入失败不留存原文待重试。

连接器记录访问操作。侧栏经授权可搜索最近最多 50 条剪藏，查看详情、打开原件。升级保留旧记录，侧栏仍可能读回早期访问记录。获准应用和设备按资料库权限访问。应用锁仅保护界面，有文件权限的程序仍可读取资料。

### 可选的个人主机同步

另行配对主机、授权接收并启用同步后，PersonOS Node 才在后台发送符合条件的手动剪藏。默认仅发送启用后的新剪藏，历史剪藏可选。断线时仍可在本机保存，重连后自动重试。

同一资料库的 Chrome 和 Dia 剪藏可同步标题、网址、内容、批注、标签及归档附件。自动保存的对话和新增书签不随剪藏转发。可在发送端停用或主机端撤权，读取权限独立管理。

### 权限与删除

可在 Chrome 撤销权限。在 Mac「授权 → 访问权限 → 浏览器插件」暂停读写后，仍可预览获准网页。卸载清除扩展本地存储。停用或卸载均保留入库记录，直至在 Mac 选择「记录操作 → 删除」。

本机删除或停用同步无法撤回分享或导出的副本。当前及旧主机副本须分别删除。备份、其他设备副本及历史附件可能需另行清理。

### 有限使用与联系

扩展遵循 [Chrome Web Store 用户数据政策](https://developer.chrome.com/docs/webstore/program-policies/policies)的有限使用要求。Chrome 用户数据仅用于上述剪藏、查阅及授权同步，不出售，不用于广告、信用评估或贷款决策，不交由开发者人工阅读。

一般问题请访问 [PersonOS Hub](https://github.com/2049lab/personos-hub/issues)。隐私或安全问题请按[私下报告指引](https://github.com/2049lab/personos-hub/security/policy)反馈，勿公开剪藏、截图、凭据或日志。
