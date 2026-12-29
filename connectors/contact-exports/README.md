[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Contact exports

**VCF · VCARD** · macOS · Selected folder

Choose an unencrypted UTF-8 vCard export from [Google Contacts](https://support.google.com/contacts/answer/7199294?hl=en), [Outlook](https://support.microsoft.com/en-us/outlook/send-and-save-contacts-as-vcards-vcf-files) or [Zoho Mail](https://www.zoho.com/mail/help/contacts.html). One file may contain several cards.

Only include contacts you have permission to retain. Each card saves available names, organization, phone numbers, email and postal addresses. Photos and notes are skipped. A changed contact without a stable ID can create another record.

## Start and stop

Install this profile in the marketplace, then select a dedicated folder. PersonOS checks its top level every minute while running. Only place finished exports there, up to 20 MiB per file. It never signs in to the source. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

从 Google 通讯录、Outlook 或 Zoho Mail 导出未加密的 UTF-8 vCard，只选有权留存的联系人。每张名片保存姓名、单位、电话、邮箱和地址，跳过照片与备注。没有稳定标识的联系人修改后可能另存为新记录。

在 Mac 插件市场安装「通讯录导出文件」后选择专用文件夹。仅放入已导出完成的普通文件，每份不超过 20 MiB。PersonOS 运行期间每分钟检查目录第一层，不登录云账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
