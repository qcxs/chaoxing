# 去除更新提示

::: tip 结论
更新提示由一个「更新响应处理器」统一分发：证书更新、提示网页、全量更新弹窗、增量更新弹窗。
让它处理完证书后直接返回，就能一次去掉全部提示。旧教程清空的那个方法，其实就是它。
:::

## 原理

进入主界面时，`MainTabActivity.initData()` 会触发一次更新检查：

```
com.chaoxing.mobile.main.ui.MainTabActivity.initData()
  └─ UpdateManager.y(context).e(activity)        // UpdateManager 是混淆类
       └─ 请求更新接口
            └─ 回调 UpdateManager.a(ResponseData)  // 更新响应处理器
                 ├─ f(VersionInfo)                 安装 / 更新在线证书
                 ├─ ApkInfo.needTooltip == 1 → v()  打开更新提示网页
                 ├─ t(VersionInfo) → 全量包更新弹窗 UpgradeDialogFragment
                 └─ o(VersionInfo) → 增量包更新弹窗 UpgradeBetaDialogFragment
```

版本判定（`t` / `o`）：版本号按 `.` 分段逐段比较（`h(String[],String[])`），同版本或已忽略的版本返回 `false`。
两个更新弹窗都是 `setCancelable(false)`（不可取消）。

## 修改 A（推荐）：响应处理提前返回

在更新响应处理器里，`f()` 之后插入 `return-void`，保留证书更新，跳过全部提示：

```
invoke-virtual {p0, p2}, Lopi;->f(Lcom/chaoxing/mobile/settings/about/model/VersionInfo;)V

return-void
```

定位方法：搜索字符串 `检查版本升级失败`，它就在同一个方法的 `catch` 里。
7.0.6 该类为 `opi`，方法签名 `a(Lopi;Landroidx/fragment/app/FragmentActivity;Lcom/chaoxing/android/cxhttp/ResponseData;)V`。

## 修改 B：完全不请求（更彻底）

如果连更新接口都不想请求，可以把检查入口 `e(Landroidx/fragment/app/FragmentActivity;)V` 整体改成立即返回：

```
.method public e(Landroidx/fragment/app/FragmentActivity;)V
    .locals 0

    return-void
.end method
```

这样设置页里的「手动检查更新」（走 `w` / `x`）仍然可用，只是启动时不再自动检查。

| 方案 | 效果 | 代价 |
|---|---|---|
| A 响应提前返回 | 无任何更新提示，保留证书更新 | 仍会请求一次更新接口 |
| B 入口置空 | 连接口都不请求 | 跳过 `f()` 的在线证书更新 |

## 定位（跨版本）

混淆类名每个版本都会变，不要硬记。用下面这些**未被混淆的锚点**定位：

- 类名：`UpgradeDialogFragment`、`UpgradeBetaDialogFragment`
- 字符串：`检查版本升级失败`
- 模型：`com.chaoxing.mobile.settings.about.model.VersionInfo` / `ApkInfo`

已知版本：

| 版本 | 混淆后的类 | 所在 dex |
|---|---|---|
| 6.7.4 | `Lem/g;` | classes7 |
| 7.0.6 | `opi` | classes11 |

两个版本的类结构一致（`e / f / h / o / s / t / v / w / x` 同名方法），改法相同。

## 验证

本节结论来自反编译静态分析。要实测，可用 [proxypin](https://github.com/wanghongenpin/proxypin) 之类工具
把更新接口的响应改写成更高版本，再启动观察是否还弹更新框。

::: details 旧做法（存档）
搜索「检查版本升级失败」，进去直接清空方法。

![](/images/remove-update/Pasted%20image%2020251230163234.png)

能用，但有三个问题：

1. 会连带丢掉 `f()` 的在线证书更新；
2. 字符串位于 `catch` 块，版本变化后可能被挪走，容易清错方法；
3. 原文没有说明它到底关掉了什么，无法判断是否影响手动检查更新。
:::
