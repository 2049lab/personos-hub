# WordPress.com

Track your published blog posts across authorized sites. The collector checks up to 20 recent posts by your WordPress.com author ID and saves titles, plain-text excerpts and publication times. It skips pages, drafts, private posts, password-protected posts, comments and full bodies. Published posts on a restricted site may still be included.

1. Obtain a [WordPress.com OAuth access token](https://developer.wordpress.com/docs/api/oauth2/) with the `users` and `posts` scopes. A WordPress.com Connect sign-in token only identifies the account and cannot read posts. The `posts` grant also allows writes, though this worker makes only GET requests. Prefer a single-site grant. The collector honors the token's site ID when supplied. A broader grant can include multiple sites. Authentication takes place outside PersonOS.
2. In **Connectors → PersonOS Hub**, review [the reader](../../shared/creation/creation.py), install **WordPress.com**, choose **Connect** and paste only the `access_token`. Keep your password and application secret private. The Mac stores the token in Keychain. Python runs with your user permissions.
3. The Mac checks every 15 minutes while running. Site and post IDs identify each record. Older changes can be missed. Failed reads publish nothing. Reconnect if access expires.

Stop collection in **Installed** and revoke the grant in WordPress.com. Previously saved records remain after source deletion.

[Account API](https://developer.wordpress.com/docs/api/1.1/get/me/) · [Posts API](https://developer.wordpress.com/docs/api/1.1/get/me/posts/) · [Manifest](connector.json)

## 中文指南

回顾在已授权站点上发表的博客文章。插件按 WordPress.com 作者 ID 检查最多 20 篇近期文章，保存本人文章标题、纯文本摘要及发布时间。跳过页面、草稿、私密文章、受密码保护的文章、评论和全文。访问受限站点中状态为「已发布」的文章也可能被采集。

1. 在 PersonOS 之外获取可读取本人账号和文章的 [WordPress.com OAuth 访问令牌](https://developer.wordpress.com/docs/api/oauth2/)。申请 `users` 和 `posts` 权限，建议只授权一个站点。WordPress.com Connect 的纯登录令牌不能读取文章。`posts` 同时允许写入，插件只发送 GET 请求。令牌指定站点时，插件只读取该站点。更广的授权可能涵盖多个站点。
2. 在「连接器 → PersonOS Hub」检查[采集代码](../../shared/creation/creation.py)，安装 **WordPress.com**，点击「连接」并粘贴 `access_token`。请勿输入登录密码、应用密码或应用密钥。Mac 将令牌存入钥匙串。Python 插件以当前用户权限运行。
3. Mac 运行时每 15 分钟复查一次，站点和文章 ID 共同标识记录。较早文章的修改可能遗漏。读取失败时不写入，令牌过期后请重新连接。

可在「已安装」中停止采集，并到 WordPress.com 撤销授权。来源删除文章后，已保存的记录会保留。

[账号接口](https://developer.wordpress.com/docs/api/1.1/get/me/) · [文章接口](https://developer.wordpress.com/docs/api/1.1/get/me/posts/) · [安装清单](connector.json)
