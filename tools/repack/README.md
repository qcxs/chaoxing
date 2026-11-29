# tools/repack

重打包用到的三个脚本，均无固定路径依赖，参数即输入。

| 脚本 | 作用 |
|---|---|
| `axml_patch.py` | 修补二进制 `AndroidManifest.xml`：替换类名、删除 provider |
| `repack.py` | 重打包：删加固残留、换 Manifest、追加真实 dex、屏蔽壳退出、保持压缩方式 |
| `scan_shell_exit.py` | 统计各 so 的加固壳退出桩（壳段 / 原始代码段 / 未对齐） |

## 依赖

Python 3.8+，只用标准库。

## 典型流程

```bash
# 1. 取并修补 Manifest
unzip -o original.apk AndroidManifest.xml
python axml_patch.py --src AndroidManifest.xml --out AndroidManifest_patched.xml \
  --replace com.secneo.apkwrapper.AW=com.chaoxing.mobile.AppApplication \
  --replace com.secneo.apkwrapper.AP=androidx.core.app.CoreComponentFactory \
  --drop-provider com.secneo.apkwrapper.CP

# 2. 打包（DumpDex/ 内为 classes2.dex..classesN.dex）
python repack.py --src original.apk --dump DumpDex \
  --manifest AndroidManifest_patched.xml --out repaired.apk \
  --dex-override 8=classes8_patched.dex --patch-shell-exit --keep-compress

# 3. 自检（壳段 exit_group 应为 0）
python scan_shell_exit.py repaired.apk
```

对齐、签名、安装与验证命令见仓库文档 `docs/guide/unpack-repair.md`。

## 说明

- `--patch-shell-exit` 只改最后一个可执行 PT_LOAD 里的 `exit_group`（`mov x8/w8,#0x5e; svc`），
  原始代码段与 `exit(93)` 不动。
- `--keep-compress` 是必需的：raw 资源被重新压缩会导致第二次启动进入重启循环。
- `scan_shell_exit.py` 在「壳段桩数为 0」时返回码为 1，可直接用于 CI 判定（此时才代表已处理干净）。
