---
title: 超星学习通修改教程
description: 超星学习通 6.7.2 ~ 7.0.6 修改教程：脱壳重打包、去除广告与更新、网页调试、App JS 注入，附可复现脚本与 AI 参考。
editLink: false
---

# 超星学习通修改教程

> 使用 MT 管理器修改超星学习通 6.7.2 ~ 7.0.6 版本的详细教程。涵盖脱壳重打包、功能修改、JS 注入等完整流程。

::: tip 官方地址
本教程的唯一官方仓库是 [qcxs/chaoxing](https://github.com/qcxs/chaoxing)，站点为 https://qcxs.github.io/chaoxing/ 。
其他 fork、镜像或转载可能不是最新版本，遇到问题请以官方仓库的 issue 与提交记录为准。
:::

## 引言

此仓库详细记录了修改超星 [学习通](https://app.chaoxing.com/) 的具体流程。在此之前，全网中**只**找到**可以拖动进度条**的 4.3.4 版本和少量相关教程，可见相关资源匮乏。

当前内容已验证到 7.0.6：除脱壳这一步需要在设备上完成外，**重打包修复已整理成可复现的脚本流程**（见 [脱壳修复](/guide/unpack-repair)），并附有供 AI 检索的结构化参考（[AI 参考](/ai/repack)）。

::: tip 提示
- 有些操作需要 MT 会员，可使用 [NP 管理器](http://normalplayer.top/) 代替
- 阅读此教程需要一定的逆向知识
- 遇到问题可以使用 AI 辅助分析
:::

## AI 辅助修改

由于 ProGuard 的混淆缘故，即使知道怎么修改，不同版本修改的位置也不一样。但借助 AI 可以快速定位问题：只有脱壳需要在设备上完成，重打包与其余功能修改都可以交给 AI 分析。

### 推荐工具

- **[APK MCP](https://mt2.cn/guide/reverse/apk-mcp.html)** — 手机端使用
- **[jadx-ai-mcp](https://github.com/zinja-coder/jadx-ai-mcp/releases)** — 电脑端使用

### 通用提示词

```text
# 1、先让ai了解项目
调用jadx/mt mcp服务，打开apk，了解apk信息

# 2、限定ai给出的修改意见，目前mcp提供的修改功能都不好用，推荐自行修改
你无需修改，只负责提供意见。修改意见：反编译代码并不好修改，常用的修改方案有
更改某处判断（只需更改某行代码）、清空某个方法（阻止方法执行）、
修改方法返回值（只需在末尾添加一行代码，且只限基本类型），
像在中间添加调用方法等，也可以使用但比较麻烦，
因为涉及到smali的寄存器，所以优先级并不高。
```

## 资料

[https://github.com/qcxs/chaoxing/releases/](https://github.com/qcxs/chaoxing/releases/)

