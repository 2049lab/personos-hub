[定时任务](README.md) · [导出脚本](../../shared/snapshots/google_extra.py) · [离线测试](../../shared/snapshots/test_google_extra.py) · [Gmail 和日历](google.md)

# Google 云端硬盘、任务和联系人

安装并登录 Google Workspace CLI 后，在「连接器 → PersonOS Hub」找到需要的服务，安装后点「连接」并确认主邮箱。Mac 每 15 分钟检查一次。在「已安装」中停止对应服务的采集。如果你只使用市场安装，下面的命令可以跳过。

## 独立脚本

以下命令在仓库的 `shared/snapshots/` 目录中运行。

每次只读一个服务。运行环境需要 Python 3.11 及以上版本、同目录的 [google.py](../../shared/snapshots/google.py) 和 [publish.py](../../shared/snapshots/publish.py)，以及已登录的 [Google Workspace CLI](https://github.com/googleworkspace/cli)。不使用 Gmail 或日历授权。

| 服务名 | Google 只读范围 | 保存的内容 |
| --- | --- | --- |
| `googledrive` | `drive.metadata.readonly` | [最近修改的文件](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/list)的名称、类型、修改时间、打开链接。排除文件夹和回收站，不下载内容 |
| `googletasks` | `tasks.readonly` 和 `userinfo.email` | [我的任务列表](https://developers.google.com/workspace/tasks/reference/rest/v1/tasklists/list)中[未完成的任务](https://developers.google.com/workspace/tasks/reference/rest/v1/tasks/list)标题、所属列表、修改时间、计划日期和备注。排除隐藏、已删除和来自 Docs 或 Chat 的指派任务 |
| `googlecontacts` | `contacts.readonly` 和 `userinfo.email` | [个人通讯录](https://developers.google.com/people/api/rest/v1/people.connections/list)中最近修改的姓名、首选邮箱和首选电话。排除组织目录、其他联系人、照片和备注 |

## 首次运行

1. 在 Google Cloud 项目中启用要使用的 API。任务还需要启用 People API，用于验证当前主邮箱。用可信的 `gws` 配置完成登录，核对实际授权范围。将凭证保存在导出目录之外。
2. 从本目录运行需要的一项。把示例地址替换为登录账号的主邮箱。目录包含可读的私人信息，应为每个账号单独建立。
3. 在 PersonOS「定时任务」中授权该目录。需要持续运行时，把选中的 Python 命令交给定时器，使用绝对路径和相同的 CLI 配置。

```sh
folder="$HOME/PersonOS-Google"
mkdir -p -m 700 "$folder"
python3.11 -IB google_extra.py googledrive "$folder" --account you@example.invalid
```

将 `googledrive` 替换为 `googletasks` 或 `googlecontacts` 可分开运行。传入账号只用于核对身份，不会帮你切换登录。云端硬盘核对 [Drive 当前用户](https://developers.google.com/workspace/drive/api/reference/rest/v3/about/get)。任务和联系人核对 [People 当前用户](https://developers.google.com/people/api/rest/v1/people/get)已验证的主邮箱。首次读取前和每页读取后都检查邮箱和标识。请勿在执行中切换 CLI 配置。

默认每次取最多 100 项，可用 `--limit` 设为 1 至 2,000。任务按接口顺序检查前 20 个列表。单次最多读 25 个数据页。每个服务用同名 `.posfeed` 文件保存最近一次非空快照，重复发布会更新原条目。没有匹配项、账号无法核实、权限失效、超时或请求失败时保留原文件。快照不保证覆盖窗口外的修改，已导入资料不会随记录移出窗口而删除。

停用时分别关闭该项定时任务、断开 PersonOS 文件夹并按需在 Google 账号中撤销权限。合成测试用 `python3.11 -IB test_google_extra.py`，不访问真实账号。
