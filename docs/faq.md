---
description: 学习通修改常见问题排错：启动秒退、卡启动页、安装失败、考试访问异常、输入法提示、粘贴限制、视频 403、注入即死的原因与首查项。
---

# 排错 FAQ

按「现象 → 首查 → 去哪看」查。多数问题都能用一条命令或一个字段定位，不要凭感觉改代码。

## 启动与安装

| 现象 | 首查 | 详见 |
|---|---|---|
| 点「同意」后进程秒退，`EXIT_SELF/0` | 打包时是否加 `--patch-shell-exit`；用壳退出桩扫描脚本看命中数 | [脱壳修复](/guide/unpack-repair) §5 |
| 冷启动正常，再次打开卡启动页、pid 反复变 | 是否加 `--keep-compress`；`res/raw` 被压缩会 `openRawResourceFd` 失败 | [脱壳修复](/guide/unpack-repair) §6 |
| 安装报 `INSTALL_PARSE_FAILED` | `resources.arsc` 是否 STORED；是否 `zipalign -p 4` | [脱壳修复](/guide/unpack-repair) §7 |
| 启动即 FATAL，栈在 `Application.onCreate` | Manifest 两个类名；Killer 父类链是否按要求绕了一层 | [脱壳修复](/guide/unpack-repair) §4 |
| logcat 有 `encrypt-jni: 验证失败` | Killer 未生效，或 `AppApplication` 没继承到 Killer | [脱壳修复](/guide/unpack-repair) §4 |
| 首页 NPE 被杀 | 不要整类置空 SDK，只改具体方法或返回值 | [版本差异对照](/guide/version-matrix) |

## 考试链路

| 现象 | 首查 | 详见 |
|---|---|---|
| 「访问异常（请升级学习通APP最新版本）」 | ①UA 的 `agentCode` 是否低于版本门 ②`cxcid/cxSecret` 是否为空 ③cookie 与 `clientId` 是否同源 | [进考试：三道门](/guide/exam-enter) |
| 抓到的 `start` 请求签名全空、`_signcode=3` | native 证书校验不过（开代理/注入），不是服务端判错 | [进考试：三道门](/guide/exam-enter) §2 |
| 提示「安全验证不通过，请重新验证」 | 复用了旧的 `captchavalidate`，验证码是一次性的 | [进考试：三道门](/guide/exam-enter) §5 |
| 提示「考试需选择使用学习通输入法」 | `CLIENT_LIMIT_KEYBOARD` 是否回了 `{result:1}` | [学习通输入法提示](/guide/exam-input-method) |
| 提示「只能录入不能粘贴!」 | 页面 UEditor 的 `beforepaste` 监听是否摘掉（查 `__allListeners`） | [解除粘贴限制](/guide/exam-paste) |
| 点「开始考试」完全没反应 | `jsBridge.device` 是否为 `ios`；`jsbridge://` 伪 iframe 会被拦 | [进考试：三道门](/guide/exam-enter) §1 |
| 提示「当前学习通版本过低」 | 页面里 `AppUtils.isNewVersionNew()` 的判定 | [进考试：三道门](/guide/exam-enter) §1 |
| 切屏仍被记录 | `CLIENT_WEB_LIFECYCLE` 的 `onChanged` 未清空（`enabled:0` 管不到它） | [考试脱控](/guide/exam-control) |

## 视频与进度

| 现象 | 首查 | 详见 |
|---|---|---|
| 快进后进度回滚 | `CourseDotRes.isRollbackStatus()` 是否返回 true | [章节视频快进](/guide/video-speedup) |
| 上报 403（`【9011】没有权限访问`） | UA 是否为手机 App 档 | [章节视频快进](/guide/video-speedup) |
| 上报 403，UA 已正确 | `duration`/`clipTime` 是否等于 status 的整数；是否多了 1 秒 | [章节视频快进](/guide/video-speedup) |
| 视频播不了、CDN 403 | 播放页的**源**是否为学习通域名（伪域名会被拒） | [章节视频快进](/guide/video-speedup) |

## 注入与调试

| 现象 | 首查 | 详见 |
|---|---|---|
| 一 attach 进程就消失，无日志 | `libmsaoaidsec.so` 的反调试（`_exit(0)`），不是加固壳 | [加固与注入检测](/guide/anti-injection) |
| 删了 so 后 `UnsatisfiedLinkError` | Java 侧有显式 `loadLibrary`，不能删文件 | [加固与注入检测](/guide/anti-injection) §2 |
| Frida 能 attach 但 hook 不生效 | agent 版本（某些 ROM 要 17.x）；是否注错进程 | [加固与注入检测](/guide/anti-injection) §4 |
| 注入后整机黑屏 / 软重启 | 注到了系统应用（`system_app` / `platform_app`），只注 `untrusted_app` | [加固与注入检测](/guide/anti-injection) §4 |
| 页面里点击无反应 | 很多点击是 jQuery `tap`，合成 click 会被吃掉；直接调页面入口函数 | [进考试：三道门](/guide/exam-enter) |
| 网页调试面板连不上 | `setWebContentsDebuggingEnabled(true)` 是否在 WebView 创建前调用 | [默认开启网页调试](/guide/enable-web-debug) |

::: tip 一般顺序
先看 `logcat` 和 `exit-info`，再看抓包里的关键字段（`_signcode` / `cxcid` / `sso_t`），
最后才动代码。签名类问题永远用「已知输入 + 已知输出」比对，不要靠猜。
:::
