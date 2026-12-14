---
description: 手机端进考试的三道门：页面级桥、端侧签名（paramToken/signToken）、cxcid/sc 与会话同源；解释「访问异常（请升级学习通APP最新版本）」的真实成因与 SSO 换凭据流程。
---

# 进考试：三道门与「访问异常」

::: danger 警告
本篇只解释链路，不主张在真实考试中使用。切屏、抓拍、录屏、平台侧行为分析都不在可控范围内，
拿别人的会话只能证明链路，**不要提交真实试卷**。继续阅读即表示你已知晓并自行承担后果。
:::

## 0. 一句话

「访问异常（请升级学习通APP最新版本）」**通常不是版本问题**。手机端 `task-exam → phone/start`
要依次过三道门，任何一道不过，服务端都回同一张页：

```text
phone/start
 ├─ ① 页面级：device=android / 版本闸门 / 输入法限制      → 桥脚本或改包
 ├─ ② 端侧签名：paramToken + signToken(cxcid, sc)         → 缺 cid/sc 必死
 └─ ③ 会话一致性：cid/sc 必须与当前 cookie 会话同源        → 换会话必须重取
```

只修 ② 不够：拿别的会话的 `cid/sc` 来签，服务端照样回同一张错误页。

## 1. 第一道：页面级

| 卡点 | 现象 | 处理 |
|---|---|---|
| `jsBridge.device` 默认 `'ios'` | 点「开始考试」无反应（走 `jsbridge://` 伪 iframe，被 WebView 拦） | 切成 `android` |
| `AppUtils.isNewVersionNew()` | 提示「当前学习通版本过低」 | 让版本判断通过，或把 UA 的 `versionCode`/`agentCode` 提到当前版本 |
| `CLIENT_LIMIT_KEYBOARD` | 提示「考试需选择使用学习通输入法」 | 见 [学习通输入法提示](/guide/exam-input-method) |
| 页面自带 CXJSBridge | `device=android` 时直连 `androidjsbridge.postNotification`，绕过你的 shim | 包一层 `postNotification` 统一收口 |

## 2. 第二道：端侧签名

页面点「进入考试」后发 `CLIENT_FORM_SIGN`，native 侧按下面顺序处理：

```text
① 域名白名单 + https
② HTTPS 证书校验
     不过 → result=3（不签名）        ← 开代理 / hook 时踩的就是这里
③ paramToken = webRequestSign(data)
   cxcid / sc = Account.getClientId() → decryptDeviceInfo(clientId)
   signToken  = md5(排序"key+value"(data ∪ paramToken ∪ cxtime ∪ cxcid) + sc)
④ 回调 window[funckey](cxcid, cxtime, paramToken, signToken, 1, checkCount, extra)
```

页面拿到后拼 `start?...&cxcid&cxtime&signk(paramToken)&signt(signToken)&_signcode…`。
算法细节见 [签名链](/guide/sign-chain)。

::: tip 抓包里的 `_signcode=3`
这是 **native 自己拒签**，不是服务端判签名错：请求里 `cxcid/cxtime/signk/signt` 会全是空。
所以「真机开代理抓到的 start 请求永远是空签名」，**不能当成功样本**。
:::

## 3. 第三道：会话一致性

`clientId` 是 SSO 登录响应里的 RSA 块，解出来是 `{cid, sc, _t}`，其中 `_t` 就是这次登录的毫秒时间，
必须与 cookie 里的 `sso_t` 同源。

| cookie 来源 | 结果 |
|---|---|
| 签发该 `clientId` 的那次登录会话 | ✅ 进答题页 |
| 另一个浏览器/另一次登录的会话 | ❌ 仍是「访问异常」 |

判据是这几个字段同源：`sso_t`（= `_t`）、`sso_v`、`KI4SO_SERVER_EC`、`_tid`、`vc3`、`uf`、
`p_auth_token`、`xxtenc`。

两个实操坑：

1. **cookie 必须写进 CookieManager**。用 CDP 的 extra headers 覆盖 `Cookie` 会被 Chrome 忽略，
   发出去的仍是原来的 jar；
2. 请求头也要自洽：`X-Requested-With: com.chaoxing.mobile`、`sec-ch-ua`（WebView 默认一个都不发）、
   UA 里的 `versionCode_agentCode` 不要混搭两端。

## 4. 自己换 `cid/sc`：SSO

不需要 native 库。App 在登录后自己也会做一次，流程是：

```text
18 字段 JSON（FastWriter 紧凑输出）
  platform / app_name / app_ver / mediaDrmId / cdtype / os_name / os_ver / os_lang /
  cpu_ar / resolution / brand / hardware / board / dpi / device_id / oaid / cdid / time_stamp(ms)
→ 硬编码 RSA 公钥（117 字节分块，PKCS#1 v1.5）加密
→ base64 = data
POST https://sso.chaoxing.com/apis/login/userLogin4Uname.do?_from=passport
  body: data=<urlencode(base64)>     cookie: 当前登录会话
← msg.clientId（172 字符）
→ 用同一把公钥反解（去掉 00 01 FF…00 填充）
→ {"cid":"…","sc":"<32 hex>","_t":"<毫秒>"}
```

- 真机抓到的 `data` 是 512 字节 = 4×128，即 372 字节左右的 JSON 按 117 字节分块；
- `oaid` / `cdid` 传空目前仍被接受，若以后收紧需要补真实值；
- `clientId` 只在 SSO 登录响应里出现，本地数据库里没有这个字段；
- **换账号、重新登录、换设备都必须重取**，不能跨会话复用。

## 5. 验证码不是拦因，但只能用一次

链路是 `captcha.chaoxing.com/captcha/v1/{get/conf,get/verification/image,check/verification/result}`，
最后一次返回 `{"validate":"validate_<captchaId>_<token>"}`，页面原样拼进 `start?captchavalidate=`。

- 换了新 `validate` 仍失败 → 说明卡点不在验证码；
- 复用旧 `validate` → 文案变成「安全验证不通过，请重新验证」。这条可以当探针用。

## 6. 边界

- 「访问异常」有三个来源：UA 版本门、`cid/sc` 为空、会话不同源。先看抓包里的 `_signcode`、`cid`、`sso_t` 再动手；
- `signConfig`（`jsbridgeSignal/domainLength/jsbridgeTime`）只用于 `CLIENT_*` 总闸验签，**不参与** `start` 的签名；
- 开代理/注入会让证书校验失败，链路永远停在「空签名」，这既是调试难点也是平台的一道防线；
- 服务端会记录考试行为，任何绕过都只作用于端侧表现。
