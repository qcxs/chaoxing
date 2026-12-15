# 超星学习通修改教程

[![GitHub stars](https://img.shields.io/github/stars/qcxs/chaoxing?style=social)](https://github.com/qcxs/chaoxing/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/qcxs/chaoxing/blob/master/LICENSE)
[![Docs](https://img.shields.io/badge/docs-qcxs.github.io%2Fchaoxing-3eaf7c)](https://qcxs.github.io/chaoxing/)

> 超星学习通修改教程：涵盖脱壳重打包、免重打包 hooks（StudyHooks）、正向自建客户端（study_app），以及备份与恢复、功能修改、JS 注入等流程。
> 另含 UA / 签名 / SSO 进考试链路的原理拆解与按现象排错的 FAQ。

**官方地址**

- 仓库：<https://github.com/qcxs/chaoxing>
- 文档：<https://qcxs.github.io/chaoxing/>

本项目只有这一个官方仓库。其他 fork、镜像、转载站点可能不是最新版本，issue 与更新请以官方仓库为准。

## 引言

此仓库详细记录了修改超星 [学习通](https://app.chaoxing.com/) 的具体流程。在此之前，全网中只找到**可以拖动进度条**的 4.3.4 版本和少量相关教程，可见相关资源匮乏。

重打包教程验证到 7.0.6：脱壳需在设备上完成，之后的重打包与修复可用 `tools/repack/` 一键完成，详见 [脱壳修复](https://qcxs.github.io/chaoxing/guide/unpack-repair)。

## 目录

- `docs/` — VitePress 文档站源码（教程 / 原理 / 排错 / 正向实践）
- `tools/repack/` — 重打包脚本（Manifest 修补、打包、壳退出扫描）
- `app.js` — 早期页面注入脚本示例（豆包生成的练习产物，功能不稳定、不保证可用，建议自行维护）

## 使用教程

请访问 [https://qcxs.github.io/chaoxing/](https://qcxs.github.io/chaoxing/) 阅读完整文档。

## 正向实践

除了修改官方 App，也可以从零自己写一个客户端：见 [正向实践：自己写一个学习通客户端](https://qcxs.github.io/chaoxing/forward)。

## Hooks 模块

不想重打包、也不想自己写客户端，可以用 LSPosed 在运行时 hook 官方 App：见 [StudyHooks：免重打包的 LSPosed 模块](https://qcxs.github.io/chaoxing/study-hooks)，项目仓库 [qcxs/study_hooks](https://github.com/qcxs/study_hooks/)。

## 资料

[https://github.com/qcxs/chaoxing/releases/](https://github.com/qcxs/chaoxing/releases/)

## 外链

- [学习通网页版](https://mooc1.chaoxing.com/course/phone/courselisthead) — 来源于微信公众号

- [超星学习通扫码登录](https://scriptcat.org/zh-CN/script-show-page/6392) — 油猴脚本，已登录的浏览器给未登录的浏览器扫码登录

- [学习通修改教程终版](https://bbs.binmt.cc/thread-145359-1-1.html) — MT论坛，初版教程
- [Web 调试逆向](https://bbs.binmt.cc/thread-150946-1-1.html) — MT论坛，网页调试教程
- [adb 远程调试网页](https://bbs.binmt.cc/thread-160969-1-1.html) — MT论坛，调试方法
- [学习通伪造位置签到](https://bbs.binmt.cc/thread-157986-1-1.html) — MT论坛，位置签到解析
- [油猴插件代码](https://bbs.binmt.cc/thread-151654-1-1.html) — MT论坛，填空题粘贴

