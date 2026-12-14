#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""Generate a deterministic, zero-copyrights chunked delta patch (.utp) from an
official PSPreprocessor output directory to the finished cn Chinese PSP build.
"""
import argparse
import hashlib
import json
import lzma
import os
import struct
import sys

AUX_FILES = ["ATLAS.BIN", "TEXTURES.BIN", "CLUT4.BIN", "CLUT8.BIN"]
HERE = os.path.dirname(os.path.abspath(__file__))


def preprocess_clean_base(base_win_path: str, bslib_dir: str, replacement_dir: str) -> dict:
    """Run the bundled butterscotch backend on the clean data.win, in memory.

    The builder recomputes these files on the user's machine and checks them
    against base_sha256, so the patch base must come from exactly this code
    path, never from a result/ folder that may have been overwritten later.
    """
    sys.path.insert(0, bslib_dir)
    import butterscotch

    with open(base_win_path, "rb") as f:
        data = f.read()
    replacements = {}
    if os.path.isdir(replacement_dir):
        replacements = butterscotch.load_replacements(replacement_dir, log=lambda _m: None)
    r = butterscotch.process_data_win(data, log=lambda _m: None, replacements=replacements,
                                      external_audio_files={})
    return {"ATLAS.BIN": r.atlas_bin, "TEXTURES.BIN": r.textures_bin,
            "CLUT4.BIN": r.clut4_bin, "CLUT8.BIN": r.clut8_bin}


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
    chunks = []
    pos = 8
    n = len(data)
    while pos + 8 <= n:
        tag = data[pos : pos + 4].decode("ascii", errors="replace")
        size = struct.unpack_from("<I", data, pos + 4)[0]
        payload = data[pos + 8 : pos + 8 + size]
        chunks.append((tag, payload))
        pos += 8 + size
    return chunks


def main():
    ap = argparse.ArgumentParser(description="Create cn chunked delta patch (.utp)")
    ap.add_argument("--base-dir", required=True, help="Official PSPreprocessor/result directory")
    ap.add_argument("--target-dir", required=True, help="Finished cn PSP build directory")
    ap.add_argument("--out", default="patch/cn_patch.utp", help="Output .utp patch path")
    ap.add_argument("--bslib", default=os.path.join(HERE, "bslib"),
                    help="bslib/ used by the builder; base aux files are regenerated with it")
    ap.add_argument("--replacement-dir", default=os.path.join(HERE, "PSPreprocessor", "replacement"))
    ap.add_argument("--trust-base-dir", action="store_true",
                    help="Use ATLAS/TEXTURES/CLUT files from --base-dir as-is (old behaviour)")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    manifest = {
        "format": "ut_psp_cn_chunk_patch_v2",
        "files": {},
        "data_win_chunks": [],
    }
    blobs = bytearray()

    def add_blob(raw: bytes) -> tuple[int, int]:
        comp = lzma.compress(raw, preset=6)
        off = len(blobs)
        blobs.extend(comp)
        return off, len(comp)

    # 1. Process data.win by IFF chunks
    base_win_path = os.path.join(args.base_dir, "data.win")
    tgt_win_path = os.path.join(args.target_dir, "data.win")
    with open(base_win_path, "rb") as f:
        base_win = f.read()
    with open(tgt_win_path, "rb") as f:
        tgt_win = f.read()

    base_chunks = {tag: payload for tag, payload in parse_iff_chunks(base_win)}
    tgt_chunks = parse_iff_chunks(tgt_win)

    manifest["files"]["data.win"] = {
        "mode": "iff_chunks",
        "base_sha256": sha256_bytes(base_win),
        "target_sha256": sha256_bytes(tgt_win),
        "target_size": len(tgt_win),
    }

    skipped_bytes = 0
    for tag, t_payload in tgt_chunks:
        t_hash = sha256_bytes(t_payload)
        b_payload = base_chunks.get(tag)
        if b_payload is not None and sha256_bytes(b_payload) == t_hash:
            manifest["data_win_chunks"].append({"tag": tag, "action": "copy_base", "sha256": t_hash})
            skipped_bytes += len(t_payload)
        elif b_payload is not None and len(b_payload) == len(t_payload):
            off, clen = add_blob(xor_bytes(b_payload, t_payload))
            manifest["data_win_chunks"].append({
                "tag": tag,
                "action": "xor_base",
                "sha256": t_hash,
                "blob_off": off,
                "blob_len": clen,
            })
        else:
            off, clen = add_blob(t_payload)
            manifest["data_win_chunks"].append({
                "tag": tag,
                "action": "replace",
                "sha256": t_hash,
                "blob_off": off,
                "blob_len": clen,
            })

    # 2. Process auxiliary binary files produced by PSPreprocessor
    clean_base = None
    if not args.trust_base_dir:
        print("Regenerating base ATLAS/TEXTURES/CLUT from clean data.win with bslib ...")
        clean_base = preprocess_clean_base(base_win_path, args.bslib, args.replacement_dir)
    for fn in AUX_FILES:
        bp = os.path.join(args.base_dir, fn)
        tp = os.path.join(args.target_dir, fn)
        if not os.path.exists(tp):
            continue
        with open(tp, "rb") as f:
            t_data = f.read()
        t_hash = sha256_bytes(t_data)
        b_data = None
        if clean_base is not None:
            b_data = clean_base[fn]
            if os.path.exists(bp):
                with open(bp, "rb") as f:
                    on_disk = f.read()
                if on_disk != b_data:
                    print(f"WARNING: {bp} is not the clean bslib output "
                          f"({sha256_bytes(on_disk)[:12]} != {sha256_bytes(b_data)[:12]}); "
                          "using the regenerated file as base")
        elif os.path.exists(bp):
            with open(bp, "rb") as f:
                b_data = f.read()
        b_hash = sha256_bytes(b_data) if b_data is not None else None

        if b_hash == t_hash:
            manifest["files"][fn] = {
                "mode": "copy_base",
                "base_sha256": b_hash,
                "target_sha256": t_hash,
            }
            skipped_bytes += len(t_data)
        elif b_data is not None and len(b_data) == len(t_data):
            off, clen = add_blob(xor_bytes(b_data, t_data))
            manifest["files"][fn] = {
                "mode": "xor_base",
                "base_sha256": b_hash,
                "target_sha256": t_hash,
                "blob_off": off,
                "blob_len": clen,
            }
        else:
            off, clen = add_blob(t_data)
            manifest["files"][fn] = {
                "mode": "replace",
                "base_sha256": b_hash,
                "target_sha256": t_hash,
                "blob_off": off,
                "blob_len": clen,
            }

    header_bytes = json.dumps(manifest, ensure_ascii=False).encode("utf-8")
    with open(args.out, "wb") as f:
        f.write(b"UTP1")
        f.write(struct.pack("<I", len(header_bytes)))
        f.write(header_bytes)
        f.write(blobs)

    total_sz = os.path.getsize(args.out)
    print(f"Created {args.out} ({total_sz / 1024 / 1024:.2f} MB), skipped {skipped_bytes / 1024 / 1024:.2f} MB of unchanged base data.")


if __name__ == "__main__":
    main()
