---
description: 学习通签名链原理：webRequestSign 的键排序与 asString 口径、RSA-1024/PKCS#1v1.5/SHA-256、verifyJsSign 验签、signToken 的 MD5 拼法，附自检方法。
---

# 签名链：webRequestSign / verifyJsSign / signToken

::: tip 结论
三个签名各有分工：`webRequestSign` 用**内置私钥**对页面数据签名（防伪造请求）；
`verifyJsSign` 用**内置公钥**验签（防伪造页面指令）；`signToken` 是 `cid/sc` 维度的会话签名（防重放）。
本篇只讲结构与口径，**不提供私钥与成品签名器**。
:::

## 1. webRequestSign

```text
① 取顶层 key，按字节序排序（std::less<std::string>）
② 拼成 key1 + asString(value1) + key2 + asString(value2) …
③ SHA-256 → RSA-1024 / PKCS#1 v1.5 私钥签名
④ base64（无换行），172 字符
```

原始实现里私钥不是加密存放，而是**明文 base64 只换了头尾**：

```c
out->replace(0,     7, a);   // 前 7 个字符换成 "MIICeAI"
out->replace(len-7, 7, b);   // 后 7 个字符换成 "JQ7VBIi"
```

换回来就是标准 PKCS#8 DER（解析出来是 RSA-1024，模数 128 字节）。
**这也是为什么不需要无壳包**：私钥是明文，只被 `deobfuscate` 换掉了首尾。

### 1.1 `asString()` 的精确口径

这一步错了，签名一定对不上，而且现象是「服务端只说签名错」。

| JSON 值 | 参与签名的文本 | 说明 |
|---|---|---|
| `"1"` / `"中文"` | `1` / `中文` | 字符串原样，UTF-8 |
| `1` / `123` / `-7` | `1` / `123` / `-7` | 整数，十进制无小数点 |
| `1.5` | `1.5` | |
| `0.1` | `0.10000000000000001` | `%.17g`，**不是** `0.1` |
| `1e10` | `10000000000.0` | `%.17g` 少了 `.`/`e` 时补 `.0` |
| `true` / `false` | `true` / `false` | |
| `null` | 空串 | `{"z":null}` 的待签串就是 `z` |
| 嵌套对象 / 数组 | 实现侧直接崩 | 不要这么传 |

键序按**字节序**，所以 `{"A":"1","a":"2"}` → `A1a2`（大写在前）。
入参顺序无所谓，native 会重新排序。

## 2. verifyJsSign

- RSA-1024 / SHA-256 验签，公钥在 APK 里（6.2.3 这类无壳包可以直接反编译取）；
- 用在 `jsbridgeSignal` 一类「native 校验页面指令」的场景；
- 和 `webRequestSign` 是同一套库里的两把不同密钥：**签名用私钥，验签用公钥**。

## 3. signToken

`CLIENT_FORM_SIGN` 回调里，页面最终拼的参数是：

```text
m = { data 的所有键值, paramToken, cxtime, cxcid }
signToken = md5( 排序"key+value"(m) + sc )
```

- 排序规则同 webRequestSign，但**只对顶层键**；
- 末尾直接追加 `sc`（32 hex），中间没有分隔符；
- `sc` 来自 `Account.getClientId() → decryptDeviceInfo(clientId)`，与登录会话绑定；
- 页面拿到后拼 `_csign=1&_cxcid&_cxtime&_signk(paramToken)&_signt(signToken)`。

完整链路见 [进考试：三道门](/guide/exam-enter)。

## 4. 自检方法

签名类工作只有一种可靠的验证方式：**拿已知输入 + 已知输出做对照**。

1. 从页面里取一条真实待签数据（`data` 字符串）和页面算出的 `paramToken`；
2. 用本地实现按上面的口径重算，逐字节比对 base64；
3. 不一致时，按这个顺序查：键排序是否按字节 → `asString` 是否 `%.17g` → base64 是否无换行 → 是否 SHA-256；
4. `signToken` 对齐的是页面请求里的 `signt`，差一位通常是 `sc` 取错（会话不同源）或键排序把大小写搞混。

::: warning 不要把私钥写进文档或仓库
私钥来自官方包，公开等于给所有人发签名器。需要验证时在本机提取、本机使用；
文档与示例只保留结构、口径和比对方法。
:::

## 5. 边界

- 签名只解决「请求像官方发的」，不改变服务端的数据校验与行为分析；
- `signConfig`（`jsbridgeSignal/domainLength/jsbridgeTime`）只用于 `CLIENT_*` 总闸验签，不参与 `start` 的签名；
- 端侧证书校验不过时（开代理、注入），native 会直接拒签，签名结果为空 —— 这也是抓包拿不到成功样本的原因。
