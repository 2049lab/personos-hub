[PersonOS Hub](../../README.md) · [定时任务](README.md) · [转换器](../../shared/snapshots/history.py) · [离线测试](../../shared/snapshots/test_history.py)

# 从导出文件同步个人记录

在 PersonOS 的「连接器」中安装相应插件，选择已经导出的单个普通文件。需要新数据时，在同一位置用完整的新导出替换旧文件。只读取所选文件，不登录账号、不访问浏览器资料目录、不打开链接。请在导出时控制范围，文件中的标题和网址路径仍可能包含个人信息。

| 来源 | 文件 | 保存内容与限制 |
| --- | --- | --- |
| [Spotify](https://support.spotify.com/sm-en/article/understanding-your-data/) | 扩展播放记录的 JSON 数组，含 `ts` 和 `ms_played` | 歌曲或单集标题、艺人或节目、结束时间、播放时长。跳过标明隐身播放和零时长的记录。忽略 IP、设备和位置 |
| [YouTube](https://developers.google.com/data-portability/schema-reference/my_activity) | Google Takeout 的 `watch-history.json` | 可识别的视频标题、频道、观看时间和标准化链接。跳过搜索、失效链接和标明来自 Google Ads 的记录。不会推测观看时长 |
| [Chrome](https://support.google.com/chrome/answer/96816?hl=en) | 书签管理器导出的 HTML | 只保留有 `ADD_DATE` 的 HTTP 或 HTTPS 书签，记录标题、链接和保存时间 |
| [Safari 阅读列表](https://support.apple.com/en-gb/guide/safari/sfri35905/27.0/mac/27) | 自行准备的 `Bookmarks.plist` 副本，支持二进制和 XML | 只读取含 `ReadingList.DateAdded` 的条目，保留标题、链接和加入时间。普通书签和离线网页不导入 |
| [Strava](https://support.strava.com/en-us/articles/15401919-how-do-i-export-my-strava-data) | 批量导出包中的英文 `activities.csv` | 活动名称、运动类型、开始时间、可用的耗时秒数。保留显式时区，无时区的导出按 UTC 解释。忽略路线、心率和私人备注 |

Chrome 与 Safari 均跳过含登录信息的链接，并丢弃查询参数和片段。这可能使部分网页地址失去上下文。YouTube 仅保留视频 ID 所需参数。

## 命令行

如果只需要独立脚本，可用 Python 3.11 或更新版本在 `shared/snapshots/` 中运行下列任一命令。每个账号使用固定代号，每份导出指定独立的输出名。

```sh
out="$HOME/PersonOS-Feeds"
mkdir -p -m 700 "$out"
python3.11 -IB history.py spotify Streaming_History_Audio.json "$out/music.posfeed" --account a1
python3.11 -IB history.py youtube watch-history.json "$out/videos.posfeed" --account a1
python3.11 -IB history.py chrome bookmarks.html "$out/bookmarks.posfeed" --account a1
python3.11 -IB history.py safari Bookmarks.plist "$out/reading.posfeed" --account a1
python3.11 -IB history.py strava activities.csv "$out/sports.posfeed" --account a1
```

需要定时运行时，使用绝对路径，将上游导出完成作为运行前提，在 PersonOS 用「定时任务」授权输出目录。连接了对应的导出文件插件时，无需为相同数据重复设置任务。

单个输入上限 128 MiB。脚本复用 [本地导出工具](local.md) 的分片和重放规则，每片最多 2,000 条、8 MiB。空结果或格式错误会保留已有快照。修改标题后，能匹配原始标识的记录会更新。断开采集器可停止读取，既有记录继续保留；自行设置的定时任务需另外关闭。

用 `python3.11 -IB test_history.py` 运行合成样本测试。
