---
description: 解除考试页「只能录入不能粘贴」：定位 UEditor 的 beforepaste 拦截、锁定监听数组与持续清扫、页面结构差异与验证方式。
---

# 解除「只能录入不能粘贴」

## 0. 一句话

拦截点在每个答案编辑器的 **UEditor `beforepaste` 事件**：处理函数会清空待插入的 HTML 并弹提示。
在端侧去掉或锁住这类监听即可恢复粘贴；不改页面配置、不动答案内容和提交链路。

> 注意：旧教程里提到的 `#allowPaste` 隐藏域只影响拦截的注册时机，并不是每个页面都有；
> 不同页面可能已经不再输出这个元素，不能把它当作跨版本通用开关。
>
> 不想改包或 hook 原生时，也可以使用 [StudyHooks](https://qcxs.github.io/study_hooks/) 的页面注入能力完成同样的解锁。

## 1. 现场结构

| 对象 | 说明 |
|---|---|
| 答案编辑器 | 每个空一个 UEditor 实例，实例集合在 `UE.instants`（部分版本为 `UE.instances`） |
| 编辑区 | UEditor 生成的同源 iframe，真实的 DOM `paste` 事件发生在这里 |
| 拦截面 | 实例的 `__allListeners.beforepaste` 数组（不是 `_listeners`） |
| 处理函数 | 可能为匿名闭包：`function(type, data) { data.html = ""; paste(); }`，**不一定挂到 `window.editorPaste`** |
| 配置隐藏域 | 旧页面记录为 `<input type="hidden" id="allowPaste" value="0">`；部分页面没有这个元素 |

典型页面的内联脚本大致是：

```js
var editor = UE.getEditor("answerEditor…", {
  initialFrameHeight: 56, toolbars: [], pasteplain: true,
  disablePasteImage: true, disableDraggable: true
});
var allowPaste = "0";
if (parseInt(allowPaste) == 0) {
  editor.addListener('beforepaste', handler);   // ← 拦截注册在这
}
```

处理函数的核心只有清空待插入 HTML：

```js
function handler(type, data) {
  data.html = "";                 // 真正生效的是这一行
  $.toast({ type: 'failure', content: I18N.notAllowPaste });
  return false;
}
```

不同版本里这个函数可能叫 `editorPaste`、可能是内联匿名函数，不能只靠全局名字
`window.editorPaste` 去找。

## 2. 为什么在 DOM 层拦没用

1. 答题框在 UEditor 的**同源 iframe 子文档**里，顶层 `document` 收不到它的 `paste` 事件；
2. 拦截点在 UEditor **自己的事件总线**（`beforepaste`），不是 DOM 事件；即使拦到 DOM
   事件也绕不开事件总线里的处理函数。

## 3. 做法（可靠版）

关键点：

- 监听不在 `_listeners`，而在实例的 **`__allListeners.beforepaste`**；
- 实例集合优先取 `UE.instants`，兼容 `UE.instances`；
- 不能每个实例只清一次就永久标记完成。实测出现过：实例已经打了
  `__cxPasteUnlocked=true`，但 `__allListeners.beforepaste.length` 仍为 `1`
  —— 首次清扫时 `__allListeners` 尚未就绪、或之后页面又注册了监听；
- 定时清扫一段时间后停止也不够：考试时间较长、切换题目会重建或重新注册编辑器。

更稳的做法是同时做四件事：

1. 对每个实例的 `__allListeners.beforepaste` 定义访问器：getter 返回 `[]`、setter 忽略
   （环境不支持 `defineProperty` 时退回每轮赋值为 `[]`）；
2. 包裹 `UE.Editor.prototype.addListener`，事件名小写包含 `beforepaste` 就忽略注册；
3. 劫持 `window.UE` 赋值；UE 一出现就 sweep，并定时持续 sweep；
4. 页面可见时 300ms、隐藏时 1500ms 清扫（`visibilitychange` 立即清扫并调整周期），
   不设置总时长上限。

```js
(function () {
  'use strict';

  var W = window;
  var VERSION = 3;
  var prev = W.__CX_INJECT_PASTE__;
  if (prev && typeof prev === 'object' && (prev.version || 0) >= VERSION) return;

  var stat = {
    version: VERSION, at: Date.now(),
    cleared: 0, dropped: 0, locked: 0, sweeps: 0, wrapped: false
  };
  W.__CX_INJECT_PASTE__ = stat;

  var LOCK_GET = function () { return []; };
  var LOCK_SET = function () {};

  function lockInstance(inst) {
    if (!inst) return;
    try {
      if (inst.options) inst.options.disablePasteImage = false;
    } catch (e) {}
    try {
      var all = inst.__allListeners;
      if (all) {
        var desc = Object.getOwnPropertyDescriptor(all, 'beforepaste');
        if (!desc || desc.get !== LOCK_GET) {
          var had = all.beforepaste;
          if (had && had.length) stat.cleared += had.length;
          try {
            Object.defineProperty(all, 'beforepaste', {
              configurable: true, enumerable: true,
              get: LOCK_GET, set: LOCK_SET
            });
            stat.locked++;
          } catch (e) {
            try { all.beforepaste = []; } catch (e2) {}
          }
        }
      }
    } catch (e) {}
    try {
      if (typeof inst.removeListener === 'function' &&
          typeof W.editorPaste === 'function') {
        inst.removeListener('beforepaste', W.editorPaste);
      }
    } catch (e) {}
  }

  function hookProto(UE) {
    try {
      var proto = UE.Editor && UE.Editor.prototype;
      if (!proto || proto.__cxPasteHooked === VERSION ||
          typeof proto.addListener !== 'function') return;
      var origAdd = proto.addListener;
      proto.addListener = function (types) {
        try {
          if (String(types).toLowerCase().indexOf('beforepaste') >= 0) {
            stat.dropped++;
            return this;
          }
        } catch (e) {}
        return origAdd.apply(this, arguments);
      };
      proto.__cxPasteHooked = VERSION;
      stat.wrapped = true;
    } catch (e) {}
  }

  function sweep() {
    var UE = W.UE;
    if (!UE) return;
    stat.sweeps++;
    var pool = UE.instants || UE.instances || {};
    for (var k in pool) {
      if (Object.prototype.hasOwnProperty.call(pool, k)) lockInstance(pool[k]);
    }
    if (W.editor && W.editor.ueditor) lockInstance(W.editor.ueditor);
    if (Object.prototype.toString.call(W.editors) === '[object Array]') {
      for (var i = 0; i < W.editors.length; i++) {
        var e = W.editors[i];
        if (e && e.ueditor) lockInstance(e.ueditor);
      }
    }
    hookProto(UE);
  }

  // UE 在 document-start 时通常还不存在：劫持赋值，出现那一刻就 sweep
  try {
    var _ue = W.UE;
    var ueDesc = Object.getOwnPropertyDescriptor(W, 'UE');
    if (!ueDesc || ueDesc.configurable) {
      Object.defineProperty(W, 'UE', {
        configurable: true, enumerable: true,
        get: function () { return _ue; },
        set: function (v) {
          _ue = v;
          try { sweep(); } catch (e) {}
          try { setTimeout(sweep, 0); } catch (e) {}
        }
      });
    }
    if (_ue) sweep();
  } catch (e) {}

  var timer = null;
  function schedule() {
    try { if (timer) clearInterval(timer); } catch (e) {}
    var hidden = false;
    try { hidden = document.visibilityState === 'hidden'; } catch (e) {}
    timer = setInterval(function () {
      try { sweep(); } catch (e) {}
    }, hidden ? 1500 : 300);
  }
  try {
    document.addEventListener('visibilitychange', function () {
      try { sweep(); } catch (e) {}
      schedule();
    }, false);
  } catch (e) {}
  schedule();
})();
```

要点：

- **必须查 `__allListeners`**，查 `_listeners` 会一无所获；
- 注入时机尽量早（document-start 或 WebView 启动脚本），让原型包裹先于页面注册；
  即使注入偏晚，accessor 锁和持续 sweep 也能处理已经存在的实例；
- 只处理 `beforepaste` 相关监听，不要 `stopPropagation` 掉 DOM 事件 —— UEditor 靠这些事件插入内容；
- 同一实例上的其它 `beforepaste` 处理器（内容清洗等）也会一并失效；答案框是纯文本编辑器，
  这个代价可以接受；
- 脚本带版本号：`window.__CX_INJECT_PASTE__` 同时是统计对象
  （`version / cleared / dropped / locked / sweeps / wrapped`）。同一文档重复注入时，
  只有版本号不小于当前值才跳过，方便热更新。

验证时可以在页面控制台看：

```js
window.__CX_INJECT_PASTE__;                 // {version:3, sweeps:..., wrapped:true, ...}
var inst = Object.values(UE.instants)[0];
Object.getOwnPropertyDescriptor(inst.__allListeners, 'beforepaste');
inst.__allListeners.beforepaste.length;     // 0
```

注意：`beforepaste` 列表被锁住后读到的始终是空数组，这是预期结果。

## 4. 不要改的东西

- **不要依赖/修改 `#allowPaste`**：它只影响注册时机，部分页面已经不再输出这个元素；
  方案本身不依赖这个值，保持页面原样即可；
- DOM 事件、答案内容、提交链路都不碰；
- 不要按「函数长得像不像」做启发式筛选，会误伤页面自己的清洗逻辑；
- 不要把 `#allowPaste`、`#snapshotMonitor` 等旧页面配置当成所有版本的固定结构，
  具体字段以当期页面为准。

## 5. 服务端影响面

- 本篇只改端侧 UEditor 的事件监听，不新增请求，也不改提交的答案内容；
- 端侧验证只覆盖「拦截是否还存在、手动粘贴是否恢复」；服务端是否记录、
  分析粘贴行为属于平台侧能力，端侧 hook 不控制；
- 切屏、抓拍、录屏监考、输入法限制是另外几套机制，与本篇无关。

## 6. 验证要点

- 打开考试页后观察 `UE.instants`（或 `UE.instances`）中的编辑器实例数量；
- 修复前每个实例的 `__allListeners.beforepaste.length` 通常为 `1`，处理函数是匿名闭包或具名函数，
  `window.editorPaste` 可能为 `null`，页面也可能没有 `#allowPaste`；
- 仅用「每个实例清一次 + 标记」的写法容易复现失败：实例已标记完成但监听数组里仍有处理器；
- 使用上面的访问器锁 + 持续 sweep + `addListener` 包裹后，实例的 `beforepaste` 读取为空，
  `locked` / `wrapped` 统计正常，手动粘贴恢复；
- 切换题目或切回前台后编辑器可能重建，持续 sweep 用于覆盖这些情况；
  若只想短时验证，可临时缩短轮询间隔并观察统计值。

::: warning 边界
本篇只解决「输入方式」。答案正确性、切屏/抓拍/录屏监考、平台侧行为分析都不受影响，
也不要在真实考试里使用。
:::