# 超星学习通修改教程

[![GitHub stars](https://img.shields.io/github/stars/qcxs/chaoxing?style=social)](https://github.com/qcxs/chaoxing/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/qcxs/chaoxing/blob/master/LICENSE)
[![Docs](https://img.shields.io/badge/docs-qcxs.github.io%2Fchaoxing-3eaf7c)](https://qcxs.github.io/chaoxing/)

> 超星学习通逆向与 AI 修改指南：DSH（DeepSeek Harness）+ REA / MT MCP 的 AI 环境搭建与提示词、脱壳重打包，以及 UA / 签名 / 桥协议 / 加固检测等原理解析与排错 FAQ。

**官方地址**

- 仓库：<https://github.com/qcxs/chaoxing>
- 文档：<https://qcxs.github.io/chaoxing/>

本项目只有这一个官方仓库。其他 fork、镜像、转载站点可能不是最新版本，issue 与更新请以官方仓库为准。

## 引言

这里记录修改超星 [学习通](https://app.chaoxing.com/) 的经验。现在推荐 **AI 优先**：安装 [DSH](https://www.deepseek.com/harness/) 后，让 AI 自己接入 [REA](https://github.com/morluto/rea) 等 MCP（可选插件 [dsh-purge](https://github.com/kingcharleslzy-ai/dsh-purge)），或使用手机上的 MT MCP，把[文档站](https://qcxs.github.io/chaoxing/)和自己的需求一起交给 AI，由它分析、修改并验证。

站点主线是 **AI 环境与参考**、**修改教程**（备份与恢复、脱壳修复，以及视频快进、多端登录、考试链路、去广告 / 去更新、自定义 JS、网页调试等仍可使用的教程）、**原理与协议 / 排错**；优先让 AI 读本站直接分析、修改并验证，也可以按「修改教程」的原阅读顺序手动查阅。

重打包教程验证到 7.0.6：脱壳需在设备上完成，之后的重打包与修复可用 `tools/repack/` 一键完成，详见 [脱壳修复](https://qcxs.github.io/chaoxing/guide/unpack-repair)。

## 目录

- `docs/` — VitePress 文档站源码（AI 环境与提示词 / 脱壳修复 / 原理与协议 / 排错 FAQ）
- `tools/repack/` — 重打包脚本（Manifest 修补、打包、壳退出扫描）
- `app.js` — 早期页面注入脚本（已废弃，不再维护，不建议使用）

## 使用教程

请访问 [https://qcxs.github.io/chaoxing/](https://qcxs.github.io/chaoxing/) 阅读完整文档。想让 AI 直接接手，从 [AI 环境搭建与提示词](https://qcxs.github.io/chaoxing/ai/setup) 开始。

## 相关项目

自写客户端与 LSPosed hooks 现在各自拥有独立文档站：

- **study_app（Flutter 自写客户端）**：文档 <https://qcxs.github.io/study_app/> · 仓库 [qcxs/study_app](https://github.com/qcxs/study_app)
- **StudyHooks（不重打包的 LSPosed 模块）**：文档 <https://qcxs.github.io/study_hooks/> · 仓库 [qcxs/study_hooks](https://github.com/qcxs/study_hooks)

## 资料

[https://github.com/qcxs/chaoxing/releases/](https://github.com/qcxs/chaoxing/releases/)

## 外链

- [学习通网页版](https://mooc1.chaoxing.com/course/phone/courselisthead) — 来源于微信公众号
- [超星学习通扫码登录](https://scriptcat.org/zh-CN/script-show-page/6392) — 油猴脚本，已登录的浏览器给未登录的浏览器扫码登录
- [学习通修改教程终版](https://bbs.binmt.cc/thread-145359-1-1.html) — MT论坛，初版教程（旧）
- [Web 调试逆向](https://bbs.binmt.cc/thread-150946-1-1.html) — MT论坛，网页调试教程（旧）
- [adb 远程调试网页](https://bbs.binmt.cc/thread-160969-1-1.html) — MT论坛，调试方法（旧）
