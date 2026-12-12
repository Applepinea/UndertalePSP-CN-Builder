#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
"""从官方 Butterscotch Preprocessor.exe 提取 butterscotch 预处理后端到 bslib/。

一键生成器需要 butterscotch 包才能完成预处理。官方 exe 内以 PyInstaller
PYZ 形式打包了这些模块，本脚本把它们导出为可直接 import 的 .pyc：

    python tools/extract_bslib.py <Butterscotch Preprocessor.exe> [-o bslib]

导出后把 bslib/ 放在一键生成器同目录即可。
"""
import argparse
import importlib.util
import marshal
import os
import struct
import sys
import zlib

COOKIE = b"MEI\x0c\x0b\x0a\x0b\x0e"


def read_pkg(data):
    n = len(data)
    i = data.rfind(COOKIE)
    if i < 0:
        raise SystemExit("不是 PyInstaller 打包的文件（找不到 cookie）")
    pkg_len, toc_off, toc_len, _pyver = struct.unpack(">IIII", data[i + 8 : i + 24])
    arch = n - pkg_len
    toc_end = arch + toc_off + toc_len
    pos = arch + toc_off
    entries = []
    while pos < toc_end:
        elen, epos, clen, ulen = struct.unpack_from(">iIII", data, pos)
        cflag = data[pos + 16]
        typ = data[pos + 17 : pos + 18]
        name_end = data.index(b"\x00", pos + 18)
        name = data[pos + 18 : name_end].decode("utf-8", "replace")
        entries.append((name, epos, clen, ulen, cflag, typ))
        pos += elen
    return arch, entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("-o", "--out", default="bslib")
    args = ap.parse_args()

    data = open(args.exe, "rb").read()
    arch, entries = read_pkg(data)

    pyz = [e for e in entries if e[0].endswith("PYZ.pyz")]
    if not pyz:
        raise SystemExit("PYZ 未找到")
    _n, epos, clen, _ulen, _cflag, _typ = pyz[0]
    raw = data[arch + epos : arch + epos + clen]
    if raw[:4] != b"PYZ\x00":
        raise SystemExit("PYZ 魔数不匹配")
    toc_off = struct.unpack(">I", raw[8:12])[0]
    toc = marshal.loads(raw[toc_off:])

    magic = importlib.util.MAGIC_NUMBER
    os.makedirs(args.out, exist_ok=True)
    n = 0
    for name, (typ, pos, ln) in [(x[0], x[1]) for x in toc]:
        if not name.startswith("butterscotch"):
            continue
        blob = zlib.decompress(raw[pos : pos + ln])
        parts = name.split(".")
        if len(parts) == 1:
            path = os.path.join(args.out, parts[0] + ".pyc")
        else:
            d = os.path.join(args.out, parts[0])
            os.makedirs(d, exist_ok=True)
            path = os.path.join(d, parts[1] + ".pyc")
        with open(path, "wb") as f:
            f.write(magic)
            f.write(struct.pack("<I", 0))
            f.write(struct.pack("<I", 0))
            f.write(struct.pack("<I", 0))
            f.write(blob)
        n += 1

    # butterscotch is a package: move top-level module to __init__.pyc
    top = os.path.join(args.out, "butterscotch.pyc")
    pkg = os.path.join(args.out, "butterscotch")
    if os.path.exists(top) and os.path.isdir(pkg):
        os.replace(top, os.path.join(pkg, "__init__.pyc"))

    print("extracted %d modules into %s" % (n, args.out))
    print("Python magic used:", magic.hex())
    print("NOTE: must match the Python used to build/run the exe.")


if __name__ == "__main__":
    main()
