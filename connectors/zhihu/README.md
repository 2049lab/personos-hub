[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Zhihu · 知乎

Save your latest public answers, articles, questions, videos and posts. This collector needs PersonOS for Mac build 22 or later.

**Check your [quota and pricing](https://developer.zhihu.com/docs?key=billing_price) before connecting.** Zhihu may charge your balance after the free quota runs out. The Mac schedules at most one run every 24 hours. Each run makes one request without automatic retries or extra pages.

1. Create an Access Secret in your [Zhihu developer account](https://developer.zhihu.com/).
2. In **Connectors → PersonOS Hub**, review the [reader](../../shared/cnnotes/account_scope.py), install **知乎**, then enter the secret and a fixed account label. Keep the label across key rotations. Change it for a different account. The Mac stores the secret in Keychain. Python runs with your user permissions.

The [user content API](https://developer.zhihu.com/docs?key=user_contents) returns the caller's own published work when no delegated OAuth token is supplied. It provides no owner ID in each item. Your label separates accounts but cannot verify their identity. The reader requests up to 50 items in descending creation order. It stores the title, a short summary, public link without tracking parameters, publication type and creation time. It skips comments, browsing history, collections and engagement counts.

The content type and public item ID identify the same work across runs. Edits to older work can fall outside the window. An authorization, quota or response error discards the batch. Stop the collector in PersonOS or revoke the secret in Zhihu. Previously saved records survive revocation and upstream deletion.

## 中文指南

### 知乎

**授权前请检查[知乎额度及计费规则](https://developer.zhihu.com/docs?key=billing_price)。免费额度用完后可能从账户余额扣费。** Mac 每 24 小时最多安排一次采集，每轮只请求一次，不自动重试或翻页。

使用 Mac 构建号 22 或更新版本，在[知乎数据开放平台](https://developer.zhihu.com/)个人中心创建 Access Secret。在「连接器 → PersonOS Hub」查看[采集代码](../../shared/cnnotes/account_scope.py)，安装「知乎」并填写密钥和固定账号代号。更换密钥时沿用代号，切换账号时另选代号。密钥保存在钥匙串，Python 以当前用户权限运行。

采集器不传他人的 OAuth 凭证，[用户内容接口](https://developer.zhihu.com/docs?key=user_contents)只查询当前凭证持有人的公开创作。返回内容未提供账号 ID，代号仅用于区分账号，不能验证身份。每次按创建时间倒序读取最多 50 条回答、文章、提问、视频和想法，保存标题、摘要、去掉跟踪参数的公开链接、内容类型和创建时间。跳过浏览历史、收藏、评论和互动数量。

按类型和作品 ID 更新同一条记录。较早作品的修改可能遗漏。授权失效、额度不足或响应异常时整批不写入。可在 PersonOS 中停止采集，或在知乎撤销密钥。停止采集或删除原作品不会自动删除已存原件。
