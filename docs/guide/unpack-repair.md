---
description: 学习通 6.7.4 / 7.0.6 脱壳重打包完整流程：修 Manifest、过签名校验、屏蔽加固壳静默退出、保持压缩方式，附脚本与验证清单。
---

# 脱壳修复（重打包）

本页是 6.7.4 / 7.0.6 的完整修复流程：从脱壳产物出发，产出一个能正常启动、能进登录页的 APK。
每一步都有对应命令，跟着做即可；只想了解原理可以看 [AI 参考](/ai/repack) 或各步的「为什么」折叠块。

::: tip 版本说明
| 版本 | 额外要做的事 |
|---|---|
| 6.7.2 及更早 | 脱壳 + 改 Manifest + 删加固残留即可，见 [手动流程存档](/guide/unpack-repair-manual) |
| 6.7.4 / 7.0.6 | 在上面基础上还要：过签名校验、处理「启动几秒后静默退出」、保持压缩方式 |
:::

::: tip 相关
dex 分布、父类差异与混淆类名对照见 [版本差异对照](/guide/version-matrix)；
上机调试时注入被反调试打断，见 [加固与注入检测](/guide/anti-injection)。
:::

## 0. 准备

- **官方原包**：与脱壳产物同版本，用于保留壳 `classes.dex`、资源、原生库
- **脱壳产物**：`classes2.dex` 起的一堆真实代码 dex（`classes.dex` 是壳，单独保留）
- **工具**：Python 3.8+、Java（baksmali/smali）、Android SDK build-tools（`zipalign`、`apksigner`）、adb
- **签名**：任意自己的 keystore（本文用 debug keystore 演示）

所有脚本在仓库 `tools/repack/` 下，不依赖固定路径。

::: tip 脚本不在文档站里
本文档站只包含教程。脚本文件在源码仓库
[`tools/repack/`](https://github.com/qcxs/chaoxing/tree/master/tools/repack)，
请先 `git clone https://github.com/qcxs/chaoxing.git`，在仓库根目录执行下面的命令。
文件清单与下载方式见 [脚本与工具](/tools)。
:::

## 1. 整理脱壳产物

1. 官方包的 `classes.dex` 只有十几个类（12 个 `ARouter$$*` 路由表和加固壳类），**必须保留**，不要被 dump 版覆盖。
2. 其余 dump 出的 dex 依次重命名为 `classes2.dex`、`classes3.dex`……放到同一个目录（下文称 `DumpDex/`）。
3. 不需要用 apktool 反编译再回编，dex 直接按原字节放回。

> 快速自检：`python tools/repack/scan_shell_exit.py 原包.apk` 应该能跑通，说明环境和包都正常。

## 2. 修 AndroidManifest.xml

加固壳在 `<application>` 里挂了自己的类，要换成 App 自己的：

| 属性 / 节点 | 改成 |
|---|---|
| `android:name` | `com.chaoxing.mobile.AppApplication` |
| `android:appComponentFactory` | `androidx.core.app.CoreComponentFactory` |
| `<provider android:name="com.secneo.apkwrapper.CP" ...>` | 整段删除 |
| `android:debuggable` | 调试期可加 `true`，正式包建议去掉 |

直接改二进制 Manifest（不要用 apktool 反编译再回编，容易改坏）：

```bash
python tools/repack/axml_patch.py --src AndroidManifest.xml --out AndroidManifest_patched.xml \
  --replace com.secneo.apkwrapper.AW=com.chaoxing.mobile.AppApplication \
  --replace com.secneo.apkwrapper.AP=androidx.core.app.CoreComponentFactory \
  --drop-provider com.secneo.apkwrapper.CP
```

`AndroidManifest.xml` 从原包里取：

```bash
unzip -o original.apk AndroidManifest.xml
```

## 3. 删除加固残留

原包里这几样在脱壳后没有意义，必须删掉，否则壳会抢先接管启动流程：

```
lib/arm64-v8a/libDexHelper.so
lib/arm64-v8a/libDexHelper-x86.so
assets/meta-data/*
```

`repack.py` 默认就会删掉上面这些，不需要额外参数。

## 4. 过签名校验

App 会校验自己的签名，重签后必须让它读到「原厂签名」。

**方式 A：管理器一键处理（推荐手动路线）**

MT 管理器的「去除签名校验」（ApkSignatureKillerEx）即可，原理是运行时替换 `PackageInfo.signatures`。

**方式 B：脚本路线（可复现）**

1. 把 Killer 的 smali 目录（`bin/mt/signature/...`）注入到 **AppApplication 所在的 dex** 的反编译目录；
2. 改父类链：
   - 6.7.4：`AppApplication` 原本继承 `Landroid/app/Application;` → 改为继承 `Lbin/mt/signature/KillerApplication485;`
   - 7.0.6：`AppApplication` 的父类是一个混淆类（如 `Ltf4;`），**不要**直接改成 `Application`：
     - 让 `KillerApplication485` 继承该混淆类；
     - 把 Killer 构造函数里的 `invoke-direct {p0}, Landroid/app/Application;-><init>()V`
       改成 `invoke-direct {p0}, Ltf4;-><init>()V`；
     - 再让 `AppApplication` 继承 `KillerApplication485`。
3. 回编该 dex，用 `--dex-override N=xxx.dex` 放回（N 是该 dex 的编号：
   6.7.4 为 `5`，7.0.6 为 `8`，版本不同时以实际所在 dex 为准）。

::: details 为什么 7.0.6 要绕一层？
7.0.6 的混淆父类重写了 `onCreate`（主题、SharedPreferences、异常处理等）。
直接挂到 `Application` 上会丢掉这些逻辑，表现为启动异常或后续页面崩。
让 Killer 继承它、AppApplication 再继承 Killer，可以完整保留调用链。
:::

**验证**：启动后在 logcat 里应看到

```
E/encrypt-jni: 验证通过
```

出现「验证失败」说明 Killer 没生效或父类链改错。

## 5. 处理「启动几秒后静默退出」

**现象**：点了隐私同意后进程直接消失，没有崩溃弹窗、没有 FATAL 日志。

```bash
adb shell dumpsys activity exit-info com.chaoxing.mobile | head -20
# reason=1 (EXIT_SELF) subreason=0 (UNKNOWN) status=0
adb logcat -d | grep 'exited cleanly'
# I/Zygote: Process xxxx exited cleanly (0)
```

**原因**：包里 80 个左右的原生库都被加固壳包裹，壳在加载时读 `/proc/self/maps` 做自检；
第 3 步删掉 `libDexHelper` 之后它找不到要找的映射，于是调用内置的 `exit_group(0)` 自杀。

**修法**：把这些壳里 `exit_group` 的 `svc` 指令改成 `nop`，只影响壳、不影响业务代码：

```bash
# 只报告，不改文件
python tools/repack/scan_shell_exit.py original.apk

# 打包时自动处理（推荐）
#   --patch-shell-exit
```

`repack.py` 的处理规则（都写死在实现里，不需要你手改）：

1. 只处理 `lib/` 下的 `.so`；
2. 只处理**最后一个可执行 PT_LOAD**（壳追加段），原始代码段不碰；
3. 只替换 `mov x8/w8, #0x5e ; svc #0`（`exit_group`）的 `svc`，`exit(93)` 等其它退出路径保持原样；
4. 只认 4 字节对齐的真实指令，避免改到数据。

命中数量参考：7.0.6 约 **81** 个 so、6.7.4 约 **78** 个 so（构建日志会逐个打印 `patch-exit`）。

::: details 为什么 nop 掉还能正常跑？
壳的自检失败只负责「杀进程」，不影响后续解密。跳过这次退出后，壳照常把真实代码解压、
重定位出来，所以 App 能继续启动。
:::

## 6. 打包

一条命令完成：删残留 + 换 Manifest + 补真实 dex + 处理壳退出 + 保持压缩方式。

```bash
python tools/repack/repack.py \
  --src original.apk \
  --dump DumpDex \
  --manifest AndroidManifest_patched.xml \
  --out repaired.apk \
  --dex-override 8=classes8_patched.dex \
  --patch-shell-exit --keep-compress
```

| 参数 | 作用 |
|---|---|
| `--src` | 官方原包 |
| `--dump` | 脱壳产物目录，自动从 `classes2.dex` 起依次追加 |
| `--dex-override N=path` | 用打过补丁的 dex 替换第 N 个（Killer/父类链改过的那个；6.7.4 是 5，7.0.6 是 8） |
| `--manifest` | 第 2 步产出的二进制 Manifest |
| `--replace ENTRY=path` | 替换任意 zip 条目 |
| `--drop ENTRY` | 额外删除条目（默认已删 `libDexHelper*`、`assets/meta-data/*`） |
| `--patch-shell-exit` | 第 5 步：屏蔽壳的静默退出 |
| `--keep-compress` | 保留原包每个条目的压缩方式（**必须**，原因见下） |

::: warning 两个打包细节，漏了会出怪问题
1. **raw 资源必须保持不压缩**：统一用 DEFLATE 重压后，`res/raw/*` 无法以文件描述符打开，
   表现为首次能进、**再次打开时卡在启动页、进程反复重启**（`SoundPool.load` 抛
   `FileNotFoundException ... probably compressed`）。这就是 `--keep-compress` 的作用。
2. **`resources.arsc` 必须不压缩且 4 字节对齐**：脚本已强制 STORED，后面用 `zipalign -p 4` 保证对齐，
   否则 Android 11+ 安装直接报 `INSTALL_PARSE_FAILED`。
:::

## 7. 对齐、签名、安装

```bash
zipalign -f -p 4 repaired.apk repaired_aligned.apk
apksigner sign --ks my.keystore --out repaired_signed.apk repaired_aligned.apk
apksigner verify --print-certs repaired_signed.apk
```

安装（换签名过的话先卸载旧包）：

```bash
adb uninstall com.chaoxing.mobile
adb push repaired_signed.apk /data/local/tmp/app.apk
adb install -r -d /data/local/tmp/app.apk
# 部分机型（MIUI 等）不允许直接 install，可改用：
# adb shell su -c 'pm install -r -d /data/local/tmp/app.apk'
```

## 8. 验证

四条都满足才算成功：

| 检查 | 命令 | 期望 |
|---|---|---|
| 能进登录页 | `adb shell dumpsys activity activities \| grep topResumedActivity` | `LoginActivity` |
| 进程不重启 | `adb shell pidof com.chaoxing.mobile`（隔 12 秒再看） | pid 不变 |
| 不是自己退出 | `adb shell dumpsys activity exit-info com.chaoxing.mobile` | 无新的 `EXIT_SELF` |
| 无崩溃 | `adb logcat -d \| grep -E 'FATAL\|exited cleanly'` | 无输出 |

冷启动（清数据 → 启动 → 点同意）通过后，再做 **温启动 ×3**：`force-stop` 后直接启动，不点同意，
每次都应 2 秒内回到登录页且 pid 不变。

## 9. 常见问题

| 现象 | 首查 |
|---|---|
| 点同意后进程秒退，`EXIT_SELF/0` | 是否加了 `--patch-shell-exit`；用 `scan_shell_exit.py` 看壳桩数量 |
| 冷启动正常，再次打开卡启动页、pid 反复变 | 是否加了 `--keep-compress` |
| 安装报 `INSTALL_PARSE_FAILED` | `resources.arsc` 是否 STORED，`zipalign -p 4` 是否做了 |
| 启动即 FATAL，栈在 `Application.onCreate` | Manifest 两个类名、Killer 父类链、缺失类 |
| logcat 有 `encrypt-jni: 验证失败` | Killer 未生效，或 `AppApplication` 没继承到 Killer |
| 卡在启动页但 pid 不变 | 看 logcat 具体卡点（网络、SDK 初始化），不是壳的问题 |
| 首页 NPE 被杀 | 不要整类置空 SDK，只改具体方法或返回值 |

## 10. 命令速查

```bash
# 1) 取原包 Manifest 并修补
unzip -o original.apk AndroidManifest.xml
python tools/repack/axml_patch.py --src AndroidManifest.xml --out AndroidManifest_patched.xml \
  --replace com.secneo.apkwrapper.AW=com.chaoxing.mobile.AppApplication \
  --replace com.secneo.apkwrapper.AP=androidx.core.app.CoreComponentFactory \
  --drop-provider com.secneo.apkwrapper.CP

# 2) 扫描原包/成品包的壳退出桩
python tools/repack/scan_shell_exit.py original.apk
python tools/repack/scan_shell_exit.py repaired.apk

# 3) 打包
python tools/repack/repack.py --src original.apk --dump DumpDex \
  --manifest AndroidManifest_patched.xml --out repaired.apk \
  --dex-override 8=classes8_patched.dex --patch-shell-exit --keep-compress

# 4) 对齐 + 签名 + 校验
zipalign -f -p 4 repaired.apk repaired_aligned.apk
apksigner sign --ks my.keystore --out repaired_signed.apk repaired_aligned.apk
apksigner verify --print-certs repaired_signed.apk

# 5) 安装 + 观察
adb install -r -d repaired_signed.apk
adb logcat -c && adb shell am start -n com.chaoxing.mobile/.activity.SplashActivity
adb shell dumpsys activity exit-info com.chaoxing.mobile
```

## 旧手动流程（6.7.2 存档）

早期 6.7.2 用 MT 管理器在手机上手动完成：脱壳 → 改 Manifest → 删 `libDexHelper` 与 `assets/meta-data`，
当时没有壳自检问题。完整步骤保留在 [手动流程存档](/guide/unpack-repair-manual)，仅作参考。
