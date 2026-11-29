# 备份与恢复

## 引言

做任何事都不要头脑一热，不计后果的做，学习通里有重要的**聊天记录**，如果你安装[资料](https://github.com/qcxs/chaoxing#%E8%B5%84%E6%96%99)中的修改版，系统会提示你*与已安装的应用签名不一致，需要你卸载已安装的版本*，再继续安装。如果你冒然卸载，就会丢失聊天记录，但其实这是可以避免的。

## 原理

备份功能由 `com.chaoxing.mobile.settings.BackupActivity` 实现（7.0.6 classes11；6.7.4 classes7），
它固定打包以下几项，写成一个 zip：

| 备份项 | 内容 |
|---|---|
| `/data/data/<包名>/databases/` | App 数据库（含环信聊天库） |
| `/files/easemobDB/` | 环信聊天数据库 |
| `/files/easemobDBPW/` | 环信数据库密码 |
| `/files/em_ap_config.json`、`/files/em_config.json`、`/files/server.json` | IM 配置 |
| `/Android/data/<包名>/cache/`、`/cx-dev#cxstudy/` 等 | 外部缓存 |

输出路径为 `/Download/chaoxing/<包名>.zip`，包内按 `ce/`、`A/`、`de/` 分目录：
`ce` 对应内部存储 `/data/user/0/<包名>`，`A` 对应 `/Android/data` 等外部目录。

所以：

- 聊天记录本质是环信数据库，备份包里一定包含；
- 恢复就是把 `ce/` 覆盖回 `/data/user/0/<包名>/`，让 App 启动时读到旧库；
- **同版本、同账号**很重要：数据库结构和 `easemobDBPW` 里的密钥与账号绑定，跨版本/跨账号可能打不开；
- 没有 Root 时，需要靠「注入文件提供器」让 MT 有权限读写 App 私有目录。

## 教程

### 备份

新版本为了便于向鸿蒙迁移，提供了备份功能，如果不是新版本，请更新版本

![](/images/backup-restore/Pasted%20image%2020260704171338.png)

先点击`计算文件大小`，再点击`开始备份`

![](/images/backup-restore/Pasted%20image%2020260704171520.png)

去 MT 定位文件 `/storage/emulated/0/Download/chaoxing/com.chaoxing.mobile.zip`，这就是你的聊天记录备份文件。然后就可以卸载重装了，重装后登录自己的账号，发现丢失聊天记录。

### 恢复

#### 有 Root

打开备份压缩包，将文件夹 `com.chaoxing.mobile/ce/` 里面的内容解压至 `/data/user/0/com.chaoxing.mobile/`

![](/images/backup-restore/Pasted%20image%2020260704171806.png)

全部覆盖

![](/images/backup-restore/Pasted%20image%2020260704172007.png)

关闭 app，重新打开，即可发现数据成功恢复。

#### 没有 Root

找到资料中的安装包，选择`功能`，`注入文件提供器`，最新版资料我已注入，可跳过此步骤

![](/images/backup-restore/Pasted%20image%2020260704172433.png)

MT 侧边栏，选择`添加本地存储`

![](/images/backup-restore/Pasted%20image%2020260704172557.png)

点击`学习通`

![](/images/backup-restore/Pasted%20image%2020260704172643.png)

`使用此文件夹`，`允许`

![](/images/backup-restore/Pasted%20image%2020260704172904.png)

接下来就可以在 MT 侧栏找到学习通了

![](/images/backup-restore/Pasted%20image%2020260704173035.png)

进入 `data` 文件夹

![](/images/backup-restore/Pasted%20image%2020260704173201.png)

也是一样，直接复制替换即可

![](/images/backup-restore/Pasted%20image%2020260704173132.png)

## 注

推荐同包名、同版本、同账号的*学习通备份文件*恢复，否则出现问题后果自负。
