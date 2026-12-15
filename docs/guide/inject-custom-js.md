---
description: 给学习通所有网页注入自定义 JS：替换网页容器内置脚本的原理、外链加载 app.js 的写法、版本 dex 对照与生效范围。
---

# 添加自定义 JS

::: tip 结论
网页容器本身就会向每个页面注入两段内置 JS（取文章标题、取首图）。
把其中任意一段换成「加载外部脚本」的代码，就等于给所有网页装上了脚本。
:::

::: warning 关于示例里的 `app.js`
下文与仓库里的 `app.js` 是很早的练习产物，**功能不稳定、不保证可用**，仅作历史参考，详见
[App JS 使用教程](/app-js-guide) 开头声明。注入方式本身通用，建议把示例地址换成你自己维护的脚本。
:::

## 原理

`WebAppViewerFragment` 在页面加载流程中，通过 `loadUrl("javascript:...")` 注入两段脚本：

```
initView(...)
  ├─ loadUrl("javascript:" + <方法一>)   // 读 activity-name → androidjsbridge.getTitle
  └─ loadUrl("javascript:" + <方法二>)   // 读首图 → androidjsbridge.getFirstImage
```

这两个方法都只是 `return "一段 JS 字符串"`，所以替换字符串即可，App 会当作普通 JavaScript 执行。

## 修改

目标类：`com.chaoxing.mobile.webapp.ui.WebAppViewerFragment`（类名未混淆）。

把任一方法的返回字符串改成：

```js
(function () {
  if (window.QCXS) return;
  window.QCXS = true;
  var s = document.createElement('script');
  s.src = 'https://cdn.jsdelivr.net/gh/qcxs/chaoxing@master/app.js';
  document.body.appendChild(s);
})();
```

要点：

- `window.QCXS` 是防重复标记，避免每次页面回调都插一遍；
- 外链脚本更新方便，不用重新打包；CDN 不稳定时换成自己的服务器；
- 整段代码处在 `javascript:` URL 里，MT 的「常亮」编辑器可直接改字符串，注意引号与百分号转义。

| 版本 | 所在 dex |
|---|---|
| 6.7.4 | classes8 |
| 7.0.6 | classes11 |

两个方法名会被混淆（7.0.6 为 `ea` / `V9`），定位方式：在类里搜字符串 `javascript:`，
找到 `loadUrl("javascript:" + ...)` 的位置，再回查它调用的两个返回 String 的方法。

## 为什么用外链而不是内联

脚本体积较大、需要经常改动时，内联进 smali 字符串意味着每次改脚本都要重新打包；
外链只需替换服务器上的文件，App 刷新页面即生效（示例中的 `app.js` 已不保证维护，建议换成自己的脚本地址）。

## 两层脚本的分工

这里注入的脚本属于**页面补丁**，和「宿主能力」不是一回事：

| 层 | 内容 | 特点 |
|---|---|---|
| 桥脚本 | 复刻 `jsBridge`、UA、签名、`CLIENT_*` 回包 | 常开，所有页面都依赖 |
| 用户脚本 | 解除粘贴限制、关闭监控、页面自动化 | 可选，逐条开关，坏了不影响桥 |

同一个页面可能同时命中两层。写补丁时尽量只动自己关心的那一处
（例如 [解除粘贴限制](/guide/exam-paste) 只摘 `beforepaste`），
不要顺手改 DOM 事件或全局对象，否则会和页面自己的逻辑打架。

## 注意

- 只对 `WebAppViewerFragment` 承载的页面生效（作业、考试、资料等），原生页面无效；
- 少数页面 CSP 严格，会拒绝外部脚本，此时改内联注入；
- 页面里「高级」菜单依赖 jQuery / jsBridge，缺少这些依赖的网页需要看 [App JS 使用教程](/app-js-guide) 里的「强兼其他网页」（早期脚本，仅作参考）。
