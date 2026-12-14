---
description: 学习通加固与注入检测：一注入就死的根因是 libmsaoaidsec.so，为什么删 so 与改 _exit 都会崩，空壳 so 方案与 Frida 注入边界。
---

# 加固与注入检测

## 0. 现象

对学习通注入 Frida，进程在 0.3 秒内消失：**没有崩溃弹窗、没有 FATAL 日志**，
`dumpsys activity exit-info` 只留一条 `EXIT_SELF/0`。

## 1. 杀手不是加固壳

命中的是 `libmsaoaidsec.so`，不是梆梆的 `libencrypt`：

- 它靠 `INIT_ARRAY` 构造函数在库加载时执行；
- 扫 `/proc/self/maps`、线程名、`TracerPid`；
- 发现调试/注入痕迹就调 `_exit(0)` 自杀，连日志都不留。

对照组很好做：同样的注入手法打一个没有这支 so 的包，进程正常存活 —— 说明工具链没问题。

## 2. 两条「想当然」的路都不通

### 2.1 直接删掉 so → 必崩

```text
FATAL EXCEPTION: main
java.lang.UnsatisfiedLinkError: dlopen failed: library "libmsaoaidsec.so" not found
  at kzb.<clinit>(...)          ← 静态块里 System.loadLibrary("msaoaidsec")
  at com.chaoxing.mobile.e.k(...)  ← AppApplication.onCreate
```

Java 侧有显式 `loadLibrary`，删文件不等于关检测。

### 2.2 改 `_exit` 调用 → 变 SIGSEGV

把 `_exit` 的调用点改掉，退出路径会从「干净退出」变成崩溃，照样起不来。
**要改就改判定，不要改退出函数本身。**

## 3. 可用方案：换空壳 so

反编译后能看到，全包对这支 so 的引用只有一句 `System.loadLibrary("msaoaidsec")`，
**没有任何 native 方法声明**。它的全部作用就是那段反调试构造函数。
所以换成「合法 ELF + 有 `JNI_OnLoad` + 没有 `INIT_ARRAY`」的空壳即可：

```c
#include <jni.h>

JNIEXPORT jint JNI_OnLoad(JavaVM *vm, void *reserved) {
    return JNI_VERSION_1_6;
}
```

用 NDK 按 arm64-v8a 编出来（约 5 KB），替换包里的 `lib/arm64-v8a/libmsaoaidsec.so`，然后：

```bash
zipalign -f -p 4 app.apk app_aligned.apk
apksigner sign --ks my.keystore --out app_signed.apk app_aligned.apk
adb push app_signed.apk /data/local/tmp/app.apk
adb shell "pm install -r -d /data/local/tmp/app.apk"
```

| 项 | 结果 |
|---|---|
| `loadLibrary` | ✅ 成功（so 只有几 KB） |
| 冷启动 | ✅ 正常进启动页，无 `UnsatisfiedLinkError` |
| Frida attach | ✅ 存活，`open` / `android_dlopen_ext` hook 生效 |
| Java 能力 | ✅ 可调用 `SecurityLib` 一类 native 方法 |

代价：OAID 可能降级（`-sec` 那层没了），目前未观察到影响登录/课程/考试。
这是改过的包，装回去要重新装原版修复包。

## 4. Frida 的边界（比检测更要紧）

| 规则 | 原因 |
|---|---|
| 只注 `u:r:untrusted_app*` | 注入 `system_app` / `platform_app` 必 SIGSEGV（fault 0x58），目标进程直接崩 |
| 不用 16.x agent | 某些 ROM 上 16.7.19 的 agent 初始化就崩，换 17.10.0 |
| 用完就停服务 | 长时间挂着 frida-server，任何客户端都可能注错进程 |
| 不要注系统应用 | 设置、系统界面、输入法、天气等连环崩会把 `system_server` 拖进软重启，表现为**黑屏** |

注错系统应用的后果不是「这个应用崩了」，而是整机软重启 —— 这条比绕过检测重要得多。

## 5. 边界

- 空壳方案只解决「注入即死」，不解决证书校验（开代理/注入时 native 仍会拒签）；
- 版本升级后 so 结构可能变化，先确认 `loadLibrary` 与引用者是否还在，再决定换壳；
- 本篇只用于自己设备上的研究，不要分发改包成品。
