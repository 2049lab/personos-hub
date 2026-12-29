# Home Assistant

Follow changes in a few lights, fans or environmental sensors. For example, see when a desk light switched on and how the room temperature changed. A device event alone cannot establish who was present or who operated it.

## Connect on Mac

1. Pick **1–8 entity IDs** in Home Assistant. Verify what each entity represents. Use only devices you are authorized to monitor. Avoid personal names, security devices and locations.
2. Open your Home Assistant profile → **Security** and create a dedicated [long-lived access token](https://developers.home-assistant.io/docs/auth_api/). The token can grant broader permissions than this reader needs. Prefer a non-administrator account.
3. Install **Home Assistant** in PersonOS Hub and choose **Connect**. Build 23 has separate fields for the HTTPS root and comma-separated entity IDs. On build 22 join them with `#` in the account field as shown below. Enter the token separately.

```text
https://house.example.org#light.desk,sensor.study_temperature
```

Use the address of your own trusted HTTPS server. The example is fictional. An explicit port and installation subpath are supported. Never put the token in the address. The Mac holds it in Keychain. Review the [reader](account_scope.py) and [transport](../../shared/instances/endpoint.py) before installation. The worker runs with your Mac user permissions.

| Allowed IDs | Saved state |
| --- | --- |
| `light.` or `fan.` followed by an exact object ID | `on` or `off` |
| `sensor.` with an object ID equal to or ending in an underscore followed by `temperature`, `humidity`, `illuminance`, `co2`, `carbon_dioxide`, `pm25`, `pm2_5`, `pm10`, `power` or `energy` | Decimal reading in the device's native units |

Wildcards, other domains and common location or security identifiers are rejected. Custom entity names cannot prove a device's purpose. Check the selection yourself.

## What gets saved

Every 15 minutes while PersonOS runs, one filtered [history request](https://developers.home-assistant.io/docs/api/rest/) reads the past 24 hours. It skips the initial state and requests no attributes. The snapshot retains up to 48 recent changes per entity. It saves the entity ID, state and change time. It omits units, device metadata, context, `unknown` and `unavailable` values. No device controls are called.

Overlapping reads use the same instance, entity ID and exact UTC change time to match events. Different logins on the same instance share device history. A failed request or inconsistent response cancels the batch. Quiet, hidden or [unrecorded entities](https://www.home-assistant.io/integrations/recorder/) may return nothing. Busy devices and long gaps can exceed the window.

Stop in **Installed** and revoke the dedicated token in Home Assistant. Previously imported records remain.

[Manifest](connector.json) · [Offline tests](../../tests/test_home_assistant.py)

## 中文指南

查看书桌灯的开关时间、室温变化等设备记录。设备状态本身无法表明谁在场或操作了设备。

1. 在 Home Assistant 中挑选 **1–8 个实体 ID**，逐一核对用途。仅选择获准读取的普通设备，避开个人姓名、定位、安防设备及涉及他人的记录。
2. 在个人资料的「安全」中创建专用长期访问令牌。令牌的权限可能大于插件所需，建议使用非管理员账号。
3. 在 PersonOS Hub 安装 **Home Assistant**，点「连接」。构建版本 23 请分别填写 HTTPS 实例根地址和英文逗号分隔的实体 ID。使用版本 22 时，才需要在账号栏用 `#` 把两项连起来。例如 `https://house.example.org#light.desk,sensor.study_temperature`。支持端口和安装子路径。请将令牌填入单独的令牌栏，由 Mac 钥匙串保存。

仅支持灯和风扇的开关状态，以及上表列出的温湿度、照度、空气质量、功率和能耗传感器数值。插件拒绝通配符和常见定位、安防标识。自定义名称无法完全反映设备用途，仍需本人确认。

PersonOS 运行时每 15 分钟查询一次所选实体过去 24 小时的变化，每个实体最多保留最近 48 次。只保存实体 ID、状态和变化时间。不请求详细属性，不控制设备。数值使用设备原单位，记录不附带单位。未变化、无权限或未开启历史记录的设备可能没有结果，高频变化或长时间离线可能漏采。

同一实例的不同登录账号共用设备历史，按实体 ID 和精确变化时间去重。请求失败或响应冲突会取消整批写入。Python 插件以当前 Mac 用户权限运行。可在「已安装」中停止采集，并在 Home Assistant 撤销令牌。已经导入的记录会保留。
