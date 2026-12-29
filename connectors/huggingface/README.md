# Hugging Face

Up to 20 recently modified collections you own, including private collections accessible to the token. The [list endpoint](https://github.com/huggingface/huggingface.js/blob/main/packages/hub/src/lib/list-collections.ts) returns at most four items per collection. Saves collection names, descriptions, item types and IDs. Excludes organizations and never downloads models or datasets.

Create a personal [read token](https://huggingface.co/settings/tokens) with access to your own collections. No write or inference permission is needed.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Hugging Face** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://huggingface.co/docs/huggingface_hub/en/guides/collections) · [Manifest](connector.json)

## 中文指南

读取本人最近更新的 20 个收藏集，包括令牌可读的私有收藏。列表接口每个收藏集最多返回四项。保存名称、描述、条目类型和 ID。跳过组织收藏，不下载模型或数据集。

在[令牌设置](https://huggingface.co/settings/tokens)创建可读取本人收藏的个人令牌。无需写入或模型推理权限。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Hugging Face** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://huggingface.co/docs/huggingface_hub/en/guides/collections) · [安装清单](connector.json)
