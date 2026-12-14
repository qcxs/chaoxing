---
description: 学习通改动与逆向的机器可读事实表：UA 公式、签名口径、进考试三道门、桥指令、版本与 agentCode 对照。供 AI 检索与交叉核对。
editLink: false
---

# AI 参考：协议与算法事实表

> 本页是给 AI / 自动化读的**结构化摘要**，只列可验证的结论，不展开步骤。
> 操作流程看对应教程页；脱壳修复的机器可读版见 [AI 参考（重打包）](/ai/repack)。

## 1. UA

```text
buf    = "(schild:" + SALT + ")" + suffix
hex    = md5_lower(buf)
crypt  = "(schild:" + hex + ")" + suffix
ua     = http.agent + " " + crypt
SALT   = ipL$TkeiEmfy1gTXb2XHrdLN0a@7c^vu
suffix(6.x/7.x) = " (device:<MODEL>) Language/<locale> <pkg>/ChaoXingStudy_<tag>_<versionName>_android_phone_<versionCode>_<agentCode> (<channel>)_<uniqueId>"
suffix(4.7.x)   = " <pkg>/ChaoXingStudy_<tag>_<versionName>_android_phone_<versionCode>_<agentCode> (<channel>)_<uniqueId>"
```

- `tag` = `3`；正式渠道 `@Kalimdor`，测试 `@Azeroth`；
- `agentCode` 是构建常量：4.7.3.44=53、6.7.2=311、7.0.2 时代=264、7.0.6/7.0.7=343；
- 服务端只校验 `schild` 算法，不校验 `uniqueId` 与账号绑定、不校验机型；
- 详见 [UA 生成规则](/guide/user-agent)。

## 2. 签名

```text
webRequestSign(data):
  keys = 顶层 key 按字节序排序
  plain = concat(key + asString(value))
  sig = RSA_1024_PKCS1v15_SHA256(privkey, plain)
  return base64(sig)                       # 172 字符

asString: 字符串原样 / 整数十进制 / 浮点 %.17g（0.1 -> 0.10000000000000001，1e10 -> 10000000000.0）
          / true|false 原样 / null -> 空串 / 嵌套对象 -> 崩溃

signToken = md5( concat_sorted(key + value, {data ∪ paramToken ∪ cxtime ∪ cxcid}) + sc )
verifyJsSign = RSA_1024_SHA256_verify(pubkey)
```

- 私钥以明文 base64 存在 so 的 `.rodata`，仅首 7 / 尾 7 字符被替换（`MIICeAI` / `JQ7VBIi`）；
- 文档不提供私钥与成品签名器；
- 详见 [签名链](/guide/sign-chain)。

## 3. 进考试

```text
phone/start 三道门：
  ① 页面级：jsBridge.device=android / AppUtils 版本判断 / CLIENT_LIMIT_KEYBOARD
  ② 端侧签名：paramToken=webRequestSign(data)，signToken 用 cxcid+sc，回调 window[funckey](...)
  ③ 会话一致：clientId._t == cookie.sso_t；cxcid/sc 与该会话同源

clientId = RSA(privkey, {cid, sc, _t})，172 字符；用公钥反解（PKCS#1 v1.5，去 00 01 FF.. 00）
SSO data = base64( RSA_pub_key1( 18 字段 JSON ) )   # 117 字节分块
POST https://sso.chaoxing.com/apis/login/userLogin4Uname.do?_from=passport  body: data=...
失败样本：cxcid=&signt=&_signcode=3   -> native 证书校验不过（代理/hook），不是服务端判错
验证码 captchavalidate 一次性；复用 -> "安全验证不通过"
```

- 详见 [进考试：三道门](/guide/exam-enter)。

## 4. 桥

```text
window.jsBridge = new JSBridge()
postNotification(name, obj) -> android: androidjsbridge.postNotification(name, json)
                              ios:     jsbridge://PostNotificationWithId-<id>
bind(name, cb) / trigger(name, obj) / setDevice('android'|'ios')
```

考试相关：`CLIENT_SNAPSHOT`、`CLIENT_WEB_LIFECYCLE`、`CLIENT_FACE_COLLECTION`、
`CLIENT_EXAM_LIVE_CONTROL`、`CLIENT_MONITOR_TOP_VIEW`、`CLIENT_LIMIT_KEYBOARD`、
`CLIENT_SCREEN_MONITOR_STATUS`、`CLIENT_FORM_SIGN`。

- 全集见 [桥协议与指令全集](/guide/bridge-notifications)。

## 5. 版本

| 版本 | versionCode | agentCode | dex 关键位 |
|---|---|---|---|
| 4.7.3.44 | 10301631 | 53 | 无壳，UA 无 schild |
| 6.2.3 | — | — | 无壳，`libsecuritylib.so` 可反编译（最佳参考） |
| 6.7.2 | 10936 | 311 | 有壳 |
| 6.7.4 | 10940 | — | `AppApplication` 在 classes5，父类 `Landroid/app/Application;` |
| 7.0.6 | 10997 | 343 | `AppApplication` 在 classes8，父类混淆类 `Ltf4;`，网页容器在 classes11 |
| 7.0.7 | 10998 | 343 | 同 7.0.6 口径，未逐项反编译 |

- 详见 [版本差异对照](/guide/version-matrix)。

## 6. 禁区

- 不要删除 `libmsaoaidsec.so`（`UnsatisfiedLinkError`），也不要改它的 `_exit` 调用（转 SIGSEGV）；
- 不要注入 `system_app` / `platform_app`（SIGSEGV → 系统应用连环崩 → 黑屏）；
- 不要用 apktool 回编 `AndroidManifest.xml`（会破坏二进制 AXML）；
- 不要复用验证码、跨会话复用 `cid/sc`。
