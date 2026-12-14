# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""将战斗 16×16 心形贴图重绘为严格 2×2 对齐的对称像素画。

原版 16×16 心形（spr_heart 等）在 640×480 战斗房间内按 0.5× 缩小至 8×8 时，
由于原图顶部心耳为 7px 奇数宽度，在 GU_NEAREST 下会出现左右不对称。
本模块把 ATLAS.BIN / TEXTURES.BIN 中全部 46 个 16×16 战斗心形 TPAG
替换为严格 2×2 块对齐的 8×8 对称心形，使 0.5× 点采样既锐利又完全对称。

用法::

    from heart_2x2 import patch_heart_2x2
    n_tpags = patch_heart_2x2(atlas, texbin)  # 原地修改 bytearray
"""

import struct

_HEART_8X8 = [
    ".#....#.",
    "###..###",
    "########",
    "########",
    "########",
    ".######.",
    "..####..",
    "...##...",
]

# 全部 16×16 战斗/菜单/六魂心形 TPAG（含红、黄、紫、绿、蓝、青、橙、受伤闪烁帧及 spr_allsoul）
HEART_TPAG_IDS = (
    53, 54, 55, 56, 76, 77, 80, 81, 83, 86, 91, 130, 132, 141, 144,
    362, 363, 417, 418, 906, 907, 1187, 1323, 1327, 1541, 1542, 1581,
    1695, 1697, 2149, 2152, 4872, 4875, 5062, 5176, 5179, 5401, 5403,
    5406, 5407, 5412, 5415, 5648, 5689, 5690, 5874,
)


def _decode_atlas_rle(texbin: bytes, off: int):
    hdr = bytearray(texbin[off : off + 0x80])
    comp_size = struct.unpack_from("<I", hdr, 6)[0]
    comp = texbin[off + 0x80 : off + 0x80 + comp_size]
    raw = bytearray()
    for i in range(0, len(comp), 2):
        raw.extend([comp[i + 1]] * comp[i])
    assert len(raw) == 512 * 256, f"Unexpected 4bpp atlas size: {len(raw)}"
    return hdr, raw


def _encode_atlas_rle(raw: bytes) -> bytes:
    comp = bytearray()
    n = len(raw)
    i = 0
    while i < n:
        val = raw[i]
        run = 1
        while i + run < n and raw[i + run] == val and run < 255:
            run += 1
        comp.append(run)
        comp.append(val)
        i += run
    return bytes(comp)


def _get_pixel_4bpp(raw: bytes, x: int, y: int) -> int:
    b = raw[y * 256 + (x >> 1)]
    return (b >> 4) if (x & 1) else (b & 0x0F)


def _set_pixel_4bpp(raw: bytearray, x: int, y: int, val: int) -> None:
    idx = y * 256 + (x >> 1)
    if x & 1:
        raw[idx] = (raw[idx] & 0x0F) | ((val & 0x0F) << 4)
    else:
        raw[idx] = (raw[idx] & 0xF0) | (val & 0x0F)


def patch_heart_2x2(atlas: bytearray, texbin: bytearray) -> int:
    """原地将 ATLAS.BIN + TEXTURES.BIN 中的 16×16 心形替换为 2×2 对称心形。

    返回实际修改的 TPAG 数量；若均已是 2×2 对称心形则返回 0。
    """
    _ver, n_tpag, _n_tile, n_atlas, _n_mt_tpag, _n_mt_tile = struct.unpack_from("<BHHHHH", atlas, 0)
    atlas_offsets = list(struct.unpack_from(f"<{n_atlas}I", atlas, 11))
    tpag_base = 11 + n_atlas * 4

    decoded = {}
    modified_aids = set()
    changed_tpags = 0

    for ti in HEART_TPAG_IDS:
        if ti >= n_tpag:
            continue
        aid, ax, ay, pw, ph, _tx, _ty, _bw, _bh, _clut, bpp = struct.unpack_from(
            "<HHHHHHHHHHB", atlas, tpag_base + ti * 21
        )
        if pw != 16 or ph != 16 or bpp != 4:
            continue
        if aid not in decoded:
            decoded[aid] = _decode_atlas_rle(texbin, atlas_offsets[aid])
        _hdr, raw = decoded[aid]

        # 提取当前非零调色板索引
        color_idx = 0
        for y in range(ay, ay + 16):
            for x in range(ax, ax + 16):
                v = _get_pixel_4bpp(raw, x, y)
                if v != 0:
                    color_idx = v
                    break
            if color_idx != 0:
                break
        if color_idx == 0:
            continue

        # 检查是否已与目标 2×2 心形一致
        already_ok = True
        for y in range(16):
            row_pat = _HEART_8X8[y >> 1]
            for x in range(16):
                want = color_idx if row_pat[x >> 1] == "#" else 0
                if _get_pixel_4bpp(raw, ax + x, ay + y) != want:
                    already_ok = False
                    break
            if not already_ok:
                break
        if already_ok:
            continue

        for y in range(16):
            row_pat = _HEART_8X8[y >> 1]
            for x in range(16):
                want = color_idx if row_pat[x >> 1] == "#" else 0
                _set_pixel_4bpp(raw, ax + x, ay + y, want)
        modified_aids.add(aid)
        changed_tpags += 1

    if not modified_aids:
        return 0

    new_texbin = bytearray()
    new_offsets = []
    for aid in range(n_atlas):
        new_offsets.append(len(new_texbin))
        if aid in modified_aids:
            hdr, raw = decoded[aid]
            comp = _encode_atlas_rle(raw)
            struct.pack_into("<I", hdr, 6, len(comp))
            new_texbin.extend(hdr)
            new_texbin.extend(comp)
        else:
            old_off = atlas_offsets[aid]
            old_end = atlas_offsets[aid + 1] if aid + 1 < n_atlas else len(texbin)
            new_texbin.extend(texbin[old_off:old_end])

    struct.pack_into(f"<{n_atlas}I", atlas, 11, *new_offsets)
    texbin[:] = new_texbin
    return changed_tpags
