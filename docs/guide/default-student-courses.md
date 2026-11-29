# 默认我学的课

::: tip 结论
课程页的默认分页由一个 int 字段决定：构造时写死为 `1`（我教的课）。
把构造里的常量改成 `2`（我学的课）即可，6.7.4 / 7.0.6 一致。
:::

## 原理

```
CourseListViewModel
  ├─ 字段 a：当前分页模式（1 = 我教的课，2 = 我学的课）
  ├─ <init>()：const/4 p1, 0x1 → iput p1, p0, ...->a:I     // 默认值
  ├─ f()I（6.7.4）/ h()I（7.0.6）：return a
  └─ s(I)：用户在页面上切换时写回 a

MyCourseFragment 初始化：
  v0 = viewModel.f()/h()
  if (v0 == 1) check(rb_01)   // 我教的课
  else         check(rb_02)   // 我学的课
```

字段只在构造、读取、切换三处出现，没有持久化；所以每次进入页面都会回到默认值。
监听到切换时会写回：`rb_01 → s(1)`、`rb_02 → s(2)`。

## 修改

定位类：`com.chaoxing.mobile.course.viewmodel.CourseListViewModel`（类名未混淆）。

构造方法里找到这一处（6.7.4 / 7.0.6 相同）：

```
const/4 p1, 0x1

iput p1, p0, Lcom/chaoxing/mobile/course/viewmodel/CourseListViewModel;->a:I
```

把 `0x1` 改成 `0x2` 即可。

| 版本 | 所在 dex |
|---|---|
| 6.7.4 | classes6 |
| 7.0.6 | classes9 |

## 备选：改 UI 判断（旧做法）

也可以改 `MyCourseFragment` 里 `if (v0 == 1)` 的分支，强制走 `rb_02`。
能用，但不如改默认值干净：

- 其他读取 `f()` / `h()` 的地方仍然拿到 `1`，状态不一致；
- 依赖 UI 方法的混淆位置，版本更新后更难定位。

::: details 旧做法（存档）
搜索 `RadioButton`，让它走下面这个分支。

![](/images/default-student-courses/Pasted%20image%2020251230155050.png)

![](/images/default-student-courses/Pasted%20image%2020251230155339.png)

原页面写的是「原理未知，试出来的」；上面的字段分析就是它的原理。
:::

## 验证

登录后进入课程页，默认选中「我学的课」；切到「我教的课」再退出重进，仍回到「我学的课」。
