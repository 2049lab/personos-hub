[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Apple Health

Review HealthKit records on iPhone and optionally sync them to a paired Mac. Sync is off by default.

## Get started

1. In PersonOS on iPhone, open the filter menu in **Records**, choose **Apple Health** and tap **Connect Apple Health**. Select the categories PersonOS may read.
2. To keep a Mac copy, pair your devices and enable **Sync to Mac**. Keep PersonOS open in the foreground on iPhone. It checks again three minutes after each successful pass.

## What gets saved

Records can include measurements, units, times, sources and precise workout routes. The Mac encrypts its copy and keeps health records out of general search and cloud sync. Progress resumes from the last confirmed batch. Pause sync to stop transfers. To remove saved data, clear the Mac copy separately.

[Health types](ios/PhoneHealthType.swift) · [Incremental queries](ios/PhoneHealthQuery.swift) · [Record conversion](ios/PhoneHealthReading.swift)

## 中文指南

### 开始同步

在 iPhone 上打开首页筛选菜单，进入「Apple 健康」，选择允许读取的类型。要把记录传到 Mac，请先配对，再开启「同步到 Mac」。同步默认关闭。自动同步时需让 PersonOS 保持在 iPhone 前台，成功后约 3 分钟再次检查。

### 保存与停止

记录可能包含测量值、时间、来源和精确运动路线。Mac 会加密保存，健康数据不进入通用搜索和云同步。暂停后不再传输，恢复时从已确认的批次继续。删除已存数据需要单独清除 Mac 副本。

[返回采集器目录](../../README.zh-CN.md)
