# 不理会下线

::: tip 结论
「您的账号已在其它设备登录」不是服务器弹的，是 App 的聊天模块收到事件后自己跳登录页。
把处理该事件的方法清空，App 就不会自动退出；但 IM 连接已经被服务端断开，聊天要等重新登录才能恢复。
:::

## 原理

登录取到 IM 账号后，`ChatManager` 会建立环信连接。当同一账号在另一台设备登录时，环信把当前设备踢下线，
`ChatManager` 收到事件后执行（7.0.6 日志里是 `onUserLoginAnotherDeviceWithDeviceName = ...`）：

```
ChatManager.xxx(deviceName)
  ├─ String.format("你的学习通账号于%s在%s设备上登录。……")
  ├─ LoginParams.create(提示文案)
  ├─ d7.b(context, loginParams)                    // 构造登录页 Intent
  ├─ study.account.a.C().B([Intent...])            // 清理会话 / 切换账号
  └─ vp2.a(context)                                // 收尾
```

另外，IM 登出后 App 还会请求一次 `onLogoutCheckProduct`；响应里的 `isIgnoreLogin` 不等于 1 时，
也会走到同一个方法。所以清空这一个方法，两条路径都会被忽略。

## 修改

把负责「另一设备登录」的方法清空：

```
.method public final N1(Ljava/lang/String;)V
    .locals 0

    return-void
.end method
```

| 版本 | 类 | 方法 | 所在 dex |
|---|---|---|---|
| 7.0.6 | `ce2`（`ChatManager`） | `N1(Ljava/lang/String;)V` | classes9 |
| 6.7.4 | `com.chaoxing.mobile.chat.manager.g0` | `E1(Ljava/lang/String;)V` | classes5 |

定位方法：搜日志字符串 `onUserLoginAnotherDeviceWithDeviceName`，或在提示文案
`你的学习通账号于` 所在的方法上翻到方法头。

## 效果与边界

- 不会再弹下线提示，也不会被自动切到登录页；
- 但 IM 会话已经被服务端断开：私聊、群消息在重新登录前不可用；
- 主站（HTTP 会话）是否仍被判定失效取决于服务端，客户端改不了；
- 如果两台设备都打这个补丁，可能互相「抢」IM 会话，表现为消息时断时续。

## 旧做法（存档）

原教程：搜索「登录」，常亮过滤后清空包含该字符串的方法。

![](/images/multi-login/Pasted%20image%2020251230154349.png)

做法结果与上面一致，但「登录」这个词太常见，容易清错方法。
建议用 `onUserLoginAnotherDeviceWithDeviceName` 或提示文案定位。
