# 脚本与工具

文档站只放教程，**脚本文件不在站点里**，都在源码仓库：

- 仓库：<https://github.com/qcxs/chaoxing>
- 脚本目录：<https://github.com/qcxs/chaoxing/tree/master/tools/repack>

## 怎么拿到

```bash
git clone https://github.com/qcxs/chaoxing.git
cd chaoxing
```

之后所有命令都在仓库根目录执行（脚本会自动处理相对路径）。

不想克隆整个仓库，也可以单独下载：

```bash
curl -O https://raw.githubusercontent.com/qcxs/chaoxing/master/tools/repack/repack.py
curl -O https://raw.githubusercontent.com/qcxs/chaoxing/master/tools/repack/axml_patch.py
curl -O https://raw.githubusercontent.com/qcxs/chaoxing/master/tools/repack/scan_shell_exit.py
```

## 文件说明

| 文件 | 作用 |
|---|---|
| [`repack.py`](https://github.com/qcxs/chaoxing/blob/master/tools/repack/repack.py) | 重打包：删加固残留、换 Manifest、追加真实 dex、屏蔽壳退出、保持压缩方式 |
| [`axml_patch.py`](https://github.com/qcxs/chaoxing/blob/master/tools/repack/axml_patch.py) | 修补二进制 `AndroidManifest.xml`：替换类名、删除 provider |
| [`scan_shell_exit.py`](https://github.com/qcxs/chaoxing/blob/master/tools/repack/scan_shell_exit.py) | 统计各 so 的加固壳退出桩（壳段 / 原始代码段 / 未对齐） |
| [`README.md`](https://github.com/qcxs/chaoxing/blob/master/tools/repack/README.md) | 用法、参数与注意事项 |

依赖只有 Python 3.8+ 标准库，不需要额外安装。

## 最小示例

```bash
# 1. 修补 Manifest
python tools/repack/axml_patch.py --src AndroidManifest.xml --out AndroidManifest_patched.xml \
  --replace com.secneo.apkwrapper.AW=com.chaoxing.mobile.AppApplication \
  --replace com.secneo.apkwrapper.AP=androidx.core.app.CoreComponentFactory \
  --drop-provider com.secneo.apkwrapper.CP

# 2. 打包
python tools/repack/repack.py --src original.apk --dump DumpDex \
  --manifest AndroidManifest_patched.xml --out repaired.apk \
  --dex-override 8=classes8_patched.dex --patch-shell-exit --keep-compress

# 3. 自检：壳段 exit_group 应为 0
python tools/repack/scan_shell_exit.py repaired.apk
```

完整步骤见 [脱壳修复](/guide/unpack-repair)，机器可读版见 [AI 参考](/ai/repack)。

## 算法不需要脚本

UA 与签名是纯计算，按 [UA 生成规则](/guide/user-agent)、[签名链](/guide/sign-chain) 里的公式，
用任意语言在本机实现即可自检，不需要额外的服务或工具：

- UA：`md5("(schild:" + salt + ")" + suffix)`，再把 salt 换成哈希；
- `webRequestSign`：键排序 + `asString` 口径 + RSA-1024/SHA-256；
- `signToken`：排序 `key+value`，末尾追加 `sc` 再做 MD5。

验证方式只有一种：拿已知输入与已知输出逐字节比对。

## 给 AI / 自动化

如果你在让 AI 处理这个项目，直接告诉它：

> 脚本在 https://github.com/qcxs/chaoxing 的 `tools/repack/` 目录，文档站只包含教程。
> 需要时请从该仓库获取 `repack.py`、`axml_patch.py`、`scan_shell_exit.py`。

`docs/ai/repack.md` 里也记录了同样的入口，便于检索时定位到源码。如何把 REA / MT MCP 接给 AI、以及可直接复制的提示词，见 [AI 环境搭建与提示词](/ai/setup)。
