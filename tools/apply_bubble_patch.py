#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
"""把 v10 成品就地升级到带「气泡字体 + 宽窄气泡差异化缩放」的 v6 版本。

本次改动只有两个文件、且都是原地字节改：

  data.win    182 处连续字节段，共 1061 字节
              （CODE[3184] 的跳转钩子 + 两段死区，外加 VARI/FUNC 链表重连）
  EBOOT.PBP   3 个单字节（0x13f0b6 / 0x13f0d2 / 0x14035e，0x67 -> 0x78）

文件大小完全不变，不需要重打包 PBP，也不需要重算 ATLAS/TEXTURES/CLUT。
因此在已有成品上打这个补丁,比重新走一遍 make_cn_diff 快得多。

用法：
    python tools/apply_bubble_patch.py <UNDERTALE_PSP 目录>
    python tools/apply_bubble_patch.py <目录> --dry-run

补丁数据来自同目录下的 bubble_v6_delta.json。
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import zlib


HERE = os.path.dirname(os.path.abspath(__file__))
DELTA_PATH = os.path.join(HERE, "bubble_v6_delta.json")


def read_varint(buf, pos):
    val = 0
    shift = 0
    while True:
        byte = buf[pos]
        pos += 1
        val |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return val, pos
        shift += 7


def apply_data_win(data, manifest):
    raw = zlib.decompress(base64.b64decode(manifest["data_win_delta"]))
    out = bytearray(data)
    pos = 0
    prev = 0
    n_runs = manifest["data_win_runs"]
    for _ in range(n_runs):
        delta, pos = read_varint(raw, pos)
        length, pos = read_varint(raw, pos)
        start = prev + delta
        old = raw[pos : pos + length]
        pos += length
        new = raw[pos : pos + length]
        pos += length
        if out[start : start + length] != old:
            raise RuntimeError(
                "data.win 与 v10 基线不符（偏移 %#x）。\n"
                "请确认这是 v10 版成品，而不是更早或更新的版本。" % start
            )
        out[start : start + length] = new
        prev = start + length
    return bytes(out)


def apply_eboot(data, manifest):
    raw = zlib.decompress(base64.b64decode(manifest["eboot_delta"]))
    out = bytearray(data)
    count, pos = read_varint(raw, 0)
    for _ in range(count):
        off, pos = read_varint(raw, pos)
        old = raw[pos]
        new = raw[pos + 1]
        pos += 2
        if out[off] != old:
            raise RuntimeError(
                "EBOOT.PBP 与 v10 基线不符（偏移 %#x：期望 %#04x，实际 %#04x）"
                % (off, old, out[off])
            )
        out[off] = new
    return bytes(out)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description="Upgrade a v10 build to the v6 bubble/font fixes")
    ap.add_argument("target", help="UNDERTALE_PSP directory")
    ap.add_argument("--dry-run", action="store_true", help="verify only, do not write")
    ap.add_argument("--delta", default=DELTA_PATH, help="path to bubble_v6_delta.json")
    args = ap.parse_args()

    with open(args.delta, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    dw_path = os.path.join(args.target, "data.win")
    eb_path = os.path.join(args.target, "EBOOT.PBP")
    for p in (dw_path, eb_path):
        if not os.path.isfile(p):
            sys.exit("找不到文件：" + p)

    data_win = open(dw_path, "rb").read()
    eboot = open(eb_path, "rb").read()

    base_dw = manifest["baseline"]["data_win_sha256"]
    base_eb = manifest["baseline"]["eboot_sha256"]
    if sha256(data_win) != base_dw:
        sys.exit(
            "data.win 不是 v10 基线，无法升级。\n"
            "  期望 SHA-256: %s\n  实际 SHA-256: %s" % (base_dw, sha256(data_win))
        )
    if sha256(eboot) != base_eb:
        sys.exit(
            "EBOOT.PBP 不是 v10 基线，无法升级。\n"
            "  期望 SHA-256: %s\n  实际 SHA-256: %s" % (base_eb, sha256(eboot))
        )

    new_dw = apply_data_win(data_win, manifest)
    new_eb = apply_eboot(eboot, manifest)

    tgt = manifest["target"]
    if sha256(new_dw) != tgt["data_win_sha256"]:
        sys.exit("data.win 打补丁后校验失败，已中止，未写入任何文件。")
    if len(new_dw) != tgt["data_win_size"]:
        sys.exit("data.win 大小异常，已中止。")
    if sha256(new_eb) != tgt["eboot_sha256"]:
        sys.exit("EBOOT.PBP 打补丁后校验失败，已中止，未写入任何文件。")

    print("data.win    : %d 字节 -> %d 字节，%d 段 / %d 字节改动"
          % (len(data_win), len(new_dw),
             manifest["data_win_runs"], manifest["data_win_changed_bytes"]))
    print("EBOOT.PBP   : %d 字节 -> %d 字节，%d 处单字节改动"
          % (len(eboot), len(new_eb), manifest["eboot_byte_patches"]))
    print("校验通过：%s" % tgt["data_win_sha256"])

    if args.dry_run:
        print("（--dry-run，未写入）")
        return

    # write via temp file + replace so a failure cannot leave a half-patched build
    for path, payload in ((dw_path, new_dw), (eb_path, new_eb)):
        tmp = path + ".new"
        with open(tmp, "wb") as f:
            f.write(payload)
        os.replace(tmp, path)
    print("已写入：%s" % args.target)


if __name__ == "__main__":
    main()
