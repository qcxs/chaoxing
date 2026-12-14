---
description: 解除考试页「只能录入不能粘贴」：定位 UEditor 的 beforepaste 拦截、清空监听数组的写法、服务端影响面与验证方式。
---

# 解除「只能录入不能粘贴」

## 0. 一句话

拦截只有一处：页面内联脚本给每个空答案的 UEditor 注册了 `beforepaste`，
处理函数把待插入的 HTML 清空。**服务端不校验这个动作**，所以摘掉监听即可，页面配置一个字都不用改。

## 1. 现场结构

| 对象 | 说明 |
|---|---|
| 答案编辑器 | `<textarea id="answerEditor…">`，每个空一个 UEditor 实例 |
| 编辑区 | UEditor 生成的同源 iframe（`document.write`），真实的 `paste` 事件在这里面 |
| 配置隐藏域 | `<input type="hidden" id="allowPaste" value="0">` |

页面内联脚本大致是：

```js
var editor = UE.getEditor("answerEditor…", {
  initialFrameHeight: 56, toolbars: [], pasteplain: true,
  disablePasteImage: true, disableDraggable: true
});
var allowPaste = "0";
if (parseInt(allowPaste) == 0) {
  editor.addListener('beforepaste', editorPaste);   // ← 拦截注册在这
}
```

拦截函数本身只做两件事：

```js
function editorPaste(o, html) {
  html.html = "";                                          // 真正生效的是这一行
  $.toast({ type: 'failure', content: I18N.notAllowPaste }); // 只是提示
  return false;
}
```

## 2. 为什么在 DOM 层拦没用

常见的「拦 paste 事件」写法不生效，原因有两个：

1. 答题框在 UEditor 的**同源 iframe 子文档**里，顶层 `document` 收不到这个事件；
2. 拦截点在 UEditor **自己的事件总线**（`beforepaste`），不是 DOM 事件 —— 就算拦到 DOM 也绕不开它。

## 3. 做法

关键在于：监听不在 `_listeners`（老式存法），而在 **`__allListeners`**；
实例集合是 `UE.instants`（不是 `UE.instances`）。

```js
(function () {
  function unlock(inst) {
    if (!inst || inst.__cxPasteUnlocked) return;
    inst.__cxPasteUnlocked = true;

    // 1) 整个清空监听数组，一次到位
    if (inst.__allListeners) inst.__allListeners.beforepaste = [];

    // 2) 兜底：按引用摘一次，防某些版本另存一份
    if (window.editorPaste && inst.removeListener) {
      inst.removeListener('beforepaste', window.editorPaste);
    }

    // 3) 关掉富媒体粘贴开关
    if (inst.options) inst.options.disablePasteImage = false;
  }

  function sweep() {
    var UE = window.UE;
    if (!UE) return;
    var list = UE.instants || UE.instances || {};
    for (var k in list) unlock(list[k]);
  }

  // 4) 劫住后续注册：页面重渲染会重建编辑器
  var UE = window.UE;
  if (UE && UE.Editor && UE.Editor.prototype && !UE.Editor.prototype.__cxWrapped) {
    var raw = UE.Editor.prototype.addListener;
    UE.Editor.prototype.addListener = function (type, fn) {
      if (type === 'beforepaste') return this;
      return raw.apply(this, arguments);
    };
    UE.Editor.prototype.__cxWrapped = true;
  }

  // 5) 时序：脚本在 document-start 跑时 UE 还不存在，拦赋值 + 轮询
  sweep();
  var n = 0, timer = setInterval(function () {
    sweep();
    if (++n > 60) clearInterval(timer);
  }, 500);
})();
```

要点：

- **必须查 `__allListeners`**，查 `_listeners` 会一无所获；
- 时序要早（document-start），并覆盖页面重渲染题目、重建编辑器的场景；
- 只摘 `beforepaste`，不要 `stopPropagation` 掉 DOM 事件 —— UEditor 靠它们插入内容。

## 4. 不要改的东西

- `#allowPaste` 保持 `0`：页面与上报看到的考试配置与官方一致；
- DOM 事件、答案内容、提交链路都不碰；
- 不要按「函数长得像不像」做启发式筛选，会误伤页面自己的清洗逻辑。

## 5. 服务端影响面

| 项 | 值 | 含义 |
|---|---|---|
| `#snapshotMonitor` | `0` | 答题过程不做快照日志 |
| `#supportSnapMonitorLog` | `false` | 同上 |
| `#allowPaste` | `0` | 只决定前端是否注册监听，服务端不据此校验 |
| `#switchScreenControl` | `1` | 切屏是另一套检测，与本篇无关 |

结论：粘贴动作在服务端无痕，提交的只有答案内容本身。

::: warning 边界
本篇只解决「输入方式」。答案正确性、切屏/抓拍、录屏监考、平台侧行为分析都不受影响，
也不要在真实考试里使用。
:::
