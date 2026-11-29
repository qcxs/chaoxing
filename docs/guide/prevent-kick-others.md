# 不挤别人下线（禁用 IM 登录）

::: warning 结论先说
这个修改并没有关掉什么「挤下线开关」。从代码看，它的真实作用是**让本机不登录环信 IM**：
不登录 IM，就不会触发环信的单设备互踢，所以别的设备不会掉线；代价是私聊等 IM 功能不可用。
:::

## 原理

登录后，聊天模块会拿 IM 账号的密文密码去解密，再登录环信：

```
ChatManager（7.0.6 混淆为 ce2；6.7.4 为 com.chaoxing.mobile.chat.manager.g0）
  └─ Encrypt.desDecrypt(1, imAccount.getPassword())   // native，DES 解密
       ├─ 结果为空  → 直接 return，不登录 IM
       └─ 结果正常  → EMClient.login(username, 解密后的密码)
```

而「您的账号已在其它设备登录」这套提示和自动退出，同样由 ChatManager 处理
（`onLogoutForAnotherDevice` → `im_already_logout` 弹窗 + 重新登录）。
也就是说，至少**被踢通知与退出这一段是走 IM 层的**。

因此，只要本机不登录 IM：

- 本机登录不会触发 IM 互踢，别的设备不会掉线（与原作者观察一致）；
- 本机也不会收到 IM 层的「已被其它设备登录」提示；
- 但本机收不到聊天消息、发不了私聊。

::: tip 边界
主站（HTTP 会话）是否另有服务端互踢，客户端代码里看不到，也无法修改；
这里能确定的是 IM 这条链路被断开了。
:::

## 修改（推荐：只改一个方法）

目标类：`com.chaoxing.libencrypt.Encrypt`（类名没有混淆，跨版本稳定）。
把 native 的 `desDecrypt(ILjava/lang/String;)Ljava/lang/String;` 改成直接返回 null：

```
.method public static desDecrypt(ILjava/lang/String;)Ljava/lang/String;
    .locals 1

    const/4 v0, 0x0

    return-object v0
.end method
```

改完 ChatManager 解密得到空值，就会跳过 IM 登录。

::: tip 不要顺手动 native_init
`native_init` 负责签名校验（logcat 里的 `encrypt-jni: 验证通过`）和环境检测。
配合去签名校验使用即可正常工作。旧教程把它一并删掉，会让这些校验整体失效，属于不必要的副作用。
另外 `desDecrypt(String,[B)[B]` 是纯 Java 的 DES 实现，也不要动。
:::

## 验证

- 登录后私聊入口 / 消息不可用（预期现象）；
- 另一台设备保持在线，不会弹「账号在其它设备登录」；
- logcat 里不再出现 IM 登录成功的相关日志。

## 代价与替代

- 私聊、群聊、消息推送等依赖 IM 的功能不可用；
- 如果你想要的是**自己被挤不下线**，应该改接收侧，见 [不理会下线](/guide/ignore-kickoff)；
- 环信是否允许多端同时在线由服务端配置决定，客户端没有可直接关闭的开关。

## 版本差异

| 项 | 6.7.4 | 7.0.6 |
|---|---|---|
| Encrypt 所在 dex | classes5 | classes13 |
| ChatManager | `com.chaoxing.mobile.chat.manager.g0` | `ce2`（包名被 R8 去掉） |
| 需要修改的地方 | `Encrypt.desDecrypt(ILjava/lang/String;)` | 同左 |

::: details 旧做法（存档，不推荐）
原教程：进入 `Encrypt`，删除 native 方法声明，再清空方法。

![](/images/multi-login/Pasted%20image%2020251230153930.png)

![](/images/multi-login/Pasted%20image%2020251230153955.png)

不推荐的原因：

1. 连 `native_init` 的签名 / 环境校验一起废掉了；
2. 描述成「阻止挤别人下线」，实际机制是「不登录 IM」，容易让人误判副作用；
3. 删除 native 声明后，调用方可能直接抛 `NoSuchMethodError`，不如返回 null 可控。
:::
