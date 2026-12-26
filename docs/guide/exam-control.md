---
description: 学习通考试脱控：CLIENT_* 指令的含义、JS 关闭切屏与抓拍的两条路、版本对照，以及各条指令的边界。
---

# 考试脱控

::: danger 警告
此步骤只能去除最简单的**切屏检测**和**小窗检测**，如果老师录屏监考，任何修改均无效。本人不推荐任何耍小聪明的行为，造成的一切后果由自己承担，继续阅读则代表你已知晓且同意！
:::

## 原理

考试页是网页，监考通过 **JSBridge** 下发指令，App 端每个指令对应一个桥类（`@JavascriptInterface`），
桥类的 `execute(String)` 解析参数并执行。常见指令：

| 指令 | 作用 |
|---|---|
| `CLIENT_SNAPSHOT` | 定时抓拍 / 小窗检测 |
| `CLIENT_WEB_LIFECYCLE` | 上报前后台、切屏等生命周期 |
| `CLIENT_FACE_COLLECTION` | 人脸采集 |
| `CLIENT_EXAM_LIVE_CONTROL` | 考试直播 / 摄像头控制 |
| `CLIENT_MONITOR_TOP_VIEW` | 悬浮窗检测 |
| `CLIENT_LIMIT_KEYBOARD` | 限制输入法（「使用学习通输入法」提示） |
| `CLIENT_SCREEN_MONITOR_STATUS` | 屏幕录制状态 |

指令全集与桥对象语义见 [桥协议与指令全集](/guide/bridge-notifications)。

所以有两条路：**让网页主动关闭指令**（JS 方案），或**让 App 忽略指令**（改包方案）。

## 方案一：JS 直接关闭（不改包）

在考试页执行下面的代码，等于把这些开关全部下发为 0：

```js
function closeMonitor(listenLifeCycle) {
    try {
        jsBridge && jsBridge.postNotification('CLIENT_FACE_COLLECTION', {
            "enable": "0", "enableCapture": "0",
            "data": { "internalTime": "60000", "funconfig": {} }
        });
        if (!listenLifeCycle) {
            jsBridge && jsBridge.postNotification('CLIENT_WEB_LIFECYCLE', { enabled: 0 });
        }
        jsBridge.postNotification('CLIENT_EXAM_LIVE_CONTROL', {
            "funConfig": { "camera": 0, "closeLive": 1 }
        });
        jsBridge.postNotification('CLIENT_SNAPSHOT', {
            "type": 3, "data": { "internalTime": 0, "enable": 0, "funconfig": {} }
        });
        jsBridge.postNotification('CLIENT_MONITOR_TOP_VIEW', {
            "enable": "0", "timeInternal": "30000"
        });
    } catch (e) { }
}
```

配合 [添加自定义 JS](/guide/inject-custom-js) 可以让它在考试页自动执行。

::: tip 两类指令不一样
上面这些是「发一次就生效」的开关型指令，`enable:0` 即可。
**输入法与屏幕录制是「等回包」型**：页面发指令后 `bind` 等 native 回 `{result:1}`，
光发 `enable:0` 不够，见 [学习通输入法提示](/guide/exam-input-method)。
:::

::: tip 边界
`enabled: 0` 只能让 App 的 `o()` 这一路上报停下；`onChanged` 那一路上报不受 `enabled` 控制，
要彻底停掉需要看方案二的改包处理。
:::

## 方案二：改包，让 App 忽略指令（更彻底）

抓拍类指令被忽略后，网页再发也不会生效；生命周期上报则需要额外清空 `onChanged`（见下）。

### 关闭抓拍 / 小窗检测

目标：`CLIENT_SNAPSHOT` 的桥类，清空 `execute`：

```
.method public execute(Ljava/lang/String;)V
    .locals 0

    return-void
.end method
```

### 关闭生命周期 / 切屏上报

目标：`CLIENT_WEB_LIFECYCLE` 的桥类。该类有三段逻辑：

- `execute(String)`：解析并保存 `enabled`（默认 0）；
- `o()`：只有 `enabled == 1` 时才发送；
- `onChanged(...)`：**不读** `enabled`，直接发送 `status=20` 的生命周期事件。

所以只清空 `execute` 只能停掉 `o()` 这一路，切屏上报仍会走 `onChanged`。
要全部停掉，两个方法都清空（方法名以实际反编译为准）：

```
.method public execute(Ljava/lang/String;)V
    .locals 0

    return-void
.end method
```

```
.method public onChanged(Laij;)V
    .locals 0

    return-void
.end method
```

（`onChanged` 的参数类名每版不同，按方法上的 `@Subscribe` 注解和 `status` 字符串确认即可。）

::: tip 先确认所有推送路径
部分协议不只由页面指令触发：系统事件或生命周期回调也可能直接向页面 `trigger` 同名协议（输入法状态、生命周期事件都是例子）。
清空 `execute(String)` 之前，先看处理类里还有没有其它方法在发同名消息；否则切后台再回来、系统状态变化时仍会被触发。
运行时 hook 如何同时覆盖入口与状态源头，见 [StudyHooks 文档站 · 方案原理](https://qcxs.github.io/study_hooks/how-it-works)。
:::

### 版本对照

| 指令 | 6.7.4 | 7.0.6 |
|---|---|---|
| `CLIENT_SNAPSHOT` | `…jsprotocal.common.f1` | `xsg` |
| `CLIENT_WEB_LIFECYCLE` | `…jsprotocal.web.z` | `rej` |

类名每版都会被混淆，**不要记类名**，统一用字符串 `CLIENT_SNAPSHOT` / `CLIENT_WEB_LIFECYCLE` 搜桥类，
确认类上有 `@JavascriptInterface(name = "...")` 注解，再清空它的 `execute`。

## 边界

- 只影响 App 端的这几路指令；老师端看录像、平台侧行为分析等无法绕过；
- 不要清空整个桥基类，其他业务（文件、支付、扫码等）也走 JSBridge；
- 页面自身可能做前端校验（如失焦计数），JS 方案里把 `closeMonitor` 放在页面加载后尽早执行；
- 清空 `execute` 会让「等回包」的指令永远收不到回包，输入法/录屏这类要按对上页面的 `trigger`。
