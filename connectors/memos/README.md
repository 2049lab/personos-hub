# Memos

Collect Markdown notes you wrote in your own [Memos](https://usememos.com/) account. The installed Mac collector checks for edits on a schedule.

## Connect

1. Use a trusted HTTPS instance with the Memos **26.11.3** API. In your user settings, create a dedicated [personal access token](https://usememos.com/docs/integrations/api-access). This token inherits your account permissions. The collector only sends GET requests.
2. Install Memos in PersonOS. Enter the instance base URL, such as `https://memos.example.org`, in the server field (the account field on build 22). Retain any deployment subpath. Omit `/api`, query strings and fragments. Enter the token in the separate secret field.
3. Confirm access. The Mac must be able to reach the server and validate its TLS certificate. Requests stay on that instance. Older `/api/v1` installations require a different adapter.

## What is saved

The collector resolves [your account](https://usememos.com/docs/api/latest/authservice/GetCurrentUser) before and after reading [recent notes](https://usememos.com/docs/api/latest/memoservice/ListMemos). It checks each author locally, saving only your active top-level notes updated within the past 14 days and outside spaces. **Private notes are included.** The feed contains a title from the first line, the trimmed Markdown body, the update time and hashed account and note identifiers. Markdown can contain sensitive details or links. Links are never followed. Attachment files, comment threads, reactions and location fields are excluded.

A run allows eight pages of 50 notes. Incomplete paging, changing accounts and failed requests leave the previous successful snapshot intact. Empty results publish nothing. Edits preserve note identity for the same instance and username. Deleting, archiving or moving a note to a space does not erase past imports.

Disable the collector to stop scheduled reads. Revoke its dedicated token in Memos to end access. Validation uses synthetic responses based on the [26.11.3 API source](https://github.com/usememos/memos/blob/26.11.3/proto/api/memo_service.proto).

## 中文指南

在可信的 Memos 实例里创建专用[个人访问令牌](https://usememos.com/docs/integrations/api-access)。令牌继承账号权限，采集器仅发起 GET 请求。在 PersonOS 安装 Memos 后，在实例地址栏（构建版本 22 的账号栏）填写实例的 HTTPS 根地址，例如 `https://memos.example.org`。如有部署子路径请保留，去掉 `/api`、查询参数及片段，令牌单独填入密钥栏。Mac 需能访问实例并验证证书。当前针对 26.11.3 接口开发，旧版 `/api/v1` 暂未支持。

每次定时采集前后都核对账号，逐条校验作者。仅采集近 14 天内有更新、由本人撰写、未归档且不在协作空间中的顶层笔记，**包含私密笔记**。保存首行提取的标题、去除首尾空白的 Markdown 正文、更新时间及经哈希处理的账号和笔记标识。正文可能直接含有敏感信息或链接，不访问文中链接，不另存附件、评论、表情反馈或位置字段。

每轮最多八页，每页 50 条。翻页未完成、账号变化或请求失败时保留上次成功快照。空结果不写入。同一实例和用户名下编辑原笔记可沿用相同标识。删除、归档或移入协作空间不会撤回已经导入的记录。停用采集器可停止定时读取，在 Memos 中撤销专用令牌可终止访问。验证使用依据官方接口构造的模拟数据。
