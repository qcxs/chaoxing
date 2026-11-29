# 去除开屏广告

::: tip 结论
开屏广告来自启动页依据本地运营配置构造的 `Ad` 对象。让它拿不到 `Ad`（返回 null），
启动页会走 App 自带的「无广告」分支直接进主页，不会空指针，也不会卡启动。
:::

## 原理

`SplashActivity` 在决定跳转前会取一次广告：

```
SplashActivity（7.0.6 classes8；6.7.4 classes5）
  ad = SplashViewModel.a(activity)
  if (ad != null && !ad.getSplashImageList(activity).isEmpty()) {
      O5(ad)      // 展示开屏广告
  } else {
      S5()        // 直接进主页
  }
```

`SplashViewModel.a(activity)` 内部通过 `to0.a(context)` 读取本地缓存的 `PromotionData`（运营配置），
再据此构造 `Ad`。所以把 `a()` 改成返回 null，就等于「这次没有广告可展示」——这是 App 自己写好的分支。

## 修改

目标类：`com.chaoxing.mobile.activity.SplashViewModel`（类名未混淆）。

把取广告的方法整体替换：

```
.method public a(Landroid/app/Activity;)Lcom/chaoxing/mobile/activity/Ad;
    .locals 1

    const/4 v0, 0x0

    return-object v0
.end method
```

| 版本 | 所在 dex |
|---|---|
| 6.7.4 | classes5 |
| 7.0.6 | classes8 |

## 注意

- 广告数据仍可能被后台预取（`to0` / `PromotionData`），这里只是不展示；
  想连请求都去掉需要再处理预取入口，影响面更大，不建议新手动；
- 只影响开屏广告，App 内的活动弹窗、banner 不走这条路径；
- 如果返回 null 后启动变慢，检查是否还有别的启动任务在等广告回调（正常不会）。

## 旧做法（存档）

原教程：`SplashActivity` 转 Java 搜索 `ad`，找到取广告的 `a()` 方法，让它返回 null。

![](/images/remove-splash-ad/Pasted%20image%2020251230154628.png)

![](/images/remove-splash-ad/Pasted%20image%2020251230154916.png)

结论与上面相同，只是当年没有写清楚为什么可以安全返回 null（null 分支就是 App 的「无广告」路径）。
