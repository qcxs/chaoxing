# AI 参考：重打包修复（机器可读）

> 面向自动化/LLM 检索的结构化事实与操作规范。人类阅读请看 [脱壳修复](/guide/unpack-repair)。
> 所有数值基于官方 6.7.4 / 7.0.6 包实测；版本变化后必须用 `tools/repack/scan_shell_exit.py` 重新测量，不要沿用旧数字。

## 1. 目标与判定

- 输入：官方原包 `original.apk`、脱壳产物 `DumpDex/classes2..N.dex`、可签名 keystore。
- 输出：可安装、能冷启动进入登录页、温启动 pid 稳定、`exit-info` 无 `EXIT_SELF` 的 APK。
- 包名：`com.chaoxing.mobile`；启动 Activity：`com.chaoxing.mobile/.activity.SplashActivity`；
  成功标志：`topResumedActivity = .../.study.account.LoginActivity`。

## 2. 固定事实（版本相关，需实测复核）

| 项 | 6.7.4 | 7.0.6 |
|---|---|---|
| versionCode | 10940 | 10997 |
| minSdk / targetSdk | 21 / 30 | 23 / 31 |
| 真实 dex | classes2..12 | classes2..14 |
| AppApplication 所在 dex | classes5 | classes8 |
| AppApplication 父类 | `Landroid/app/Application;` | 混淆类（如 `Ltf4;`，在 classes12） |
| 带壳 so 数（含 exit_group 桩） | 79 | 82 |
| 删 DexHelper 后实际 patch 数 | 78 | 81 |
| 壳段之外的 exit(93) | 1（`libagora-rtc-sdk.so`，勿改） | 1（同上） |
| 原厂签名证书 SHA-1 | 两版一致，用 `apksigner verify --print-certs` 复核 | 同左 |

壳自检常量（so 内明文字符串）：

- `/proc/self/maps`、`/proc/self/cmdline`
- 标记片段：`__b_a_n_g_` + `c_l_e__che` + `ck1234567_`（拼接为 30 字节标记）
- 包名模板：`__p_k_g_n_a_m_e__`
- 壳内 syscall 桩表：`openat(56) close(57) read(63) writev(64) exit_group(94) munmap(215) mmap(222) mprotect(226)`

## 3. 流程（严格顺序）

1. 保留原包 `classes.dex`（壳，17 个类：12 个 `ARouter$$*` + secneo 壳类），不得被 dump 版覆盖。
2. 修补二进制 `AndroidManifest.xml`：
   - `com.secneo.apkwrapper.AW` → `com.chaoxing.mobile.AppApplication`
   - `com.secneo.apkwrapper.AP` → `androidx.core.app.CoreComponentFactory`
   - 删除 `<provider android:name="com.secneo.apkwrapper.CP">` 整段
   - 可选：`android:debuggable="true"`（调试，发布可去）
3. 删除条目：`lib/arm64-v8a/libDexHelper.so`、`lib/arm64-v8a/libDexHelper-x86.so`、`assets/meta-data/*`。
4. 签名校验：注入 Killer（`bin/mt/signature/*`）到 AppApplication 同 dex，并改父类链：
   - 父类为 `android.app.Application`：`AppApplication extends KillerApplication485`。
   - 父类为混淆类 `X`：`KillerApplication485 extends X`，且需把 Killer 构造里的
     `Application.<init>()` 改为 `X.<init>()`，再 `AppApplication extends KillerApplication485`。
   - 不变量：AppApplication 与 Killer 在**同一个 dex**；Killer 无 `attachBaseContext/onCreate` 覆写。
5. 壳退出处理：对 `lib/**/*.so` 执行 `patch_shell_exit`。
6. 打包：原压缩方式（`--keep-compress`）、`resources.arsc` 强制 STORED、原包条目顺序不变，
   `classes2..N` 追加在末尾。
7. `zipalign -p 4` → `apksigner sign`（v1+v2）。
8. 安装并验证（见第 5 节）。

## 4. patch_shell_exit 规范

```
输入: ELF64 LE .so 字节
1) 解析 PT_LOAD，取最后一个 PF_X 段 (off, filesz, vaddr)
2) 在该段内搜索:
     c8 0b 80 d2 01 00 00 d4   # mov x8, #0x5e ; svc #0
     c8 0b 80 52 01 00 00 d4   # mov w8, #0x5e ; svc #0
3) 命中且 (vaddr + i - off) % 4 == 0 时，把 svc（i+4..i+8）写成 1f 20 03 d5 (nop)
不变式:
  - 不触碰其它 PT_LOAD（原始代码段），尤其不要改 exit(93) 的 a8 0b 80 d2 01 00 00 d4
  - 非 ELF / 32 位 / 大端：跳过并计数 0
```

判定依据：壳段内 `exit_group` 桩数量 > 0 ⇒ 该库必须处理；代码段内的 `exit_group`/`exit(93)`
不属于加固壳，需人工确认后再决定。

## 5. 机器可判定的验证

```bash
adb shell am start -n com.chaoxing.mobile/.activity.SplashActivity
# 冷启动：清数据后首次启动，点“同意”
adb shell pm clear com.chaoxing.mobile
# 登录页（字符串匹配）
adb shell dumpsys activity activities | grep topResumedActivity   # 期望含 .study.account.LoginActivity
# pid 稳定：间隔 12s 两次取 pid，必须相同
adb shell pidof com.chaoxing.mobile
# 非自杀退出：不得出现 reason=1 (EXIT_SELF)
adb shell dumpsys activity exit-info com.chaoxing.mobile
# 无崩溃 / 无自退出
adb logcat -d | grep -E 'FATAL|exited cleanly'
# 签名校验生效
adb logcat -d | grep 'encrypt-jni'   # 期望“验证通过”
```

温启动：`am force-stop` 后直接 `am start`（不点同意），连续 3 次，每次 pid 不变且
`topResumedActivity` 回到 `LoginActivity`。

## 6. 失败 → 原因 → 处置

| 观察 | 原因 | 处置 |
|---|---|---|
| 启动数秒内进程消失；`EXIT_SELF/0`；`exited cleanly (0)` | 加固壳自检失败，调用 `exit_group(0)` | 执行 `patch_shell_exit`；确认扫描结果壳段计数为 0 |
| 只处理个别库后仍秒退 | 多个 so 各自带壳、独立自检 | 必须处理全部带壳 so，不能挑库 |
| 冷启动成功，再次打开卡启动页、pid 反复变化 | raw 资源被重新压缩 | `--keep-compress` + `zipalign -p 4` |
| `INSTALL_PARSE_FAILED` | `resources.arsc` 被压缩或未 4 字节对齐 | 强制 STORED，`zipalign -p 4` |
| 启动即 FATAL，栈在 `Application.<init>/onCreate` | Manifest 类名错误 / Killer 父类链断 / 缺类 | 复核第 3 节第 2、4 条 |
| `encrypt-jni: 验证失败` | Killer 未注入或未继承 | 检查 AppApplication 的 `.super` 与 dex 归属 |
| 卡启动页但 pid 不变、无 FATAL | 网络或 SDK 初始化阻塞，非壳问题 | 抓 logcat / 主线程栈 |

## 7. 禁止项

- 不要用 apktool 反编译后回编 `AndroidManifest.xml`（会破坏二进制结构）。
- 不要删除壳 `classes.dex`（ARouter 路由表在其中）。
- 不要统一重压缩所有条目（见上表 raw 资源问题）。
- 不要整类置空 SDK（如 `z.*`），会造成后续空指针；只改具体方法或返回值。
- 不要为「绕过」而禁用 `exit(93)` 等业务退出路径：`patch_shell_exit` 只处理壳段 `exit_group`。
- 不要把调试探针的调用留在最终 dex 中（类可保留，调用必须删）。

## 8. 工具接口（仓库内 `tools/repack/`）

> 文档站不包含脚本文件。脚本在源码仓库：
> <https://github.com/qcxs/chaoxing/tree/master/tools/repack>
> （克隆后为仓库根目录下的 `tools/repack/`，以下命令均在仓库根执行）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `repack.py` | 打包：删残留 + 换 Manifest + 追加 dex + 壳 patch + 压缩策略 | `--src` `--dump` `--manifest` `--out` `--dex-override N=path` `--replace ENTRY=path` `--drop ENTRY` `--patch-shell-exit` `--keep-compress` |
| `axml_patch.py` | 二进制 AXML 字符串替换 / 删 provider | `--src` `--out` `--replace OLD=NEW` `--drop-provider NAME` |
| `scan_shell_exit.py` | 统计各 so 的壳退出桩（壳段 / 代码段 / 对齐） | `位置参数：apk 或 so 目录`；壳段计数为 0 时返回码 1 |

标准调用：

```bash
python tools/repack/axml_patch.py --src AndroidManifest.xml --out AndroidManifest_patched.xml \
  --replace com.secneo.apkwrapper.AW=com.chaoxing.mobile.AppApplication \
  --replace com.secneo.apkwrapper.AP=androidx.core.app.CoreComponentFactory \
  --drop-provider com.secneo.apkwrapper.CP

python tools/repack/repack.py --src original.apk --dump DumpDex \
  --manifest AndroidManifest_patched.xml --out repaired.apk \
  --dex-override 8=classes8_patched.dex --patch-shell-exit --keep-compress

zipalign -f -p 4 repaired.apk repaired_aligned.apk
apksigner sign --ks my.keystore --out repaired_signed.apk repaired_aligned.apk
apksigner verify --print-certs repaired_signed.apk
```

## 9. 已知边界

- 仅在 Android 13（真机 arm64）与 Android 15（x86_64 + arm64 转译）验证过；
  其它系统版本、ABI、机型未验证。
- 登录后的业务页面未做回归，只验证到登录页与温启动稳定性。
- 7.0.6 `targetSdk=31`，在 Android 14/15 上的运行时行为未单独评估。
