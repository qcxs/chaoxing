---
description: 解决「考试需选择使用学习通输入法」：CLIENT_LIMIT_KEYBOARD 的 enableGuide 流程、回包 {result:1} 的写法，以及它与粘贴限制的区别。
---

# 「考试需选择使用学习通输入法」

## 0. 结论

新版（`agentCode ≥ 340`）进考试时会多一道输入法门。页面发：

```js
jsBridge.postNotification('CLIENT_LIMIT_KEYBOARD', { enable: 1, enableGuide: 1 });
```

然后 `bind` 同名回调，等 native 回 `{ result: 1 }`。**回了就过**，提示自动消失；
不回，页面就一直停在这句提示上。

## 1. 两种做法

### 方案一：JS 直接回包（推荐，不改包）

```js
jsBridge.bind('CLIENT_LIMIT_KEYBOARD', function () {});
jsBridge.trigger('CLIENT_LIMIT_KEYBOARD', { result: 1 });
```

页面内部会把「输入法已就绪」的标记置真（7.0.6 的页面变量是 `customInputMethodStatus`），
之后 `start` 才继续往下走。配合 [添加自定义 JS](/guide/inject-custom-js) 可以自动执行。

同一批里还有一个屏幕录制门，一起回掉更省事：

```js
jsBridge.trigger('CLIENT_SCREEN_MONITOR_STATUS', { result: 1, status: 1 });
```

### 方案二：改包，清空桥类 `execute`

定位方式：搜字符串 `CLIENT_LIMIT_KEYBOARD`，确认类上有 `@JavascriptInterface(name = "...")`，
清空它的 `execute(String)`：

```
.method public execute(Ljava/lang/String;)V
    .locals 0

    return-void
.end method
```

::: warning 只清 `execute` 可能卡住页面
这一路是「页面发指令 → `bind` 等回包」的模型。桥类被清空后没人 `trigger`，页面可能一直等。
要么同时补回包，要么直接用方案一。
:::

## 2. 和「只能录入不能粘贴」不是一回事

| | 输入法限制 | 粘贴限制 |
|---|---|---|
| 触发 | `CLIENT_LIMIT_KEYBOARD` | 页面内联脚本给 UEditor 注册 `beforepaste` |
| 层级 | JSBridge 指令 | 页面事件总线 |
| 表现 | 提示「考试需选择使用学习通输入法」 | 提示「只能录入不能粘贴!」 |
| 解法 | 回 `{result:1}` | 见 [解除粘贴限制](/guide/exam-paste) |

两者经常前后脚出现，但改一处不会影响另一处。

## 3. 边界

- 回包只让页面**认为**输入法已就绪，不改变系统和键盘的真实行为；
- 只在考试页有效，别在全局桥里无条件回 `result:1`，会影响其他页面的真实能力判断；
- 老师录屏、真机监考、平台侧行为分析不受此影响。
