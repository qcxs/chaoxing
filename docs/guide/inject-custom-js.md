# 添加自定义 JS

::: tip 结论
网页容器本身就会向每个页面注入两段内置 JS（取文章标题、取首图）。
把其中任意一段换成「加载 app.js」的代码，就等于给所有网页装上了脚本。
:::

## 原理

`WebAppViewerFragment` 在页面加载流程中，通过 `loadUrl("javascript:...")` 注入两段脚本：

```
Ga(WebView, url)
  ├─ loadUrl("javascript:" + V9())   // V9：读 activity-name → androidjsbridge.getTitle
  └─ loadUrl("javascript:" + ea())   // ea：读首图 → androidjsbridge.getFirstImage
```

`V9()` 和 `ea()` 都只是 `return "一段 JS 字符串"`，所以替换字符串即可，App 会当作普通 JavaScript 执行。

## 修改

目标类：`com.chaoxing.mobile.webapp.ui.WebAppViewerFragment`（类名未混淆）。

把 `ea()`（或 `V9()`，7.0.6 的命名）返回的字符串改成：

```
(function(){if(window.QCXS)return;window.QCXS=true;
const s=document.createElement('script');
s.src='https://cdn.jsdelivr.net/gh/qcxs/chaoxing@master/app.js';
document.body.appendChild(s);})();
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

`app.js` 体积较大且持续更新，内联进 smali 字符串意味着每次改脚本都要重新打包；
外链只需替换服务器上的文件，App 刷新页面即生效。

## 注意

- 只对 `WebAppViewerFragment` 承载的页面生效（作业、考试、资料等），原生页面无效；
- 少数页面 CSP 严格，会拒绝外部脚本，此时改内联注入；
- 页面里「高级」菜单依赖 jQuery / jsBridge，缺少这些依赖的网页需要看 [App JS 使用教程](/app-js-guide) 里的「强兼其他网页」。

::: details 旧做法（存档）
类里能看到两处 JS 代码，把任意一处替换为加载脚本的代码。

![](/images/custom-js/Pasted%20image%2020251230162558.png)

![](/images/custom-js/Pasted%20image%2020251230162909.png)

原文推荐用常亮修改（不用手写转义），与上面的做法一致。
:::
