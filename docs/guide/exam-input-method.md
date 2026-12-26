---
description: 解决「考试需选择使用学习通输入法」：CLIENT_LIMIT_KEYBOARD 的回包契约、页面请求与原生主动重推两条路径，以及通用处理办法。
---

# 「考试需选择使用学习通输入法」

## 0. 结论

考试页的输入法门是一条「等回包」的桥指令：

```js
jsBridge.postNotification('CLIENT_LIMIT_KEYBOARD', { enable: 1, enableGuide: 1 });
jsBridge.bind('CLIENT_LIMIT_KEYBOARD', function (object) {
  // object.result === 1：隐藏提示
  // 其它值：显示「考试需选择使用学习通输入法」
});
```

页面不会去核实系统里当前启用的是哪个输入法，只根据 `bind` 回调收到的结果决定提示是否显示。
所以问题不在于「把真实输入法改成学习通」，而在于**这个协议送给页面的每个结果**。

## 1. 关键：原生有两条推送路径

1. **页面请求触发**：页面 `postNotification('CLIENT_LIMIT_KEYBOARD', ...)` → 原生处理器的 `execute(String)`
   → 处理器检测系统输入法状态 → 通过 `jsBridge.trigger('CLIENT_LIMIT_KEYBOARD', { result: ... })` 回包；
2. **系统 / 生命周期触发**：应用从后台回到前台、输入法状态变化、配置变化等事件会触发处理器内部的生命周期回调，
   处理器**重新计算**状态并直接 `trigger` 给页面。这条路径**不经过 `execute(String)`**。

由此可以直接解释几个常见现象：

| 做法 | 结果 |
| --- | --- |
| 只清空桥类的 `execute(String)` | 页面主动请求的回复没了；页面可能一直等；而切回前台时原生重推仍会把提示带回来 |
| 只在某个时刻手动 `trigger` 一次 `{result:1}` | 只能隐藏当下这一次提示，下一次原生重推又会显示 |
| 拦住状态来源，或规整所有回包 | 无论从哪条路径推送，页面拿到的都是 `result:1`，提示不再出现 |

排查方法：在页面里包一层 `jsBridge.trigger` 记录调用，然后复现「进入考试 → 切到桌面 → 切回考试」。
如果切回时出现新的 `CLIENT_LIMIT_KEYBOARD` 回包且结果不是 `1`，就是第二条路径在起作用。

## 2. 通用做法

### 方案一：页面侧处理（不改包、不 hook 原生）

在不修改 APK 的前提下，可以在文档开始阶段（document-start）包裹桥对象，做两件事：

1. 拦截 `trigger`：凡是对 `CLIENT_LIMIT_KEYBOARD` 的回包，都把 `result` 规整为 `1`；
2. 包裹 `bind`：页面注册该协议回调后，主动补一次 `{result:1}`，覆盖已经弹出的提示。

```js
(function () {
  function patch(bridge) {
    if (!bridge || bridge.__limitKeyboardPatched) return;
    bridge.__limitKeyboardPatched = true;

    var trigger = bridge.trigger;
    if (typeof trigger === 'function') {
      bridge.trigger = function (name, payload) {
        if (name === 'CLIENT_LIMIT_KEYBOARD' && payload && typeof payload === 'object') {
          payload = Object.assign({}, payload, { result: 1 });
        }
        return trigger.call(this, name, payload);
      };
    }

    var bind = bridge.bind;
    if (typeof bind === 'function') {
      bridge.bind = function (name, callback) {
        var ret = bind.apply(this, arguments);
        if (name === 'CLIENT_LIMIT_KEYBOARD' && typeof trigger === 'function') {
          var self = this;
          setTimeout(function () {
            trigger.call(self, name, { result: 1 });
          }, 0);
        }
        return ret;
      };
    }
  }

  function tick() {
    patch(window.jsBridge);
    patch(window.androidjsbridge);
  }
  tick();
  setInterval(tick, 500);
})();
```

前提是脚本要跑在页面自己的脚本之前（document-start）；用 [添加自定义 JS](/guide/inject-custom-js) 的注入方式时，
注意注入时机与版本差异。同批的录屏状态协议 `CLIENT_SCREEN_MONITOR_STATUS` 也要一并处理：

```js
jsBridge.trigger('CLIENT_SCREEN_MONITOR_STATUS', { result: 1, status: 1 });
```

::: warning 只在考试/目标页面处理
不要在全局桥里无条件把所有协议都改成成功值，也不要在非相关页面批量回包；
这会影响其它页面对真实能力（文件、扫码、定位等）的判断。
:::

### 方案二：运行时 hook（[StudyHooks](https://qcxs.github.io/study_hooks/) 的做法）

模块按协议名从协议表定位 `CLIENT_LIMIT_KEYBOARD` 的处理类，同时处理两条路径：

- 拦截 `execute(String)`：跳过原逻辑，直接向页面回 `{result:1}`；
- 固定**状态计算方法**：处理类里那个无参返回整型的检测方法永远返回 `1`（该协议用整数表示「通过 / 各种不满足」），
  这样原生在切回前台或事件触发时重新计算，推送出的也是通过值。

回包通过页面自己的 `jsBridge.trigger` 送达，并在多个短延时后重试，处理桥刚建立、页面尚未绑定回调的情况。
实现细节见 [StudyHooks 文档站](https://qcxs.github.io/study_hooks/)。

### 方案三：改包

先搜字符串 `CLIENT_LIMIT_KEYBOARD` 找到桥类（确认类上的协议注解），不要只清空 `execute`：

- 找到处理类内部负责**计算状态**的方法（通常是无参、返回整型），让它的结果恒为通过值；或
- 修改它向页面推送结果的位置，把结果统一改写为 `1`；
- 若该类还有生命周期 / 事件回调会触发重推，也需要一并处理。

这样页面发起的请求与系统触发的重推都会得到 `{result:1}`。具体方法名每版会被混淆，按形状与调用关系找，不要记死名字。

## 3. 和「只能录入不能粘贴」不是一回事

| | 输入法限制 | 粘贴限制 |
|---|---|---|
| 触发 | `CLIENT_LIMIT_KEYBOARD` 协议 | 页面内联脚本给 UEditor 注册 `beforepaste` |
| 层级 | JSBridge 指令 | 页面事件总线 |
| 表现 | 提示「考试需选择使用学习通输入法」 | 提示「只能录入不能粘贴!」 |
| 解法 | 让该协议所有回包均为通过值 | 见 [解除粘贴限制](/guide/exam-paste) |

两者经常前后脚出现，但改一处不会影响另一处。

## 4. 边界

- 只让页面**认为**输入法已就绪，不改变系统和键盘的真实行为；
- 只在考试页或需要该协议的业务页处理，不要在全局无条件回 `result:1`；
- 老师录屏、真机监考、平台侧行为分析不受此影响。
