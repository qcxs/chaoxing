---
description: 学习通 UA 生成规则：schild 算法、salt、suffix 字段、agentCode 版本对照与自检方法，可离线复现任意机型与版本的合法 UA。
---

# UA 生成规则

::: tip 结论
UA 是**客户端本地拼出来的**：把 `(schild:` + salt + `)` + 版本后缀做一次 MD5，再把 salt 原地换成哈希结果。
salt 在 6.2.3 / 6.7.2 / 7.0.6 三代里完全一致，公式可离线复现；服务端只校验 `schild` 是否符合这套算法。
:::

## 1. 公式

```text
buf   = "(schild:" + SALT + ")" + suffix
hex   = MD5(buf)                       # 32 位小写
crypt = "(schild:" + hex + ")" + suffix
ua    = http.agent + " " + crypt
```

- `SALT = ipL$TkeiEmfy1gTXb2XHrdLN0a@7c^vu`（32 字节 ASCII）
- **最容易踩的坑**：参与哈希的不是 `suffix + salt`，而是把 salt 连同 `(schild:` `)` 这两个外壳字面量一起塞进去。
  按 `suffix+salt` 试任何组合都对不上，差的就是这几个字符。

`suffix` 有两代格式：

```text
# 6.x / 7.x
" (device:<MODEL>) Language/<locale> <pkg>/ChaoXingStudy_<tag>_<versionName>_android_phone_<versionCode>_<agentCode> (<channel>)_<uniqueId>"

# 4.7.x 及更早（没有 schild，也没有 device/locale 前缀）
" <pkg>/ChaoXingStudy_<tag>_<versionName>_android_phone_<versionCode>_<agentCode> (<channel>)_<uniqueId>"
```

## 2. 字段来源

| 字段 | 来源 | 备注 |
|---|---|---|
| `http.agent` | `System.getProperty("http.agent")` | 由设备与 ROM 决定，形如 `Dalvik/2.1.0 (Linux; U; Android 13; <机型> Build/<buildId>)` |
| `MODEL` | `Build.MODEL` | 与 UA 里的 `device:` 保持一致 |
| `locale` | `Language/` + Locale | 新版带 `#Hans`，如 `zh_CN_#Hans` |
| `pkg` | `PackageInfo.packageName` | `com.chaoxing.mobile` |
| `tag` | 混淆类里的常量 | 长期是 `3` |
| `versionName` / `versionCode` | `PackageInfo` | 必须成对，不能两端混搭 |
| `agentCode` | **构建常量**，不是版本推导 | 见下表 |
| `channel` | `DEBUG‖IS_BETA ? @Azeroth : @Kalimdor` | 正式版是 `@Kalimdor` |
| `uniqueId` | 设备侧生成的 32 hex | 服务端不校验它和账号的绑定 |

### agentCode 对照

| 版本 | versionCode | agentCode |
|---|---|---|
| 4.7.3.44 | 10301631 | 53 |
| 6.7.2 | 10936 | 311 |
| 7.0.2 时代 | — | 264（旧值） |
| 7.0.6 | 10997 | **343** |
| 7.0.7 | 10998 | 343 |

`agentCode` 是编译进包的常量（7.0.6 里由 `on0.g() → fdh.a()` 返回 `0x157 = 343`），
**不要拿 versionCode 或 versionName 去推**。它同时是考试版本门的判据，`agentCode ≥ 340` 会要求端侧签名，
见 [进考试：三道门](/guide/exam-enter)。

## 3. 自检

拿到任意一条真机 UA，按公式重算再比对即可。示例值均为占位，不对应真实设备：

```python
import hashlib

SALT = "ipL$TkeiEmfy1gTXb2XHrdLN0a@7c^vu"

def crypt_ua(http_agent: str, suffix: str) -> str:
    buf = f"(schild:{SALT}){suffix}"
    hexd = hashlib.md5(buf.encode()).hexdigest()      # 32 位小写
    return f"{http_agent} (schild:{hexd}){suffix}"     # 只把 salt 换成 hex

suffix = (" (device:<机型>) Language/zh_CN "
          "com.chaoxing.mobile/ChaoXingStudy_3_7.0.6_android_phone_10997_343 "
          "(@Kalimdor)_<32位hex>")

print(crypt_ua("Dalvik/2.1.0 (Linux; U; Android 13; <机型> Build/<buildId>)", suffix))
```

真机 UA 长这样（哈希已隐去）：

```text
Mozilla/5.0 (Linux; Android 13; <机型> Build/<buildId>; wv) AppleWebKit/537.36 ... Mobile Safari/537.36 (schild:<32位hex>) (device:<机型>) Language/zh_CN com.chaoxing.mobile/ChaoXingStudy_3_7.0.6_android_phone_10997_343 (@Kalimdor)_<32位hex>
```

## 4. 边界

- 服务端**只校验 `schild` 是否由正确算法产生**，不校验 `uniqueId` 与账号的绑定，也不校验机型真实性；
- 因此自造 UA 能过的是「端别门」（考试端只允许手机/电脑、章节视频上报要手机 App 档），
  过不了端侧签名与会话绑定，见 [进考试：三道门](/guide/exam-enter)；
- 改 UA 不影响服务端侧的监控上报与版本下限策略，`agentCode` 低于版本门会直接吃「访问异常」；
- WebView 里用的是浏览器形态（带 `Mozilla/5.0 … wv`），HTTP 客户端用的是 `Dalvik/…` 形态，两者不要混用。

::: warning 常见错误
1. 用 `suffix + salt` 做哈希 → 永远对不上；
2. 哈希结果取大写或带 `-` → 服务端不认；
3. `agentCode` 按版本号猜 → 版本门直接拒；
4. `versionCode` 取 7.0.6、`agentCode` 取 6.7.2 → 混搭，任何一端都过不了。
:::
