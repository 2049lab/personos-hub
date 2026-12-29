[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# macOS App Activity

See how much of your day you spend in each Mac app. The collector ships with compatible Mac builds of PersonOS and is off by default.

1. Open **Connectors → PersonOS Hub** and find **macOS App Activity**.
2. Choose which apps to exclude, then enable collection. PersonOS starts counting from that point. Earlier activity cannot be recovered.
3. Open the timeline to see the daily totals. Return to the connector to exclude an app or stop collection. Both changes apply to future activity. Existing records remain in your library.

## What counts

PersonOS counts time in the frontmost app while PersonOS is running and unlocked. Counting pauses during sleep, screen lock, screen saver and user switching. After five minutes without input, counting pauses until activity resumes. Long periods of reading or watching a video can therefore be undercounted.

The collector updates one record per local calendar day with each app’s name, bundle ID and active seconds. It skips window titles, web addresses, file contents and keystrokes. App names can reveal sensitive information. The same read permissions apply as for other records in your PersonOS library.

## Test the counter

The [Mac monitor](mac/AppActivityMonitor.swift) and [offline tests](tests/AppActivityCheck.swift) build together on macOS 26 with Xcode. From the repository root, run the following commands.

```sh
tmp=$(mktemp -d)
xcrun swiftc -swift-version 5 -parse-as-library -target "$(uname -m)-apple-macosx26.0" \
  connectors/app-activity/mac/AppActivityMonitor.swift \
  connectors/app-activity/tests/AppActivityCheck.swift -o "$tmp/check"
"$tmp/check"
rm "$tmp/check" && rmdir "$tmp"
```

## 中文指南

### Mac 应用使用时长

在「连接器 → PersonOS Hub」中搜索「Mac 应用使用时长」。此功能随支持它的 Mac 客户端提供，默认关闭。按需排除应用，开启后即可在时间线查看当天各应用的使用时长。开启前的活动无法补录。

PersonOS 运行且已解锁时，只统计位于前台的应用。Mac 休眠、锁屏、显示屏幕保护程序或切换用户时暂停。连续 5 分钟没有输入也会暂停，直到恢复操作。长时间阅读或看视频时，统计值可能偏低。

每天按本地日期更新一条记录，包含各应用的名称、包标识符和活跃秒数。采集器不读取窗口标题、网址、文件内容或按键内容。应用名称本身可能透露隐私，记录沿用原件库的读取授权。

回到连接器设置，可以排除特定应用或停止采集。更改仅影响后续计时，已有记录会保留。

[采集代码](mac/AppActivityMonitor.swift) · [离线测试](tests/AppActivityCheck.swift)
