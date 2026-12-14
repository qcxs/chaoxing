---
description: 学习通 JSBridge 协议与 CLIENT_* 指令全集：postNotification/bind/trigger 的语义、H5 与 native 双向通知表，以及如何按字符串定位桥类。
---

# 桥协议与 `CLIENT_*` 指令全集

## 1. 桥对象

网页侧的桥全局名是 `jsBridge`（小写 j），语义很固定：

```js
context.jsBridge = new JSBridge();

postNotification(name, userInfo)   // H5 → native
  android: androidjsbridge.postNotification(name, JSON.stringify(userInfo))
  ios:     bridgeCall('jsbridge://PostNotificationWithId-' + id)

bind(name, cb)                     // H5 注册回调
trigger(name, userInfo)            // native 回调 H5 时用这个
setDevice(device)                  // 决定走 android 还是 ios 分支
```

`DOMContentLoaded` 时会发一次 `jsbridge://NotificationReady` 并 `trigger('jsBridgeReady')`。
**关键点**：`device` 决定了走哪条分支，默认值如果是 `ios`，在 Android WebView 里会直接失效 ——
这是考试页「点开始没反应」的常见根因。

## 2. H5 → native

```text
CLIENT_AUDIO_CONTROL              CLIENT_AUDIO_PLAYER            CLIENT_AUDIO_STATE
CLIENT_BARCODE_SCANNER            CLIENT_CUSTOM_MENU             CLIENT_DISPLAY_MESSAGE
CLIENT_EDITOR_A_PANNEL_STATUS     CLIENT_EDITOR_CHANGE_MEDIA_TITLE
CLIENT_EXIT_LEVEL                 CLIENT_OPEN_ATTACHMENT         CLIENT_OPEN_NOTE_DETAIL
CLIENT_OPEN_RES                   CLIENT_OPEN_URL                CLIENT_PREVIEW_IMAGES
CLIENT_SHOW_PETAL                 CLIENT_SHOW_RESOURCE_QR_CODE   CLIENT_SPEECH_RECOGNIZER
CLIENT_STU_CURRICULUM_DETAIL      CLIENT_TEA_CURRICULUM_DETAIL   CLIENT_TRANSFER_INFO
CLIENT_UPLOAD_MEDIA_DATA          CLIENT_WEB_BOUNCES            CLIENT_WEB_EXTRAINFO
```

## 3. native → H5

```text
CLIENT_AUDIO_STATE                CLIENT_BARCODE_SCANNER
CLIENT_EDITOR_CHANGE_MEDIA_TITLE  CLIENT_OPEN_URL
CLIENT_PREVIEW_IMAGES             CLIENT_REFRESH_EVENT
CLIENT_WEB_EXTRAINFO
```

## 4. 考试相关指令

| 指令 | 方向 | 作用 |
|---|---|---|
| `CLIENT_SNAPSHOT` | H5 → native | 定时抓拍 / 小窗检测 |
| `CLIENT_WEB_LIFECYCLE` | H5 → native | 前后台、切屏等生命周期上报 |
| `CLIENT_FACE_COLLECTION` | H5 → native | 人脸采集 |
| `CLIENT_EXAM_LIVE_CONTROL` | H5 → native | 考试直播 / 摄像头控制 |
| `CLIENT_MONITOR_TOP_VIEW` | H5 → native | 悬浮窗检测 |
| `CLIENT_LIMIT_KEYBOARD` | H5 → native | 输入法限制（含 `enableGuide`） |
| `CLIENT_SCREEN_MONITOR_STATUS` | H5 → native | 屏幕录制状态 |
| `CLIENT_FORM_SIGN` | H5 → native | 请求端侧签名，native 算完回调页面 |

前六条的关闭方式（JS 与改包两条路）见 [考试脱控](/guide/exam-control)；
`CLIENT_LIMIT_KEYBOARD` 的回包要求见 [学习通输入法提示](/guide/exam-input-method)；
`CLIENT_FORM_SIGN` 见 [进考试：三道门](/guide/exam-enter)。

## 5. 怎么定位桥类

类名每版都混淆，**不要记类名**，统一按字符串搜：

1. 全局搜 `CLIENT_SNAPSHOT` 这类指令名；
2. 在当前结果里找 `@JavascriptInterface(name = "…")` 注解所在的类；
3. 该类就是这条指令的桥，`execute(String)` 是入口。

两个版本的对照（仅作参考，仍以字符串定位为准）：

| 指令 | 6.7.4 | 7.0.6 |
|---|---|---|
| `CLIENT_SNAPSHOT` | `com.chaoxing.mobile.webapp.jsprotocal.common.f1` | `xsg` |
| `CLIENT_WEB_LIFECYCLE` | `com.chaoxing.mobile.webapp.jsprotocal.web.z` | `rej` |

## 6. 边界

- 不要把桥基类整体清空，文件、支付、扫码等业务都走 JSBridge；
- 指令表来自某一版本的 assets，版本间可能增减，按字符串搜最稳；
- 桥只负责页面与 App 的通信，服务端侧的上报与判分不在这条链路上。
