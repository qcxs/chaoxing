# 章节视频快进、倍速

::: warning 温馨提示
此操作只是可以快进、倍速，但是视频播放完成 != 任务完成，后者为服务端校验，只能挂机解决。如果想刷课，请了解 [OCS网课助手](https://docs.ocsjs.com/docs/script)。当然有的人告诉你 3 块钱包过、包考试，不用你做任何事，只需要账号密码，如果你是富家公子，那请便。
:::

## 教程

### 提示词

```
开始分析dex，有的章节视频不能快进、倍速，这是为什么？
```

### 反馈

![](/images/video-speedup/Pasted%20image%2020260704105633.png)

可以看到 AI 完美定位到问题根源

![](/images/video-speedup/Pasted%20image%2020260704105937.png)

## 修改

定位类

```
com.chaoxing.mobile.player.course.CourseVideoPlayer
```

![](/images/video-speedup/Pasted%20image%2020251230151654.png)

清空这两个方法

![](/images/video-speedup/Pasted%20image%2020251230152128.png)

## 最新版新增

### 提示词

```
发现最新版新出现isRollbackStatus，服务器通过它可以将快进的视频回滚，导致无法快进，找出问题
```

### 反馈

仍旧被 AI 拿捏

![](/images/video-speedup/Pasted%20image%2020260704110406.png)

### 修改

```
Lcom/chaoxing/mobile/player/course/model/CourseDotRes;->isRollbackStatus()Z
```

令其返回 false

## 为什么改完进度还是不涨

快进和「任务点完成」是两套东西。真正决定进度的是**进度上报**，它有三个必踩的坑，
全部表现为 **403**：

### 1. UA 必须是手机 App 档

上报接口会校验 UA。桌面浏览器、`chaoxingExamPc_electron` 一律返回
`【9011】没有权限访问这个页面 code=10`。换成手机 App 形态的 UA 立刻 200，
规则见 [UA 生成规则](/guide/user-agent)。

### 2. `duration` / `clipTime` 必须与 status 的整数完全一致

上报时长不是「真实时长」，而是服务端 `status` 下发的整数：

| `duration` | `clipTime` | 结果 |
|---|---|---|
| 与 status 一致（如 2885） | `0_2885` | 200 |
| 任务点上限（如 600） | `0_600` | 403（enc 按 600 重算也没用） |
| 播放器时长四舍五入（2887.54 → 2888） | `0_2888` | 403 |

**差 1 秒就 403**。桥参数里的 `duration` 可能是任务点上限，播放器的 `duration` 是浮点，
两者都别直接用，取 `status` 的整数。

### 3. 播放页的「源」不能是伪域名

`<video>` 请求 CDN 时会看页面源。用 `https://cx.local/` 一类伪域名承载播放页，
CDN 返回 403（`error.code=4`）；换成学习通自己的域名后，同一个直链立刻 206。
和 Referer 头无关，关键在**页面源**。

### 上报接口长什么样

```text
GET <reportUrl>/<dtoken>?otherInfo&courseId&playingTime&duration&akid=null
    &jobid&clipTime&clazzId&objectId&userid&isdrag&enc&rt&dtype=Video&view=json
→ {"isPassed": bool}

enc = md5("[clazzId][puid][jobid][objectId][playingTime秒*1000][固定串][duration秒*1000][clipTime]")
```

`isdrag`：`0` 播放心跳 / `1` 拖动 / `2` 暂停 / `3` 开始 / `4` 完成。
`clipTime` 无节选时是 `0_<duration>`。

::: warning 边界
上报只影响「进度/任务点」这一层，服务端仍会校验时长与节奏；
平台侧对异常速度有判据，别拿它当刷课工具。
:::
