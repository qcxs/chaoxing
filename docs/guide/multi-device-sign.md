# 一机多签

帮助同学签到时，常常发现不能在一台手机上多次签到。原因是网页把**设备标识**一起提交给了服务器，
服务器据此判断「这台设备已经签过」。让设备标识每次都不同即可。

## 原理

签到页通过 JSBridge 向 App 要设备标识：

```
网页 → JSBridge(CLIENT_DEVICE_FLAG)
        └─ 桥类 execute(value)
             ├─ kzb.l()：取设备标识（OAID / 设备 ID）
             ├─ 为空或全 0 时用 bp0.d() 兜底
             └─ J(uniqueId)：把标识回传给网页
```

网页拿到后作为 `deviceCode` 提交，服务器用它判断「同一设备是否已经签到」（具体规则在服务端，客户端看不到）。
把回传值换成随机串，每次签到看起来都是「新设备」。

## 修改

目标：`CLIENT_DEVICE_FLAG` 桥类的 `J(String uniqueId)`（7.0.6 为 `zu4`，classes11）。
在方法开头用随机 UUID 覆盖参数：

```
.method public final J(Ljava/lang/String;)V
    .registers 5

    invoke-static {}, Ljava/util/UUID;->randomUUID()Ljava/util/UUID;

    move-result-object p1

    invoke-virtual {p1}, Ljava/util/UUID;->toString()Ljava/lang/String;

    move-result-object p1

    # 下面保持原方法内容
```

这样每次调用 `J` 都会把真实的设备标识替换成新的随机值，再回传网页。

| 版本 | 类 | 所在 dex |
|---|---|---|
| 7.0.6 | `zu4` | classes11 |
| 6.7.4 | `ip.b`（不在 `jsprotocal` 包下） | classes8 |

定位方法：搜索字符串 `CLIENT_DEVICE_FLAG`，确认类上有 `@JavascriptInterface(name = "CLIENT_DEVICE_FLAG")`，
改它的 `J(String)`（6.7.4、7.0.6 同名）。

## 验证

连续两次签到，服务器不再提示「同一设备已签到」；抓包可以看到 `deviceCode` 每次都不同。

## 注意

- **只建议在签到场景使用**。设备标识变化可能影响风控、推送绑定、设备锁等功能；
- 不要直接改 `kzb` / `bp0` 这类全局设备信息提供者，否则统计、推送、广告 SDK 都会拿到随机设备号；
- 网页侧可能还有账号维度的限制，随机设备号不能解决所有重复签到限制。

::: details 旧做法（存档）
搜索 `CLIENT_DEVICE_FLAG`，找到包含该特征的方法，新增一个 `randomS()` 方法，
再把原调用改成调用 `randomS()`。

![](/images/multi-device-sign/Pasted%20image%2020251230161200.png)

![](/images/multi-device-sign/Pasted%20image%2020251230161428.png)

![](/images/multi-device-sign/Pasted%20image%2020251230162003.png)

![](/images/multi-device-sign/Pasted%20image%2020251230161937.png)

效果与上面的 UUID 方案一致；UUID 方案不用新增方法，寄存器也更好控制。
:::
