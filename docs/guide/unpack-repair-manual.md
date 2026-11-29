# 手动流程存档（6.7.2）

::: warning 这是存档
本页是早期在手机上用 MT 管理器完成 6.7.2 重打包的原始记录，**仅作对照与考古**。
6.7.4 / 7.0.6 请按 [脱壳修复](/guide/unpack-repair) 操作，否则删完加固残留后会在启动阶段被壳杀掉。
:::

## 脱壳

使用 56.al 或 Layout Inspect 进行脱壳，脱壳后寻找原 dex。

![](/images/unpack-repair/Pasted%20image%2020251230145423.png)

注：56.al 脱壳结果没有原 dex，需手动解压出来。

由于原 dex 中包含库，需保留，长按删除此包，于是它的大小从 87.93M 缩减为 5.17K。

![](/images/unpack-repair/Pasted%20image%2020251230145406.png)

全选、批量重命名。

![](/images/unpack-repair/Pasted%20image%2020251230145626.png)

单独重命名 classes.dex。

![](/images/unpack-repair/Pasted%20image%2020251230145722.png)

将 dex 添加至 apk 中，接下来操作均不勾选「自动签名」。

## AndroidManifest.xml

搜索 `<application`，改为：

```
android:name="com.chaoxing.mobile.AppApplication"
android:appComponentFactory="androidx.core.app.CoreComponentFactory"
android:debuggable="true"
```

删除结尾处的加固 provider。

![](/images/unpack-repair/Pasted%20image%2020251230150958.png)

## 去除加固残留

- 删除 `/assets/meta-data` 文件夹
- 删除 `/lib/arm64-v8a/libDexHelper.so`
- 删除 `/lib/arm64-v8a/libDexHelper-x86.so`

![](/images/unpack-repair/Pasted%20image%2020251230151310.png)

到这里 6.7.2 的包已经可以直接去签名校验并安装；6.7.4 起还需要处理签名校验与原生壳自检，
见 [脱壳修复](/guide/unpack-repair)。
