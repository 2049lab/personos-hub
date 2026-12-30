[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Yuque · 语雀

See the titles and content update times of published documents you last edited in one Yuque knowledge base. The plugin does not fetch document bodies or edit history. It needs PersonOS for Mac build 22 or later and a personal token for `www.yuque.com`. It does not support custom domains or space-bound team credentials.

1. Create a [personal token](https://www.yuque.com/settings/tokens) with read access to your profile and the selected knowledge base. No write permission is needed.
2. Find the numeric knowledge base ID. The official [Yuque CLI](https://github.com/yuque/yuque-open-cli/blob/main/README.zh-CN.md) can list books with `book list <login>`. Use the book ID, not a document ID or URL.
3. In **Connectors → PersonOS Hub**, review the [reader](../../shared/cnnotes/account_scope.py), install **语雀** and connect with the ID and token. The Mac stores the credential in Keychain. Python runs with your user permissions.

Every 15 minutes while PersonOS runs, the reader verifies the token owner and requests the first 100 documents changed in the previous seven days. It keeps published text documents from that book only when the last editor matches your user ID and the content change falls in the window. A published document may still be private.

The document ID links repeated edits to the same record for that account and book. Older changes, results beyond the first page and edits followed by someone else's changes can be missed. Errors publish nothing. Stop collection in PersonOS or revoke the token in Yuque. Previously saved records survive revocation and upstream deletion.

[Official API overview](https://www.yuque.com/yuque/developer/api) · [Document list and author fields](https://github.com/yuque/yuque-open-cli/blob/main/spec/yuque-openapi.yaml)

## 中文指南

### 语雀文档更新记录

查看一个知识库中由我最后编辑的已发布文档标题和正文更新时间。插件不获取文档正文或编辑历史。

使用 Mac 构建号 22 或更新版本，打开「连接器 → PersonOS Hub」，查看[采集代码](../../shared/cnnotes/account_scope.py)，安装「语雀」并连接。填写[个人令牌](https://www.yuque.com/settings/tokens)及一个数字知识库 ID。使用可读取本人资料和指定知识库的最小权限即可。可用[语雀官方 CLI](https://github.com/yuque/yuque-open-cli/blob/main/README.zh-CN.md) 的 `book list <login>` 查询知识库 ID。文档 ID 和网址不可用。仅连接 `www.yuque.com`，不支持专属域名和空间令牌。令牌保存在钥匙串，Python 以当前用户权限运行。

PersonOS 运行期间每 15 分钟核验令牌所属用户，检查近 7 天有变化的前 100 项。仅保留最后编辑者为本人、正文更新时间在范围内的已发布普通文档，按文档 ID 更新记录。已发布的文档仍可能是私密的。

同账号同知识库的同一文档再次编辑会更新记录。超出时间或页数限制、后续被他人编辑的记录可能遗漏。请求失败时整批不写入。可在 PersonOS 停止采集或在语雀撤销令牌。停用或删除源文档不会自动删除已存原件。
