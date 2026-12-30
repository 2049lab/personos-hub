[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Browser clips

Save an article, selection, screenshot or supported conversation to PersonOS on this Mac. The extension uses native messaging to talk to the local app.

## Get started

1. Open PersonOS from Applications. In **Connectors → Browser clips**, prepare the extension and copy its folder path.
2. Open the extensions manager in Chrome or Dia. Enable developer mode, choose **Load unpacked** and press **⇧⌘G** to paste the path.
3. Pin PersonOS and open it on a regular webpage. Open the More menu to check the local connection before saving a clip.

## What gets saved

A manual page clip preserves Markdown, links, headings, code, captions and available publication details. The preview may request HTTPS images from their source sites. For an offline copy, the extension can request temporary access to those sites when you save. You can turn off offline images in More. Inline images stay with the article. Missing images remain links in saved clips.

Automatic bookmark capture and conversation capture require separate opt-ins. Select sites individually. Pause browser access in PersonOS to stop further captures.

## WeRead page turns

Enable **微信读书 · 记录翻页** under **More → Automatic saving** and grant access to `https://weread.qq.com/*`. In the web reader’s paginated view, use the page controls or navigation keys. A visible chapter or page change followed by 15 seconds of uninterrupted foreground focus saves the book title, public book link and local date once per book per day. **按章记录，保存章节名** adds the visible heading and groups entries by book and chapter name per day. Existing title-only grants stay title-only.

The extension reads the toolbar title, chapter heading and which page slots are visible. A title alone, an idle tab, or a key press without a visible change never qualifies. A sample gap over 2.5 seconds resets the timer. A turn records an observed interaction, with no estimate of completion or time spent reading. Only the canonical book link is retained. Text, notes, chapter URLs and login data are excluded. The independent site-visit setting records domains.

## Optional site visits

In **More → Automatic saving → Site visits**, enter up to 20 exact hostnames, then turn on visit recording and approve the requested sites. The initial list is empty and recording is off. The WeRead shortcut only fills in `weread.qq.com`. Site visits save only the hostname and UTC minute to PersonOS, at most one entry per site per minute. The library's existing access and sync settings apply.

The optional [webRequest permission](https://developer.chrome.com/docs/extensions/reference/api/webRequest) checks new, successful top-level HTTPS GET navigations in active, non-private tabs. This feature never queries browser history, contacts a site itself, or stores titles, paths, query strings, fragments or page content. It skips POSTs, common sensitive paths and file links. A visit cannot establish time spent reading, progress or notes. In-page navigation may not make a new request.

Switch it off before changing sites. This clears the list and releases unused grants. Revoking access in the browser stops recording, and previously saved entries stay in PersonOS. Unsupported browsers and paused or unavailable bridges do not queue visits for later capture.

## Build from source

Run `/bin/bash prepare-browser.sh /absolute/path/to/Browser` here with Node.js and npm. Choose a destination outside the checkout. The script installs locked dependencies in a temporary directory and stages the unpacked extension with its local scripts and license notices. The first build may need network access to the npm registry. With a populated cache, set `npm_config_offline=true` to require an offline build.

[Extension manifest](manifest.json) · [Native messaging client](native.mjs) · [Browser tests](tests/browser.mjs)

## 中文指南

[返回采集器目录](../../README.zh-CN.md)

Chrome Manifest V3 扩展。工具栏图标打开侧栏，在不支持侧栏的浏览器上尝试打开独立小窗。网页内容只通过 Native Messaging 发送给这台 Mac 的 PersonOS。无需登录。网页正文提取和 Markdown 排版使用随扩展打包的 Defuddle 和 markdown-it。

## 安装

1. 将 PersonOS 拖到「应用程序」并从那里打开。在「连接器」找到浏览器剪藏，点击「准备扩展」。应用会为 Chrome 和 Dia 注册本机连接器，不会自动加载扩展或更改浏览器设置。请勿直接从 DMG 注册。
2. 点击「复制路径」。在 Chrome 或 Dia 的扩展管理页打开开发者模式，选择「加载已解压的扩展程序」。按 ⇧⌘G，粘贴路径，按回车并选择该目录。将 PersonOS 固定到工具栏。
3. 打开普通网页，点击 PersonOS。展开「更多」可查看本机连接状态。更新应用后，在扩展管理页重新加载 PersonOS。若提示「未连接」，检查本机连接器的注册和可执行路径。若为「已暂停」，检查 Mac 应用里的浏览器访问开关。

应用优先使用随包的 `Contents/Resources/Browser`，也支持旧安装脚本复制的 `~/Library/Application Support/PersonOS/Browser`。本机连接器名为 `com.personos.local`，只允许 `chrome-extension://fmiijgjgdlcnhfclofbhpmamhhjegbdn/`。应用会保留匹配的注册文件。若连接器路径或权限有冲突，准备会停止，不覆盖原文件。请检查是否保留了另一份 PersonOS，优先在原安装位置更新。

## 操作

- **网页与对话** 点击扩展图标后直接阅读图文，点底部「剪藏」或按 ⌘ Return 保存。需要补充内容时，点「批注」或「标签」，按 Esc 收起编辑区并保留输入。ChatGPT、Claude 和 Gemini 的可识别会话页会按消息显示。只读当前页面已经加载的文本，长对话中网页未渲染的内容可能缺失。识别失败时提供普通网页预览，自动模式会跳过。对话按页面提供的消息边界交给本机 AgentsView 读取器，保留我和助手的角色与顺序。剪藏时间只表示保存网页的时间。检测到疑似密钥或系统包装时拒绝本次对话保存，避免静默丢失发言。旧版扩展需在扩展管理页重新加载。
- **选区与截图** 默认保存全文。选中文字后打开或刷新侧栏，勾选「仅保存选中内容」，可编辑批注和标签。保存时保留引文和前后文定位信息，浏览器支持时在当前页高亮，刷新后不自动重画。「更多 → 截取可见区域」只截当前网页的可见区域，先预览再保存。请检查屏幕中的敏感内容。
- **视频网页** 普通剪藏会保留可读正文。预览时若能识别已播放的可见视频，自动附上时间点和正在显示的字幕。刷新可更新进度。补充批注和标签后点「剪藏」，即可在历史中按「视频此刻」筛选，或搜索时间点和字幕。保留网页标题与清理后的链接，标准 YouTube 观看页会在正文附上带时间点的分享链接。
- **自动保存对话** 默认关闭。在「更多 → 自动保存设置」里按站点分别授权，刷新此前已打开的对话页。当前页安静约 2.4 秒后，若已加载的问答以用户提问开始、AI 回答结束，且页面没有可识别的生成中标记，扩展会再次确认内容稳定后再尝试写入。同一网址的自动记录按 ID 更新，手动剪藏仍独立保留当前预览。关闭后停止自动写入，既有记录继续保存在本机。
- **新增书签** 单独授权后，仅在浏览器新增书签时保存标题和网址。不会扫描存量书签，也不会后台打开网页。有正文需求时请在源页面手动剪藏。
- **历史与日志** 搜索最近最多 50 条剪藏的标题、正文摘要、来源、批注和标签。筛选后可查看详情，较长正文及截图请在 Mac 应用中查看。「更多 → 保存日志」只保留最近 40 次操作的时间、类型、AI 来源和结果。连接器未成功确认的记录显示失败，不在浏览器持久缓存待发送原文。

## 微信读书

在「更多 → 自动保存设置」开启「微信读书 · 记录翻页」，授权访问 `https://weread.qq.com/*`。打开网页版的横向翻页模式，用左右方向键、Page Up / Page Down 或页面翻页按钮切换。检测到页或章的变化后，当前章节在前台连续停留 15 秒，记录当天日期、书名和书籍链接。切到后台会重新计时。

- 默认每天每本书一条。开启「按章记录，保存章节名」后，每天按书和可见章名去重。关闭微信读书开关后，再开启时恢复为按书记录。
- 可以在设置里查看识别状态。若提示未识别到章节，请打开正文并切换到横向翻页模式。
- 条目示例为「2026-08-21 · 《纸船与远岸》 · 前台翻页 · 第 1 章」。只保留书籍链接，去掉章节路径、查询参数和锚点。读取范围为工具栏书名、可见章名和页面容器的显示状态。网站访问记录独立开启。

## 网站访问

默认关闭，允许记录的域名为空。在「更多 → 自动保存设置 → 网站访问」输入 1 至 20 个完整域名，每行一个。只匹配填写的域名，子域名需单独填写。打开「记录这些站点的新访问」并在浏览器中授权。记录出现在「剪藏历史 → 网站访问」，来源为「浏览器访问」，遵循 PersonOS 原件库现有授权和同步设置。

- 仅保存主机名和 UTC 分钟。同一域名同一分钟内的多次访问共用一条记录。不会补录已有历史，不保存页面标题、正文、路径、查询参数或片段。扩展只把记录送到本机桥接程序，不主动加载网站。
- 只记录授权之后，普通窗口前台标签页成功加载的顶层 HTTPS GET。跳过隐私窗口、表单 POST、可识别的登录与支付等敏感路径、常见文件路径、已观察到的重定向和子框架。访问记录可能不完整，不能推算停留时长。
- 「＋ 填入微信读书域名」只填入 `weread.qq.com`。需另行开启网站访问，不会开启翻页记录。单页应用内的翻页和切换可能没有新的顶层请求。
- 关闭后清空名单，释放未被其他功能使用的站点权限。需更换站点时，先关闭再重新填写并授权。浏览器撤销所需权限后停止记录，已有剪藏保留。应用暂停、未连接或浏览器不支持所需能力时，不会缓存访问地址等待补传。

## 文章与图片

手动剪藏普通网页时，侧栏按文章结构预览。保留标题、来源、可识别的作者与发布时间、摘要、图片位置、标题层级、链接、列表、引用、表格和代码。发布时间和剪藏时间分开，原页缺失的字段留空。点图片可放大。选区、截图和自动对话不走文章处理。

预览会按原文顺序显示内嵌图片，并向原图站点匿名请求 HTTPS 图片。站点不支持跨域显示时，预览保留图片链接。可在「更多」中关闭默认开启的「离线保存图片」。手动保存时若启用此项，扩展仅向文章图片所在的 HTTPS 站点请求临时访问，不发送登录凭据或来源页，不跟随重定向。拒绝授权、图片不可读或超出容量时保留可用链接，并提示离线数量。内嵌图片随文章保存，超限会提示。Mac 和历史详情优先读取本地图片。旧的纯文本剪藏保留原样。

正文使用 Markdown，图片数据放在可导出的 Markdown 附件，搜索和普通授权读取不包含图片字节。阅读器不执行网页脚本。更新应用后需在扩展管理中重新加载扩展。

## 权限与限制

- 常驻权限为 activeTab、scripting、nativeMessaging、storage、sidePanel。没有常驻全站访问、浏览历史、Cookie 或剪贴板权限。自动会话和微信读书分别申请对应站点的访问权。新增书签开关使用浏览器提供的 bookmarks 权限，仅监听新增事件。网站访问开关另行申请 webRequest 和指定站点权限，用于核验请求方法和前台标签页。扩展不申请 history 权限，不读取请求头、请求体或响应内容。
- 不读取用户账户、登录凭据、私有 API 或网页表单值。网址去除片段和大部分查询参数，只保留部分常见内容标识，因此部分网页链接可能需要重新定位。浏览器系统页、隐私窗口和受限页面不支持剪藏。
- 视频进度仅读取当前标签页主文档中已加载、位于可见区域的 HTML5 视频。优先选取正在播放的视频，其次按可见面积选择。不跨入内嵌网页，不读取媒体流地址，不下载音视频或截取画面。只读取播放器当前显示的标准字幕轨，未开启字幕、画面内嵌字幕或网站自行绘制字幕时仅记录时间点。
- 浏览器重启或扩展更新后，仅在本机已保存开启状态且浏览器仍授予对应权限时恢复自动监听。自动保存对话更新前按 ID 向本机回读原记录。只有新内容在完整消息边界内包含原文，才允许扩展已有记录。虚拟滚动导致历史缺页、修改旧消息、切换分支或原文达到连接器的 780,000 字节回读上限时，保留原记录并在保存日志中提示手动另存。
- 自动保存对话依赖网页已渲染的文字和可见状态。首次保存前无法核验页面是否包含所有历史。若网站改版、缺少生成标记或用户中止回答，无法保证首次捕获的答复完整。不会在后台抓取历史对话或下载对话图片。
- 单次消息按序列化后小于 12 MB 控制。内容过大时可改选部分文字。所有发送的数据仍受 PersonOS 的浏览器访问开关控制。

## 测试

从本目录执行 `/bin/bash prepare-browser.sh /绝对路径/Browser`，目标目录应在 Hub 仓库之外。脚本使用临时目录和锁文件安装 npm 依赖，将扩展、离线脚本与许可证复制到目标目录。首次构建可能需要访问 npm 仓库，已有完整缓存时可设置 `npm_config_offline=true`。Mac 构建和下方两项浏览器测试都会自动执行此步骤。

在 PersonOS 主仓根目录运行本机注册测试。它使用临时目录模拟安装位置及两个浏览器，检查随包目录优先、旧版回退、来源限制和已有连接器冲突。

```sh
testdir=$(mktemp -d)
xcrun swiftc -parse-as-library Mac/App/BrowserExtension.swift Tests/BrowserExtensionCheck.swift -o "$testdir/check"
"$testdir/check"
rm "$testdir/check" && rmdir "$testdir"
```

运行单元测试需要 Node.js 22 或更新版本。浏览器测试另需本机 Playwright Core 和 Chrome for Testing。在本目录运行以下命令。

```sh
node --test tests/core.test.mjs
export PLAYWRIGHT_CORE=/absolute/path/to/node_modules/playwright-core
export CHROME_TEST_BIN="/absolute/path/to/Google Chrome for Testing"
node tests/article.mjs
node tests/browser.mjs
export PERSONOS_TEST_BRIDGE=/absolute/path/to/PersonOS/.build/PersonOS.app/Contents/Helpers/PersonOSBridge
node tests/browser.mjs
python3 tests/startup.py "$PERSONOS_TEST_BRIDGE"
```

在 PersonOS 主仓根目录可单独验证 Markdown 附件和批注更新，使用隔离的原件库。

```sh
work=$(mktemp -d)
mkdir -p "$work/Helpers" "$work/Resources"
ln -s "$PWD/.build/PersonOS.app/Contents/Resources/Kristal" "$work/Resources/Kristal"
xcrun swiftc -parse-as-library Mac/Shared/*.swift Link/ContextTags.swift Tests/WebArticleCheck.swift -o "$work/Helpers/check"
PERSONOS_HOME="$work/library" "$work/Helpers/check"
```

浏览器测试使用临时用户目录和合成 HTML，拦截全部 HTTP(S) 请求。测试副本预授予页面、书签和 webRequest 权限以模拟浏览器授权，正式 manifest 不含这些预授权。第一轮使用模拟连接器，第二轮使用唯一的临时连接器名和独立 PERSONOS_HOME 调用已编译的本机程序。测试退出时清理临时目录。自动测试覆盖侧栏文档在独立小窗内的工作流程。真实连接器测试还会重启临时 Chrome，验证加载片段、生成中提示和完整对话续写。测试不会触发真实浏览器的授权弹窗、打开 Mac 应用或访问真实 AI 账号。
