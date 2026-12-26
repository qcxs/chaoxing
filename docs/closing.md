---
description: 写在最后：这个学习通修改项目的起点、转向网页逆向的过程、收到的反馈、AI 时代的重新整理，以及两条延伸路线 study_app 与 StudyHooks 的独立文档站。
---

# 写在最后

## 起点：一个拖不动的进度条

2024 年，我刚开始折腾学习通，原因很朴素：章节视频的进度条锁着，不能拖、不能倍速。

那时候还不会写代码，也没有 AI 可以问。能做的只有一件事——收集。官方版、修改版、定制版，见一个存一个，
再拿旧版本互相比较：为什么这个版本能拖？它改了哪里？哪些改动是通用的？
一点点试，慢慢就摸出了规律。最早记录在
[《学习通修改，拖拽进度条和自定义倍速》](https://bbs.binmt.cc/thread-141060-1-1.html)，
后来整理成 [《学习通修改版分享》](https://bbs.binmt.cc/thread-141789-1-1.html)
和 [《学习通修改教程终版》](https://bbs.binmt.cc/thread-145359-1-1.html)。

能改快进之后，又顺手把常用的几处也改了：去除开屏广告、去除更新检测等等。
都是小打小闹，谈不上系统，但足够自己用得舒服。

## 转向网页：从改 APK 到改 JS

改着改着发现，学习通很多功能其实在网页里，改 APK 只能改到「壳」，改不到页面本身。
于是又开始学 Web 逆向和调试，把过程写成了
[《一个简单的 web 调试逆向》](https://bbs.binmt.cc/thread-150946-1-1.html)
和 [《adb 转发至电脑 + 手机独自调试》](https://bbs.binmt.cc/thread-160969-1-1.html)。

再后来发现某处 Java 代码可以向 WebView 注入 JS，试着做过早期的页面注入脚本和一些小工具：
[复制文字、粘贴图片的油猴脚本](https://bbs.binmt.cc/thread-151654-1-1.html)、
[伪造位置签到](https://bbs.binmt.cc/thread-157986-1-1.html)、
[扫码登录](https://bbs.binmt.cc/thread-166951-1-1.html)。这些早年的手工做法大多已经过时，不再作为主线教程维护。

## 为什么停在这里

原因很简单：我常用的功能都已经改完了，虽然还有大量原理当时并没有搞懂；
而今年我进入大四，已经没有课程需要学习通了。没有必要，也没有理由继续研究下去。

## 关于这个项目

让我意外的是，一直有人在关注它。截至 2026 年 11 月 29 日，项目有 66 个 star。
教程写得不完美，很多地方只有结论、没有解释，但看到这些数字，我是知足且满意的。
谢谢每一个 star、issue 和指出错误的人。

## 谢谢你们的反馈

这个仓库收到的反馈不多，但每一条都能对上号：

- [issue #3](https://github.com/qcxs/chaoxing/issues/3)：反馈新版本加固方式变化，原来的脱壳方法失效；
- [issue #4](https://github.com/qcxs/chaoxing/issues/4)：已批阅作业点「导出题目」只得到 `[]`，定位到题型标签带分值导致匹配失败，本次已经修掉；
- [issue #5](https://github.com/qcxs/chaoxing/issues/5)：整理了一整套手机端整卷考试的导入适配思路，包括字段绑定、签名暂存与实测范围。

谢谢这几位愿意把问题写清楚的人。

## 这次更新：拥抱 AI

AI 发展得很快，很多逆向步骤已经可以交给它完成。借助 AI，我把脱壳与修复整章重做了一遍：
补上了过去「能用但不知道为什么」的原理，增加了可直接复现的脚本，也加了供 AI 检索的参考页。

现在这个站进一步转向 **AI 优先**：推荐你先装好 [DSH（DeepSeek Harness）](https://www.deepseek.com/harness/)，
再让 AI 自己接入 [REA](https://github.com/morluto/rea) 等 MCP（可选装社区插件 [dsh-purge](https://github.com/kingcharleslzy-ai/dsh-purge)），
或者用手机上的 MT MCP。把[本站](/ai/setup)和你的需求一起交给 AI，让它直接分析、修改并验证。
章节视频快进、多端登录、考试链路、去广告 / 去更新、自定义 JS 等修改教程仍在侧栏「修改教程」里按原阅读顺序保留，可以继续查阅或交给 AI 参考；这里的原理、事实表与排错经验继续作为 AI 的已有经验保留。

## 未来属于你们

没有人永远大学生，但年年有大学生。今天我大四了，无论从哪个方面看，我都该「退休」了。

只是没想到，「退休」前还把之前觉得只能靠别人的两件事自己做出来了。它们现在都有了自己独立的文档站：

- **LSPosed hooks：StudyHooks** —— 不重打包，在运行时接管官方 App。文档站：[qcxs.github.io/study_hooks](https://qcxs.github.io/study_hooks/)，仓库：[qcxs/study_hooks](https://github.com/qcxs/study_hooks/)；
- **自写客户端：study_app** —— 用 Flutter 从零实现的学习通客户端。文档站：[qcxs.github.io/study_app](https://qcxs.github.io/study_app/)，仓库：[qcxs/study_app](https://github.com/qcxs/study_app)。

这个仓库继续保留 AI 环境、脱壳修复与逆向原理；想直接改功能，交给 AI 读本站即可。
以后有人接着改、接着写，比这个仓库一直更新更有意思。

多说无益，未来属于你们。
