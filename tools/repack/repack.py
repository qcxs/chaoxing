#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""学习通重打包器：官方原包 + 脱壳产物 → 可安装的修复包。

只做「删加固壳、换 Manifest、补真实 dex、屏蔽壳的静默退出、保持压缩方式」五件事，
不依赖任何固定路径，全部由参数给出。

示例：
    python repack.py --src original.apk --dump ./DumpDex \
        --manifest AndroidManifest_patched.xml --out repaired.apk \
        --dex-override 8=classes8_patched.dex --patch-shell-exit --keep-compress

参数说明见 README.md 或教程页。
"""
import argparse
import os
import struct
import sys
import zipfile

DEFAULT_DROP_PREFIXES = (
    'lib/arm64-v8a/libDexHelper',
    'assets/meta-data/',
)

# 加固壳里的 exit_group 桩：mov x8/w8, #0x5e ; svc #0
EXIT_GROUP_PATTERNS = (
    b'\xc8\x0b\x80\xd2\x01\x00\x00\xd4',
    b'\xc8\x0b\x80\x52\x01\x00\x00\xd4',
)
NOP = b'\x1f\x20\x03\xd5'

NEW_ENTRY_TIME = (2020, 1, 1, 0, 0, 0)


def _last_exec_segment(data):
    """返回 (file_off, filesz, vaddr)；非 64 位小端 ELF 返回 None。"""
    if len(data) < 64 or data[:4] != b'\x7fELF' or data[4] != 2 or data[5] != 1:
        return None
    try:
        e_phoff = struct.unpack_from('<Q', data, 0x20)[0]
        e_phentsize = struct.unpack_from('<H', data, 0x36)[0]
        e_phnum = struct.unpack_from('<H', data, 0x38)[0]
        last = None
        for i in range(e_phnum):
            o = e_phoff + i * e_phentsize
            p_type, p_flags, p_off, p_vaddr, _, p_filesz, _, _ = \
                struct.unpack_from('<IIQQQQQQ', data, o)
            if p_type == 1 and (p_flags & 1) and p_filesz:  # PT_LOAD | X
                last = (p_off, p_filesz, p_vaddr)
        return last
    except (struct.error, IndexError):
        return None


def patch_shell_exit(data):
    """把最后一个可执行段里 exit_group 桩的 svc 改成 nop，返回 (数据, 命中数)。

    只动加固壳追加段：原始代码段里的退出逻辑（如第三方崩溃 SDK 的 exit(93)）保持原样。
    """
    seg = _last_exec_segment(data)
    if not seg:
        return data, 0
    off, size, vaddr = seg
    end = min(len(data), off + size)
    d = bytearray(data)
    hits = 0
    for pat in EXIT_GROUP_PATTERNS:
        i = d.find(pat, off, end)
        while i >= 0:
            if (vaddr + i - off) % 4 == 0:  # 只认对齐的真实指令
                d[i + 4:i + 8] = NOP
                hits += 1
            i = d.find(pat, i + 1, end)
    return bytes(d), hits


def _should_drop(name, extra):
    if name in extra:
        return True
    return any(name.startswith(p) for p in DEFAULT_DROP_PREFIXES)


def main():
    ap = argparse.ArgumentParser(description='学习通重打包器')
    ap.add_argument('--src', required=True, help='官方原包 apk')
    ap.add_argument('--out', required=True, help='输出 apk')
    ap.add_argument('--dump', default=None, help='脱壳产物目录（内含 classes2.dex..）')
    ap.add_argument('--manifest', default=None, help='修补后的二进制 AndroidManifest.xml')
    ap.add_argument('--dex-override', nargs='*', default=[], metavar='N=PATH',
                    help='替换/指定第 N 个 dex，如 8=classes8_patched.dex')
    ap.add_argument('--replace', nargs='*', default=[], metavar='ENTRY=PATH',
                    help='替换任意 zip 条目')
    ap.add_argument('--drop', nargs='*', default=[], metavar='ENTRY',
                    help='额外删除的 zip 条目（默认已删 libDexHelper*、assets/meta-data/*）')
    ap.add_argument('--patch-shell-exit', action='store_true',
                    help='把各 so 加固壳里 exit_group 的 svc 改成 nop')
    ap.add_argument('--keep-compress', action='store_true',
                    help='保留原包每个条目的压缩方式（raw 资源必须不压缩）')
    args = ap.parse_args()

    overrides = {}
    for kv in args.dex_override:
        k, v = kv.split('=', 1)
        overrides[int(k)] = v
    repl = {}
    for kv in args.replace:
        entry, path = kv.split('=', 1)
        repl[entry] = open(path, 'rb').read()

    man = open(args.manifest, 'rb').read() if args.manifest else None
    src = zipfile.ZipFile(args.src)
    stats = {'dex': 0, 'so_patched': 0, 'stubs': 0, 'dropped': 0}

    with zipfile.ZipFile(args.out, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as out:
        for info in src.infolist():
            name = info.filename
            if _should_drop(name, set(args.drop)):
                stats['dropped'] += 1
                continue
            if name == 'AndroidManifest.xml' and man is not None:
                data = man
            elif name in repl:
                data = repl[name]
            else:
                data = src.read(name)

            if args.patch_shell_exit and name.startswith('lib/') and name.endswith('.so'):
                data, n = patch_shell_exit(data)
                if n:
                    stats['so_patched'] += 1
                    stats['stubs'] += n
                    print('[i] patch-exit %s x%d' % (name, n))

            # Android 11+ 要求 resources.arsc 不压缩且 4 字节对齐
            if name == 'resources.arsc':
                ctype = zipfile.ZIP_STORED
            elif args.keep_compress:
                ctype = info.compress_type
            else:
                ctype = zipfile.ZIP_DEFLATED

            zi = zipfile.ZipInfo(name, date_time=info.date_time)
            zi.compress_type = ctype
            zi.external_attr = info.external_attr
            out.writestr(zi, data)

        if args.dump:
            k = 2
            while k < 64:
                path = overrides.get(k, os.path.join(args.dump, 'classes%d.dex' % k))
                if not os.path.exists(path):
                    if k in overrides:
                        sys.exit('缺少 override dex: %s' % path)
                    break
                zi = zipfile.ZipInfo('classes%d.dex' % k, date_time=NEW_ENTRY_TIME)
                zi.compress_type = zipfile.ZIP_DEFLATED
                out.writestr(zi, open(path, 'rb').read())
                stats['dex'] += 1
                k += 1

    print('[+] %s  %.1f MB  dex+%d  so_patched=%d stubs=%d dropped=%d'
          % (args.out, os.path.getsize(args.out) / 1e6, stats['dex'],
             stats['so_patched'], stats['stubs'], stats['dropped']))


if __name__ == '__main__':
    main()
