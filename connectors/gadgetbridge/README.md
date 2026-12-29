# Gadgetbridge

See daily steps from one **Mi Band 1–6 standard model** on your Mac. Requires Gadgetbridge on Android and an automatic private folder mirror. The Mac worker runs locally and has no network permission.

## Connect once

1. In Gadgetbridge open **Settings → Automations** and enable periodic [activity database export](https://gadgetbridge.org/internals/automations/auto-export/) to a dedicated private folder. Keep the default name [`Gadgetbridge.db`](https://codeberg.org/Freeyourgadget/Gadgetbridge/src/branch/master/app/src/main/java/nodomain/freeyourgadget/gadgetbridge/database/PeriodicDbExporter.kt). Choose the SQLite database option. Full ZIP, FIT and GPX files are unsupported.
2. Automatically mirror that folder to your Mac. For example, pair a compatible Android Syncthing client with [Syncthing on macOS](https://syncthing.net/downloads/) and use [send only on Android and receive only on Mac](https://docs.syncthing.net/users/foldertypes.html). The database can contain sensitive activity from **all** paired devices. Keep both copies private and fully downloaded.
3. Name the **Mac destination folder** `Gadgetbridge-` followed by your own band’s 12 Bluetooth address digits without colons. For example, the fictional address `02:00:00:00:00:AB` gives `Gadgetbridge-0200000000AB/Gadgetbridge.db`. The address is visible in the local path.
4. In PersonOS Hub install **Gadgetbridge**, select **Connect** and choose that Mac folder. While PersonOS runs, it checks the mirror about once a minute. Delivery depends on watch sync, Android export and mirror timing. No recurring manual export is needed.

## What gets saved

The [reader](directory_scope.py) matches the pinned address in a [single-user database](https://codeberg.org/Freeyourgadget/Gadgetbridge/src/branch/master/GBDaoGenerator/src/nodomain/freeyourgadget/gadgetbridge/daogen/GBDaoGenerator.java). It accepts only `MIBAND` and `MIBAND2` through `MIBAND6` using [MI_BAND_ACTIVITY_SAMPLE](https://gadgetbridge.org/internals/development/data-management/). HRX, 4C, 7 or later, other variants and shared bands are unsupported. A device identifier cannot verify who wore it.

Each run reads one complete SQLite image up to 128 MiB into memory and summarizes up to 20,000 samples over today and the previous six **UTC** days. It saves the step sum, sample count and latest sample time per day. A stable hash of device and local user identifies the stream. Corrections reuse the same day ID. Missing samples can lower totals. No heart rate, sleep, GPS, account name or raw device address enters the feed.

An invalid snapshot, journal, unsupported device or ambiguous owner cancels the batch. An empty or stale mirror yields no new records. Stop collection under **Installed** and disable mirroring and Android export separately. Previous imports remain.

[Manifest](connector.json) · [Offline tests](../../tests/test_gadgetbridge.py)

## 中文指南

把本人佩戴的**小米手环 1–6 标准版**的每日步数同步到 Mac。需要 Android 版 Gadgetbridge 和自动镜像工具。Mac 插件仅在本地运行。

1. 在 Gadgetbridge「设置 → 自动化」中开启定时备份活动数据库，选择专用私有目录，保留默认文件名 `Gadgetbridge.db`。仅支持独立 SQLite 库。
2. 设置 Android 到 Mac 的自动文件夹镜像。例如使用兼容的 Syncthing 客户端，手机设为「仅发送」，Mac 设为「仅接收」。确保文件已完整下载。整个数据库可能含所有配对设备的敏感记录，两份副本都需妥善保管。
3. Mac 目标目录命名为 `Gadgetbridge-` 加本人手环蓝牙地址的 12 位十六进制数字，去掉冒号。例如 `Gadgetbridge-0200000000AB/Gadgetbridge.db`。本机路径会显示设备地址。
4. 在 PersonOS Hub 安装 **Gadgetbridge**，点「连接」并选择该目录。PersonOS 运行期间约每分钟检查一次，实际延迟取决于手环同步、手机备份和镜像频率。后续无需手动导出。

仅处理单用户数据库中与指定地址匹配的手环。不支持 HRX、4C、7 代及以后机型、其他变体或共用手环。设备地址无法证明实际佩戴者。

每次在内存中读取最大 128 MiB 的完整数据库，统计含当天在内最近 7 个 UTC 日、最多 2 万个样本。只写入每天的步数合计、样本数、最后一次采样时间及经过哈希处理的设备与用户标识。按日期更新，缺测可能使合计偏低。记录不含心率、睡眠、定位、姓名或原始蓝牙地址。

文件不完整、存在数据库日志、设备不符或用户不唯一时整批停止。镜像停更或没有样本时不会新增记录。可在「已安装」中停止采集，另行关闭镜像和手机自动备份。已经导入的数据会保留。
