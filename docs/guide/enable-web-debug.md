# 默认开启网页调试

::: tip 结论
`WebView.setWebContentsDebuggingEnabled(true)` 是**进程级静态开关**，设置一次后所有 WebView 都能被
`chrome://inspect` 附加。在网页容器初始化时插一行静态调用即可。
:::

## 原理

App 里作业、考试、资料等页面由 `WebAppViewerFragment` 承载，它内部创建了 WebView。
调试开关和单个 WebView 无关：它修改的是 WebView 全局配置，越早调用越好，
只要在 WebView 创建之前执行就能生效。

`WebAppViewerFragment.initView(View)` 在视图创建阶段执行一次，是稳定的插入点。

## 修改

目标类：`com.chaoxing.mobile.webapp.ui.WebAppViewerFragment`（类名未混淆）。

在该类视图初始化方法（7.0.6 为 `initView`；6.7.4 方法名被混淆，找创建 WebView 的那个方法即可）开头插入：

```
const/4 v0, 0x1
invoke-static {v0}, Landroid/webkit/WebView;->setWebContentsDebuggingEnabled(Z)V
```

插入后方法要有空闲寄存器；如果 MT 提示寄存器不足，把方法头的 `.locals` 加 1。

| 版本 | 所在 dex |
|---|---|
| 6.7.4 | classes8 |
| 7.0.6 | classes11 |

## 验证

1. 手机开启 USB 调试并连接电脑；
2. 电脑 Chrome 打开 `chrome://inspect`（Edge 为 `edge://inspect`）；
3. 打开 App 的网页页面，列表里会出现对应 WebView，点击 inspect。

## 注意

- 只对 WebView 页面有效，原生页面不在列表里；
- 正式包（非 debuggable）同样可以这样开启；
- 调试完建议还原，开着会略微增加被检测的面。

::: details 旧做法（存档）
导航切换为字符串，过滤 `java`，在方法开头粘贴上面的两行。

![](/images/custom-js/Pasted%20image%2020251230160910.png)

![](/images/custom-js/Pasted%20image%2020251230161002.png)

与上面相同，只是原文没有解释这个开关是进程级的、必须早于 WebView 创建。
:::
