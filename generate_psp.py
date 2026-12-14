#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""Generate the cn Chinese PSP build from PSPreprocessor/result/ + patch/cn_patch.utp."""
import argparse
import hashlib
import json
import lzma
import os
import shutil
import struct
import subprocess
import sys


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def xor_bytes(a: bytes, b: bytes) -> bytes:
    assert len(a) == len(b)
    if not a:
        return b""
    ia = int.from_bytes(a, "little")
    ib = int.from_bytes(b, "little")
    return (ia ^ ib).to_bytes(len(a), "little")


def parse_iff_chunks(data: bytes):
    assert data[:4] == b"FORM", "Not a valid GameMaker FORM data.win"
    chunks = {}
    pos = 8
    n = len(data)
    while pos + 8 <= n:
        tag = data[pos : pos + 4].decode("ascii", errors="replace")
        size = struct.unpack_from("<I", data, pos + 4)[0]
        chunks[tag] = data[pos + 8 : pos + 8 + size]
        pos += 8 + size
    return chunks


def apply_utp(base_dir: str, out_dir: str, utp_path: str, verify_base_hash: bool = True):
    with open(utp_path, "rb") as f:
        magic = f.read(4)
        assert magic == b"UTP1", "Invalid .utp patch file"
        hlen = struct.unpack("<I", f.read(4))[0]
        manifest = json.loads(f.read(hlen).decode("utf-8"))
        blobs = f.read()

    os.makedirs(out_dir, exist_ok=True)

    # 1. Rebuild data.win
    win_info = manifest["files"]["data.win"]
    with open(os.path.join(base_dir, "data.win"), "rb") as f:
        base_win = f.read()

    actual_base_hash = sha256_bytes(base_win)
    if verify_base_hash and actual_base_hash != win_info["base_sha256"]:
        raise RuntimeError(
            f"输入的 data.win 校验不匹配！\n"
            f"期望 SHA-256: {win_info['base_sha256']}\n"
            f"实际 SHA-256: {actual_base_hash}\n"
            f"请确认放入的是对应版本的正版《Undertale》文件。"
        )

    base_chunks = parse_iff_chunks(base_win)
    body = bytearray()
    for ch in manifest["data_win_chunks"]:
        tag = ch["tag"]
        action = ch["action"]
        if action == "copy_base":
            payload = base_chunks[tag]
        elif action == "xor_base":
            comp = blobs[ch["blob_off"] : ch["blob_off"] + ch["blob_len"]]
            payload = xor_bytes(base_chunks[tag], lzma.decompress(comp))
        else:
            comp = blobs[ch["blob_off"] : ch["blob_off"] + ch["blob_len"]]
            payload = lzma.decompress(comp)
        assert sha256_bytes(payload) == ch["sha256"], f"Chunk {tag} hash mismatch"
        body.extend(tag.encode("ascii"))
        body.extend(struct.pack("<I", len(payload)))
        body.extend(payload)

    out_win = b"FORM" + struct.pack("<I", len(body)) + bytes(body)
    assert sha256_bytes(out_win) == win_info["target_sha256"], "Output data.win hash mismatch"
    with open(os.path.join(out_dir, "data.win"), "wb") as f:
        f.write(out_win)
    print(f"[OK] data.win ({len(out_win)} bytes)")

    # 2. Rebuild auxiliary files
    for fn, info in manifest["files"].items():
        if fn == "data.win":
            continue
        bp = os.path.join(base_dir, fn)
        mode = info["mode"]
        if mode == "copy_base":
            with open(bp, "rb") as f:
                data = f.read()
        elif mode == "xor_base":
            with open(bp, "rb") as f:
                b_data = f.read()
            comp = blobs[info["blob_off"] : info["blob_off"] + info["blob_len"]]
            data = xor_bytes(b_data, lzma.decompress(comp))
        else:
            comp = blobs[info["blob_off"] : info["blob_off"] + info["blob_len"]]
            data = lzma.decompress(comp)
        assert sha256_bytes(data) == info["target_sha256"], f"Output {fn} hash mismatch"
        with open(os.path.join(out_dir, fn), "wb") as f:
            f.write(data)
        print(f"[OK] {fn} ({len(data)} bytes)")


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Build Undertale PSP cn Chinese Edition")
    ap.add_argument("--base-dir", default=os.path.join(root, "PSPreprocessor", "result"),
                    help="Directory containing PSPreprocessor output (data.win, ATLAS.BIN, etc.)")
    ap.add_argument("--out-dir", default=os.path.join(root, "UNDERTALE_PSP"),
                    help="Output PSP game directory")
    ap.add_argument("--patch", default=os.path.join(root, "patch", "cn_patch.utp"),
                    help="Path to cn_patch.utp")
    ap.add_argument("--skip-hash-check", action="store_true",
                    help="Skip base data.win SHA-256 check")
    args = ap.parse_args()

    prep_exe = os.path.join(root, "PSPreprocessor", "Butterscotch Preprocessor.exe")
    if not os.path.exists(os.path.join(args.base_dir, "data.win")):
        if sys.platform == "win32" and os.path.exists(prep_exe):
            print("未检测到 PSPreprocessor/result/data.win，正在启动 Butterscotch Preprocessor.exe...")
            subprocess.run([prep_exe], cwd=os.path.join(root, "PSPreprocessor"), check=True)
        else:
            print("错误：未找到 PSPreprocessor/result/data.win。请先将正版 PC 游戏文件放入 PSPreprocessor/ 并运行 Butterscotch Preprocessor.exe。")
            sys.exit(1)

    if not os.path.exists(args.patch):
        print(f"错误：未找到差量补丁 {args.patch}。")
        print("请先用正版预处理目录和 cn 成品运行一次 make_cn_diff.py 生成 cn_patch.utp。")
        sys.exit(1)

    apply_utp(args.base_dir, args.out_dir, args.patch, verify_base_hash=not args.skip_hash_check)

    scripts_dir = os.path.join(root, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from heart_2x2 import patch_heart_2x2
    atlas_p = os.path.join(args.out_dir, "ATLAS.BIN")
    tex_p = os.path.join(args.out_dir, "TEXTURES.BIN")
    if os.path.isfile(atlas_p) and os.path.isfile(tex_p):
        with open(atlas_p, "rb") as f:
            _atlas = bytearray(f.read())
        with open(tex_p, "rb") as f:
            _tex = bytearray(f.read())
        _nh = patch_heart_2x2(_atlas, _tex)
        if _nh:
            with open(atlas_p, "wb") as f:
                f.write(_atlas)
            with open(tex_p, "wb") as f:
                f.write(_tex)
            print(f"[OK] heart_2x2 ({_nh} TPAGs)")

    # Copy cn EBOOT.PBP, CONFIG.JSN, write 0-byte linearfilter.txt (GU_NEAREST for UI/sprites),
    # and copy any remaining extra files from base_dir (like SOUNDBNK.BIN, credits.txt, etc.)
    for extra in ["EBOOT.PBP", "CONFIG.JSN"]:
        src = os.path.join(root, extra)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(args.out_dir, extra))
            print(f"[OK] {extra}")

    with open(os.path.join(args.out_dir, "linearfilter.txt"), "wb") as f:
        pass
    print("[OK] linearfilter.txt (0 bytes)")

    for fn in os.listdir(args.base_dir):
        dst = os.path.join(args.out_dir, fn)
        src = os.path.join(args.base_dir, fn)
        if os.path.isfile(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            print(f"[COPY] {fn}")

    print(f"\n全部完成！请将 {args.out_dir} 文件夹复制到 PSP 记忆棒的 PSP/GAME/ 目录下。")


if __name__ == "__main__":
    main()
