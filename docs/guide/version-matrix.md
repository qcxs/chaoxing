---
description: 学习通各版本差异对照：4.7.3.44 / 6.2.3 / 6.7.2 / 6.7.4 / 7.0.6 / 7.0.7 的壳、dex 分布、UA 字段、agentCode 与混淆类名对照。
---

# 版本差异对照

## 1. 版本总表

| 版本 | versionCode | agentCode | 加固 | 用途 |
|---|---|---|---|---|
| 4.7.3.44 | 10301631 | 53 | 无 | 老式 UA（无 `schild`）、签名库干净，但 Android 13 上没有可启动 Activity |
| 6.2.3（移动图书馆） | — | — | 无 | **最佳参考包**：`libsecuritylib.so` 可直接反编译，UA / 验签结论都出自这里 |
| 6.7.2 | 10936 | 311 | 梆梆 | 早期重打包验证 |
| 6.7.4 | 10940 | — | 梆梆 | 修复包已可稳定启动 |
| 7.0.6 | 10997 | **343** | 梆梆 | 当前主力，绝大多数结论基于它 |
| 7.0.7 | 10998 | 343 | 梆梆 | 与 7.0.6 共用 `agentCode`，细节尚未逐项反编译 |

::: tip 为什么强调 6.2.3
有壳包的 `libsecuritylib.so` 被加密，反编译看不到逻辑；6.2.3 是同族无壳包，
`salt`、`cryptUserAgent`、`verifyJsSign` 都能直接读。拿到结论后再回有壳包对字符串/常量即可确认通用。
:::

## 2. 6.7.4 与 7.0.6 的结构差异

| 项 | 6.7.4 | 7.0.6 |
|---|---|---|
| minSdk / targetSdk | 21 / 30 | 23 / 31 |
| 脱壳 dex | classes2..12（11 个） | classes2..**14**（13 个） |
| `AppApplication` 所在 dex | classes5 | **classes8** |
| `AppApplication` 父类 | `Landroid/app/Application;` | 混淆类 `Ltf4;`（重写了 `onCreate`） |
| 原厂签名证书 | 同一张 | 同一张 |
| Manifest 壳类 | `AW` / `AP` / `CP` | 相同 |
| `extractNativeLibs` | true | true |
| 壳退出桩（so 数量） | 约 78 | 约 81 |

父类差异直接影响注入签名 Killer 的方式，步骤见 [脱壳修复](/guide/unpack-repair) §4。

## 3. 混淆类名对照

| 对象 | 6.7.4 | 7.0.6 |
|---|---|---|
| 网页容器 | `com.chaoxing.mobile.webapp.ui.WebAppViewerFragment`（未混淆） | 同左 |
| 注入脚本方法 | `V9()` / `ea()` | `ea()` / `V9()` |
| `CLIENT_SNAPSHOT` 桥 | `…jsprotocal.common.f1` | `xsg` |
| `CLIENT_WEB_LIFECYCLE` 桥 | `…jsprotocal.web.z` | `rej` |
| 签名处理 | `ar2`（WebSignHelper） | `ar2` |
| `signToken` | `se4` | `se4` |
| `cid/sc` 提供者 | `ae4` | `ae4` |

**类名每版都会变，不要记**。统一按字符串定位：

- 桥类 → 搜 `CLIENT_SNAPSHOT` 等指令名，找 `@JavascriptInterface(name=…)`；
- 注入点 → 在网页容器类里搜 `javascript:`，找 `loadUrl("javascript:" + …)`；
- 签名 → 搜 `CLIENT_FORM_SIGN`，跟到调用 `webRequestSign` 的类。

## 4. UA 字段差异

| 项 | 4.7.x | 6.x / 7.x |
|---|---|---|
| `schild` | 无 | 有 |
| 前缀 | 无 | `(device:<MODEL>) Language/<locale>` |
| `locale` | 无 `#Hans` | 新版带 `#Hans` |
| `agentCode` | 53（4.7.3.44） | 311（6.7.2）/ 264（7.0.2 时代）/ 343（7.0.6、7.0.7） |

公式与字段说明见 [UA 生成规则](/guide/user-agent)。

## 5. 适配新版本的顺序

1. 脱壳 → 得到 `classes2..N.dex`（`classes.dex` 是壳，保留）；
2. 二进制修 Manifest（**不要** apktool 回编）：换 `AppApplication`、换 `appComponentFactory`、删 `secneo` provider；
3. 删 `libDexHelper*.so` 与 `assets/meta-data/*`；
4. 注入签名 Killer，按父类链决定是否要绕一层；
5. 打包时 `--patch-shell-exit` + `--keep-compress`；
6. `zipalign -p 4` → `apksigner` → 安装 → 冷启动 + 温启动 ×3 回归。

完整命令与验证清单见 [脱壳修复](/guide/unpack-repair)。

## 6. 已知的未知

- 7.0.7 只验证了「同一套 `agentCode` 与桥协议可用」，没有逐项反编译；
- `uniqueId` 的生成规则未还原（不影响伪造 UA，服务端不校验绑定）；
- 反爬阈值（`safefilter` / `antispider` / `invalid_verify`）未知，不要高频试验。
