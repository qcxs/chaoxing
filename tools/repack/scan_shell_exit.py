#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描 APK 内原生库的「加固壳退出桩」。

判定：
- 桩 = `mov x8/w8, #0x5e ; svc #0`（exit_group，壳自检失败时自杀）
- 位置 = 最后一个可执行 PT_LOAD（壳追加段）；原始代码段内的桩单独列出

用法：
    python scan_shell_exit.py app.apk
    python scan_shell_exit.py ./libs
"""
import argparse
import os
import struct
import sys
import zipfile

EXIT_GROUP = (
    (b'\xc8\x0b\x80\xd2\x01\x00\x00\xd4', 'exit_group x8'),
    (b'\xc8\x0b\x80\x52\x01\x00\x00\xd4', 'exit_group w8'),
)
EXIT93 = (
    (b'\xa8\x0b\x80\xd2\x01\x00\x00\xd4', 'exit x8'),
    (b'\xa8\x0b\x80\x52\x01\x00\x00\xd4', 'exit w8'),
)


def segments(data):
    if len(data) < 64 or data[:4] != b'\x7fELF' or data[4] != 2 or data[5] != 1:
        return None
    e_phoff = struct.unpack_from('<Q', data, 0x20)[0]
    e_phentsize = struct.unpack_from('<H', data, 0x36)[0]
    e_phnum = struct.unpack_from('<H', data, 0x38)[0]
    out = []
    for i in range(e_phnum):
        o = e_phoff + i * e_phentsize
        p_type, p_flags, p_off, p_vaddr, _, p_filesz, _, _ = \
            struct.unpack_from('<IIQQQQQQ', data, o)
        if p_type == 1:
            out.append((p_off, p_filesz, p_vaddr, p_flags))
    return out


def scan_one(name, data):
    segs = segments(data)
    if not segs:
        return None
    execs = [s for s in segs if s[3] & 1]
    last = execs[-1] if execs else None
    rows = []
    for pats, kind in ((EXIT_GROUP, 'exit_group'), (EXIT93, 'exit(93)')):
        for pat, label in pats:
            i = data.find(pat)
            while i >= 0:
                where = 'other'
                aligned = None
                for s in execs:
                    if s[0] <= i < s[0] + s[1]:
                        va = s[2] + i - s[0]
                        aligned = (va % 4 == 0)
                        where = 'shell' if s is last else 'code'
                        break
                rows.append((kind, i, where, aligned))
                i = data.find(pat, i + 1)
    if not rows:
        return []
    return rows


def iter_so(args):
    if args.path.lower().endswith('.apk'):
        z = zipfile.ZipFile(args.path)
        for n in z.namelist():
            if n.startswith('lib/') and n.endswith('.so'):
                yield n.split('/')[-1], z.read(n)
    else:
        for n in sorted(os.listdir(args.path)):
            if n.endswith('.so'):
                yield n, open(os.path.join(args.path, n), 'rb').read()


def main():
    ap = argparse.ArgumentParser(description='扫描加固壳退出桩')
    ap.add_argument('path', help='apk 或包含 .so 的目录')
    a = ap.parse_args()

    total = shell = code = unaligned = 0
    exit93 = 0
    rows = []
    for name, data in iter_so(a):
        r = scan_one(name, data)
        if not r:
            continue
        g = [x for x in r if x[0] == 'exit_group']
        e = [x for x in r if x[0] != 'exit_group']
        rows.append((name, len(g), len(e), g, e))
        total += len(r)
        shell += sum(1 for x in g if x[2] == 'shell')
        code += sum(1 for x in g if x[2] == 'code')
        unaligned += sum(1 for x in r if x[3] is False)
        exit93 += len(e)

    print('%-40s %8s %8s %s' % ('lib', 'exit_grp', 'exit(93)', 'note'))
    for name, ng, ne, g, e in rows:
        notes = []
        if any(x[2] == 'code' for x in g):
            notes.append('exit_group 在原始代码段')
        if any(x[3] is False for x in e + g):
            notes.append('存在未对齐命中')
        print('%-40s %8d %8d %s' % (name, ng, ne, ','.join(notes)))

    print('\n汇总: 库=%d  exit_group=%d（壳段 %d / 代码段 %d）  exit(93)=%d  未对齐=%d'
          % (len(rows), shell + code, shell, code, exit93, unaligned))
    print('判定: 壳段 exit_group > 0 表示该库需要 --patch-shell-exit；'
          '代码段的退出不属于加固壳，处理前需人工确认。')
    return 0 if (shell + code) else 1


if __name__ == '__main__':
    sys.exit(main())
