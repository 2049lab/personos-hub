# Anki

Collect recent reviews from one exact deck in the active Anki Desktop profile. Each event stores the deck name, review time, rating and the **current text of all note fields**, including fields hidden by the card template. No media is loaded. Subdecks are excluded.

1. Install or update the community [AnkiConnect add-on](https://ankiweb.net/shared/info/2055492159) using code `2055492159`. Restart Anki and leave the intended profile open. Use the default loopback address `127.0.0.1:8765`.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/localstudy/collect.py) and [local API reader](../../shared/localstudy/account_scope.py), install **Anki** and choose **Connect**.
3. Enter the exact full deck name, e.g. `Languages::French`. If you configured `apiKey` in AnkiConnect, supply it here. Otherwise leave the key blank. A strong key is recommended since the add-on can also authorize writes. The Mac keeps supplied keys in Keychain.

While running, PersonOS checks every 15 minutes. Read-only v6 calls search for cards rated in seven days using the deck ID, then read review history for up to 100 recently modified matching cards. Up to 200 rated reviews from the last seven days are saved per run. More than 10,000 matching cards stops the run. Records over 256 KiB are skipped and batches stop at 8 MiB. Busy decks may miss older activity.

The active profile name, deck ID and review ID distinguish events. A profile change during collection cancels that run. Switching profiles between runs can collect another same-named deck. Stop in **Installed** before switching, then disable the add-on or rotate its key as needed. Saved events remain.

[AnkiConnect API](https://github.com/FooSoft/anki-connect/blob/master/API_LEGACY.md) · [Anki searches](https://docs.ankiweb.net/searching.html) · [Manifest](connector.json)

## 中文指南

读取 Anki 桌面端当前用户配置下指定牌组的近期复习。每次复习保存牌组名、复习时间、评分及**笔记所有字段的当前文本**，包括卡片模板未展示的字段。不加载媒体，不采集子牌组。

1. 在 Anki 安装或更新社区插件 [AnkiConnect](https://ankiweb.net/shared/info/2055492159)，安装码为 `2055492159`。重启 Anki，保持目标用户配置处于打开状态，使用默认本机地址 `127.0.0.1:8765`。
2. 在「连接器 → PersonOS Hub」查看[采集入口](../../shared/localstudy/collect.py)和[本地接口代码](../../shared/localstudy/account_scope.py)，安装 **Anki** 后点「连接」。
3. 输入完整牌组名，例如 `语言::法语`。如果已在 AnkiConnect 设置 `apiKey`，请填入该密钥，未设置可留空。插件也可能授权写入，建议使用强密钥。已填密钥保存在 Mac 钥匙串。

PersonOS 运行期间每 15 分钟检查一次。通过 v6 只读接口，按牌组 ID 查询近七天评过分的卡片，读取其中最近修改的最多 100 张卡片的复习历史，每轮保存七天内最近 200 次有效评分。匹配超过 10,000 张卡片时停止本轮采集，跳过超过 256 KiB 的记录，每轮最多 8 MiB。复习量大时可能遗漏较早的记录。

按当前用户配置名、牌组 ID 和复习 ID 去重。采集中切换用户配置会取消本轮采集。两轮之间切换配置可能读到另一个同名牌组。切换前请在「已安装」中停止采集，按需停用插件或更换密钥。已保存的记录会保留。

[AnkiConnect 接口](https://github.com/FooSoft/anki-connect/blob/master/API_LEGACY.md) · [Anki 搜索语法](https://docs.ankiweb.net/searching.html) · [安装清单](connector.json)
