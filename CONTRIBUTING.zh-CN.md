[PersonOS Hub](README.zh-CN.md) · [English](CONTRIBUTING.md) · [采集协议](docs/format.md) · [审核与发布](docs/review.md)

# 参与 PersonOS Hub

**在自己的仓库发布采集器。** 想让用户在默认市场找到它，可以[申请收录](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml)。中英文都欢迎。

| 想做的事 | 入口 |
| --- | --- |
| 发布自己的采集器 | 按[发布指南](docs/publishing.md#中文指南)登记。你负责源码和发版，Hub 维护者审核具体版本。 |
| 修复社区采集器，或反馈漏采、重复 | 在采集器详情里打开发布者的仓库，把 Issue 或 PR 提到那里。Hub 中的副本由工具生成。 |
| 改进官方采集器、补测试或改文档 | [Fork Hub](https://github.com/2049lab/personos-hub/fork)，直接向 `main` [提 PR](https://github.com/2049lab/personos-hub/compare)。普通改动可跳过 Issue。 |
| 希望 PersonOS 共同维护新采集器 | 向 Hub 提 PR，明确申请纳入官方维护，说明你愿意负责哪些工作、希望项目接手哪些工作。 |
| 希望接入某个应用，或报告市场问题 | [申请新采集器](https://github.com/2049lab/personos-hub/issues/new?template=connector.yml) · [报告问题](https://github.com/2049lab/personos-hub/issues/new?template=problem.yml) |
| 新增权限、扩大已有授权、改记录标识或改客户端协议 | 先发[设计提案](https://github.com/2049lab/personos-hub/issues/new?template=design.yml)，说明输入、输出和旧数据如何接续。可以同时开草稿 PR。 |
| 调整自己的邮件筛选，或在团队内分享 | [改写一条记录](docs/customize.md#中文指南) · [打包 ZIP 或自建市场](docs/develop.md#中文速览)。这几种方式都可以自行分发。 |
| 发现越权读取或资料泄露 | 按[安全报告指引](SECURITY.md)私下联系维护者。 |

## 从自己的仓库发布

举例来说，小林在自己的 GitHub 仓库里维护一个读书划线采集器。发版时准备好使用指南、MIT 许可证和测试，在 `connectors/<id>/PERSONOS.json` 中授权 Hub 分发。申请收录后，Hub 工具生成[登记文件](docs/format.md#community-listings)和待审副本。一个仓库可以维护多个采集器，每个采集器单独登记。

小凯发现有重复记录，向小林的仓库提交修复。小林合并并发版，Hub 检测到新稳定版后准备更新补丁，交给维护者审核。小凯获得贡献署名，发布权仍由小林和授权的协作者掌握。更新流程见[发布指南](docs/publishing.md#中文指南)，更换发布者请参阅[移交规则](docs/review.md#中文速览)。

## 第一次贡献

以下步骤适用于**官方项目**。改进社区包时，请按发布者仓库的贡献指南操作。

准备 macOS 或 Linux、Python 3.11 以上、Node.js 22 以上和 Git 2.30 以上。Git Activity 测试会调用 `/usr/bin/git`。克隆自己的 Fork，在仓库根目录执行以下命令。第一行只需执行一次。这里用现有的 V2EX 采集器示范。

```sh
git remote add upstream https://github.com/2049lab/personos-hub.git
git fetch upstream main
git switch --no-track -c fix/v2ex-replay upstream/main
python3.11 -IB tests/test_worker_contract.py --only v2ex
```

只改文档时，改完运行 `python3.11 -IB scripts/check_docs.py` 就可以提 PR。改了连接预览还要重新生成索引。

### 从一个能保存的记录开始

先查[现有采集器](connectors/)和[已有提案](https://github.com/2049lab/personos-hub/issues)。同一账号、同类记录优先扩展现有包。首次投稿可以只支持一种有价值的记录。

| 位置 | 需要交付的内容 |
| --- | --- |
| `connectors/<id>/connector.json` | 稳定 ID、版本、触发方式、来源、最小权限和运行文件。字段见[清单规范](docs/format.md)。 |
| `connectors/<id>/collect.py` | 定时脚本从授权范围读取，输出[六字段记录](connectors/task-feed/README.md)。账号可看 [V2EX](connectors/v2ex/)，本机目录看 [KOReader](connectors/koreader/)，支持断点的邮箱看 [Gmail](connectors/gmail/)。 |
| `connectors/<id>/disclosure.json` | 用 `reads`、`saves`、`example` 说明读什么、存什么、记录长什么样。示例使用虚构内容，字段和实际输出一致。 |
| `connectors/<id>/README.md` | 写清如何连接、保存字段、同步频率、回溯窗口、翻页、修改、停用和费用。非官方接口还要写明如何复现和识别登录态变化。 |
| `tests/cases_<group>.py` | 为每个定时脚本在 `cases()` 注册一个样例。参考[单一服务](tests/cases_v2ex.py)和[多服务](tests/cases_media.py)。特殊情况写在 `tests/test_<group>.py`。 |
| [中文首页](README.zh-CN.md)和[英文首页](README.md) | 两边都链接使用指南。声明 `network` 的包在两份账号表各放一次目录链接。依赖定期导出的放进文件导入。涉及旧入口时再改[旧目录复核](docs/coverage.zh-CN.md)。 |

想从空目录开始，可以用[开发脚手架](docs/develop.md#中文速览)。移入公开仓库时，带上采集器、声明的辅助模块、预览和指南，尽量复用[共享写入模块](shared/snapshots/publish.py)。公开仓的索引在本仓生成。个人配置、真实导出和构建产物留在本地。

### 验证并提交

可安装包的运行逻辑变化要升版。修改共享脚本时，逐个检查受影响的包。新文件先在清单中登记路径和 64 个零，`update` 会刷新已声明文件的摘要和索引。仅改预览时运行 `python3.11 -IB scripts/catalog.py --write` 即可重新生成索引。

```sh
python3.11 -IB scripts/connector.py update .
python3.11 -IB scripts/review_changes.py --base "$(git rev-parse upstream/main)"
python3.11 -IB tests/test_worker_contract.py --only v2ex
mkdir -p .build/preview
python3.11 -IB scripts/connector.py pack . v2ex --output .build/preview
python3.11 -IB scripts/checks.py
git status --short
```

将 `v2ex` 换成自己的 ID。在测试资料库试装 ZIP，核对首次写入、重复执行、修改或新增记录、拒绝访问和账号切换。提交代码、辅助模块、说明、用例和生成的 `index.json`，推到自己的 Fork，向 `2049lab/personos-hub:main` 开 PR。

按[提交模板](.github/pull_request_template.md)附一条能重现的虚构记录。把离线测试、真实账号或设备验证结果分开写，实测只提供脱敏计数。需要帮助可以先发草稿。

可以先在临时 Fork [练习新增一个采集器](docs/develop.md#try-the-public-package-test)。以下以修复 V2EX 为例，只暂存实际改过的文件，按改动补充测试或文档路径。确认 `origin` 指向自己的 Fork。

```sh
git add -- connectors/v2ex tests/cases_v2ex.py index.json
git diff --cached --check
git diff --cached
git commit -m "fix(v2ex): keep record IDs stable across retries"
git push -u origin HEAD
```

## 如何判断采集质量

- 给出一条真实场景下的虚构样例，说明用户能由此回忆或查到什么。查看页面、看到日程、拥有文件都不能证明读完、出席或亲自修改。
- 提交首次读取、来源变化、重复检查和撤权的测试。校验实际字段；空白内容、占位正文和重复轮询时间不得伪装成新活动。
- 区分账号直连、本机数据、自动镜像和手工导出。需要用户再次导出的包归入文件导入。说明覆盖范围、遗漏条件和实际测试方式。

## 合并与发布

社区成员都可以参与试用和复核。维护者检查采集范围、代码、实测证据和兼容性，在原 PR 里完成修改与合并。兼容的安装包合并后可通过刷新默认市场发现，用户选择安装并授权。原生能力与离线目录随 [PersonOS 客户端](https://github.com/2049lab/PersonOS/blob/feat/personos-hub/docs/connector-protocol.md)固定版本发布。

[审核、维护与下架](docs/review.md)列出具体标准。贡献沿用仓库的 [MIT 许可](LICENSE)，请确认有权分享代码并保留[第三方声明](docs/credits.md)。Git 历史和合并记录保留贡献者署名。
