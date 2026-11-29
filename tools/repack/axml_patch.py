#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""二进制 AndroidManifest.xml（AXML）修补器。

- 替换 string pool 中指定字符串（字符串数量与索引不变，仅重建 pool chunk）
- 删除指定的 <provider> 元素（start/end chunk 成对删除）

AXML 内部只通过 string index 引用字符串，因此重建 pool 后其它 chunk 的偏移顺移是安全的。

示例：
    python axml_patch.py --src AndroidManifest.xml --out AndroidManifest_patched.xml \
        --replace com.secneo.apkwrapper.AW=com.chaoxing.mobile.AppApplication \
        --replace com.secneo.apkwrapper.AP=androidx.core.app.CoreComponentFactory \
        --drop-provider com.secneo.apkwrapper.CP
"""
import argparse
import struct


def u16(d, o):
    return struct.unpack_from('<H', d, o)[0]


def u32(d, o):
    return struct.unpack_from('<I', d, o)[0]


def read_utf16_pool(d, off):
    hsize = u16(d, off + 2)
    size = u32(d, off + 4)
    count = u32(d, off + 8)
    style_count = u32(d, off + 12)
    flags = u32(d, off + 16)
    strings_start = u32(d, off + 20)
    if flags & 0x100:
        raise SystemExit('不支持 UTF-8 string pool')
    offsets = struct.unpack_from('<%dI' % count, d, off + hsize)
    base = off + strings_start
    strings = []
    for so in offsets:
        p = base + so
        n = u16(d, p)
        p += 2
        if n & 0x8000:
            n = ((n & 0x7fff) << 16) | u16(d, p)
            p += 2
        strings.append(d[p:p + n * 2].decode('utf-16-le'))
    return {'strings': strings, 'size': size}


def build_utf16_pool(strings):
    data = bytearray()
    offsets = []
    for s in strings:
        offsets.append(len(data))
        b = s.encode('utf-16-le')
        n = len(b) // 2
        if n > 0x7fff:
            data += struct.pack('<HH', ((n >> 16) & 0x7fff) | 0x8000, n & 0xffff)
        else:
            data += struct.pack('<H', n)
        data += b
        data += b'\x00\x00'
    while len(data) % 4:
        data += b'\x00'
    hsize = 28
    strings_start = hsize + 4 * len(strings)
    total = strings_start + len(data)
    hdr = struct.pack('<HHIIIIII', 0x0001, hsize, total, len(strings), 0, 0x000, strings_start, 0)
    return hdr + b''.join(struct.pack('<I', o) for o in offsets) + bytes(data)


def chunk_list(d, start, end):
    out = []
    off = start
    while off < end:
        t = u16(d, off)
        sz = u32(d, off + 4)
        if sz == 0:
            break
        out.append((off, sz, t))
        off += sz
    return out


def elem_info(d, off):
    hs = u16(d, off + 2)
    ext = off + hs
    name = u32(d, ext + 4)
    a_start = u16(d, ext + 8)
    a_size = u16(d, ext + 10)
    a_count = u16(d, ext + 12)
    attrs = []
    for i in range(a_count):
        a = ext + a_start + i * a_size
        an = u32(d, a + 4)
        raw = u32(d, a + 8)
        dtype = d[a + 15]
        dat = u32(d, a + 16)
        attrs.append((an, raw if raw != 0xffffffff else None, dtype, dat))
    return name, attrs


def main():
    ap = argparse.ArgumentParser(description='AXML 修补器')
    ap.add_argument('--src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--replace', nargs='*', default=[], metavar='OLD=NEW')
    ap.add_argument('--drop-provider', nargs='*', default=[], metavar='NAME')
    args = ap.parse_args()

    d = open(args.src, 'rb').read()
    pool_off = 8
    pool = read_utf16_pool(d, pool_off)
    strings = pool['strings']

    for kv in args.replace:
        old, new = kv.split('=', 1)
        hits = [i for i, s in enumerate(strings) if s == old]
        if not hits:
            print('[!] 未找到字符串: %s' % old)
        for i in hits:
            strings[i] = new
        print('[i] replace %r -> %r hits=%d' % (old, new, len(hits)))

    new_pool = build_utf16_pool(strings)
    rest_start = pool_off + pool['size']
    rest = bytearray(d[rest_start:])

    for prov in args.drop_provider:
        chunks = chunk_list(d, rest_start, len(d))
        stack = []
        target = None
        for off, sz, t in chunks:
            if t == 0x0102:
                name_idx, attrs = elem_info(d, off)
                nm = strings[name_idx] if name_idx < len(strings) else ''
                name_val = None
                for an, raw, dtype, dat in attrs:
                    if an < len(strings) and strings[an] == 'name' and dtype == 0x03:
                        name_val = strings[dat]
                if nm == 'provider' and name_val == prov and target is None:
                    target = [off - rest_start, None, len(stack)]
                stack.append(off)
            elif t == 0x0103:
                if stack:
                    stack.pop()
                    if target and target[1] is None and len(stack) == target[2]:
                        target[1] = off + sz - rest_start
        if target and target[1]:
            del rest[target[0]:target[1]]
            print('[i] drop provider %s' % prov)
        else:
            print('[!] 未找到 provider: %s' % prov)

    header = bytearray(d[:8])
    body = new_pool + bytes(rest)
    struct.pack_into('<I', header, 4, 8 + len(body))
    open(args.out, 'wb').write(bytes(header) + body)
    print('[+] %s  %d bytes' % (args.out, len(header) + len(body)))


if __name__ == '__main__':
    main()
