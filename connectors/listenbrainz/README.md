# ListenBrainz

See when you last played a track. Reads your latest 50 submitted listens, keeping the track, artist, release when available and play time. Skips player details and device metadata. Your music player must already report listens to ListenBrainz.

Copy your user token from [ListenBrainz settings](https://listenbrainz.org/settings/). This token can also change your listening history. The worker only sends GET requests to api.listenbrainz.org and looks up the username from the token on every run.

Open **Connectors → PersonOS Hub** and review the [worker](../../shared/leisure/leisure.py). Install **ListenBrainz**, choose **Connect** and paste the token. Python runs with your user permissions. The Mac keeps the token in Keychain.

Every 15 minutes while running, PersonOS checks this window using stable record IDs. It may miss changes outside the window. Failed checks publish nothing. Reconnect when the token expires. Stop in **Installed** and revoke access at the service. Existing records remain even if you delete them upstream.

[API reference](https://listenbrainz.readthedocs.io/en/latest/users/api/core.html) · [Manifest](connector.json)

## 中文指南

可回看何时听过哪首歌。读取本人最近 50 次已提交的播放记录，保留歌名、艺人、可用的专辑名和播放时间，跳过播放器和设备信息。需要先让播放器向 ListenBrainz 上报听歌记录。

从 [ListenBrainz 设置](https://listenbrainz.org/settings/)复制用户令牌。该令牌也有修改听歌历史的权限。插件只向 api.listenbrainz.org 发送 GET 请求，每次先校验令牌并确定所属用户。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/leisure/leisure.py)，安装 **ListenBrainz**，点「连接」并粘贴令牌。Python 插件以当前用户权限运行，令牌保存在本机钥匙串。

PersonOS 在 Mac 上运行时每 15 分钟复查上述范围，重复记录沿用相同 ID。超出范围的变化可能遗漏，失败时整批不写入。令牌过期后请重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括你在来源中删除的记录。

[官方接口说明](https://listenbrainz.readthedocs.io/en/latest/users/api/core.html) · [安装清单](connector.json)
