# Google Drive

Check the 100 most recently modified files visible to your account. Save file names, types, links and [modification times](https://developers.google.com/workspace/drive/api/reference/rest/v3/files). A collaborator’s edit can bring a file into this list. The records do not establish that you edited or opened a file. File contents stay in Drive.

Install Google Workspace CLI (gws), grant read access, and confirm your primary email. The plugin checks every 15 minutes.

Open **Connectors → PersonOS Hub**, select **Google Drive**, review the [worker](../../shared/snapshots/google_extra.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/google_extra.md) · [Manifest](connector.json)

## 中文指南

读取账号可见的最近修改的 100 个文件，保存文件名、类型、链接和[修改时间](https://developers.google.com/workspace/drive/api/reference/rest/v3/files)。协作者修改的文件也会出现，不能据此认定你打开或编辑过文件。文件内容留在云端。

先安装 Google Workspace CLI（gws），授予只读权限并填写主邮箱。每 15 分钟检查一次。

在「连接器 → PersonOS Hub」找到 **Google Drive**，检查[插件代码](../../shared/snapshots/google_extra.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/google_extra.md) · [安装清单](connector.json)
