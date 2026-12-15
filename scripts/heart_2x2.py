# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""将战斗 16×16 心形及小尺寸战斗贴图重绘为严格 2×2 对齐的对称像素画。

原版 16×16 心形（spr_heart 等）及部分小尺寸弹幕/图标在 640×480 战斗房间内按 0.5×
缩小渲染时，由于奇数宽/高或非 2×2 对齐笔画，在 GU_NEAREST 下会出现左右不对称或
笔画缺失。本模块把 ATLAS.BIN / TEXTURES.BIN 中 43 个 16×16 战斗心形 TPAG（按 PC 原版朝向：
正立、倒置、朝左、朝右）以及 15 个小尺寸战斗贴图 / 特殊形状心形 TPAG 替换为严格
2×2 块对齐的像素画（图案由 PC 原图按 2×2 块缩小得到），使 0.5× 点采样既锐利又
与 PC 原版形状、朝向一致。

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


def _rot_cw(pat):
    n = len(pat)
    return ["".join(pat[n - 1 - x][y] for x in range(n)) for y in range(n)]


# 心形朝向：以 PC 原版 data.win 中各精灵的实际朝向为准（与原图非透明像素逐一比对得出）。
#   up    = 尖端朝下的普通心形（spr_heart 等）
#   down  = 上下翻转（尖端朝上：Toriel 战怪物灵魂、黄心倒置、蓝心朝上）
#   left  = 尖端朝左（spr_heartblue_l）
#   right = 尖端朝右（spr_heartblue_r）
_HEART_PATTERNS = {
    "up": _HEART_8X8,
    "down": _HEART_8X8[::-1],
    "left": _rot_cw(_HEART_8X8),
    "right": [row[::-1] for row in _rot_cw(_HEART_8X8)],
}

# 全部 16×16 战斗/菜单/六魂心形 TPAG（含红、黄、紫、绿、蓝、青、橙、受伤闪烁帧及 spr_allsoul）。
# 形状与普通心形不同的 spr_purpleheart / spr_another_heart_placeholder / spr_creditsheart
# 不在此列，改由下方 SMALL_SPRITE_SPECS 按原图单独绘制。
HEART_TPAG_IDS = (
    53, 54, 55, 56, 76, 77, 80, 81, 83, 86, 91, 130, 132, 141, 144,
    362, 363, 417, 418, 906, 907, 1323, 1327, 1541, 1542, 1581,
    1695, 1697, 2149, 2152, 4872, 4875, 5062, 5176, 5179, 5401, 5403,
    5406, 5407, 5412, 5415, 5689, 5690,
)

# 非正立心形的朝向（未列出的均为 "up"）
HEART_ORIENTATION = {
    91: "down",    # spr_torheart
    1581: "down",  # spr_torheart_again
    906: "down",   # spr_yellowheart_pl
    907: "down",
    2149: "down",  # spr_heartblue_u
    2152: "down",
    4872: "down",  # spr_heartyellow_flip
    4875: "down",
    1323: "left",  # spr_heartblue_l
    1327: "left",
    1541: "right",  # spr_heartblue_r
    1542: "right",
}

# 小尺寸战斗/UI 贴图 2×2 块对齐重绘表：
# tpag_id -> (pw, ph, fg_idx, mid_idx, pattern_0_5x)
# 图案由 PC 原版贴图按 2×2 块取多数像素缩小得到（再对原本左右对称的贴图做对称修正），
# 颜色索引对应汉化补丁目标 CLUT4 中该 TPAG 的调色板："#" = fg_idx，"+" = mid_idx，"." = 透明。
SMALL_SPRITE_SPECS = {
    134: (  # spr_heartsmall (9x9 -> 5x5)
        9, 9, 15, 0,
        [
            "##.##",
            "#####",
            "#####",
            ".###.",
            "..#..",
        ],
    ),
    503: (  # spr_smheartbullet (12x12 -> 6x6)
        12, 12, 14, 0,
        [
            ".#..#.",
            "######",
            "######",
            "######",
            ".####.",
            "..##..",
        ],
    ),
    250: (  # spr_smheartbulletb (12x12 -> 6x6)
        12, 12, 1, 0,
        [
            ".#..#.",
            "######",
            "######",
            "######",
            ".####.",
            "..##..",
        ],
    ),
    216: (  # spr_circlebullet_noc (8x8 -> 4x4)
        8, 8, 14, 0,
        [
            ".##.",
            "#..#",
            "#..#",
            ".##.",
        ],
    ),
    139: (  # spr_bulletsm (6x6 -> 3x3)，保持圆形
        6, 6, 15, 0,
        [
            ".#.",
            "###",
            ".#.",
        ],
    ),
    2137: (  # spr_s_bonebul_top (10x6 -> 5x3)
        10, 6, 14, 0,
        [
            "##.##",
            "#####",
            "#####",
        ],
    ),
    1476: (  # spr_s_bonebul_bottom (10x6 -> 5x3)
        10, 6, 14, 0,
        [
            "#####",
            "#####",
            "##.##",
        ],
    ),
    429: (  # spr_flybullet_0 (8x6 -> 4x3)
        8, 6, 15, 0,
        [
            "#..#",
            ".##.",
            ".##.",
        ],
    ),
    430: (  # spr_flybullet_1 (8x4 -> 4x2)
        8, 4, 15, 0,
        [
            "####",
            ".##.",
        ],
    ),
    977: (  # spr_tinyspider_0 (7x5 -> 4x3)
        7, 5, 14, 0,
        [
            ".##.",
            "####",
            "#..#",
        ],
    ),
    1042: (  # spr_xbullet (16x16 -> 8x8)，白色十字 + 黑色描边（"+" = 黑）
        16, 16, 14, 1,
        [
            "#+....+#",
            "##+..+##",
            "+##++##+",
            ".+####+.",
            ".+####+.",
            "+##++##+",
            "##+..+##",
            "#+....+#",
        ],
    ),
    337: (  # spr_winkstar (11x11 -> 5x6)，按五角星轮廓对称手绘
        11, 11, 14, 0,
        [
            "..#..",
            "..#..",
            "#####",
            ".###.",
            ".#.#.",
            ".....",
        ],
    ),
    1187: (  # spr_purpleheart (16x16 -> 8x8)，原图为略歪的手绘心形
        16, 16, 6, 0,
        [
            ".##.###.",
            "########",
            "########",
            "########",
            "########",
            ".######.",
            ".#####..",
            "..###...",
        ],
    ),
    5648: (  # spr_another_heart_placeholder (16x16 -> 8x8)
        16, 16, 11, 0,
        [
            "###.###.",
            "########",
            "########",
            "########",
            "########",
            "########",
            ".######.",
            "..####..",
        ],
    ),
    5874: (  # spr_creditsheart (16x16 -> 8x8)
        16, 16, 15, 0,
        [
            "####.###",
            "########",
            "########",
            "#######.",
            "#######.",
            ".######.",
            "..####..",
            "...##...",
        ],
    ),
}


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


def _apply_pattern_2x2(
    raw: bytearray,
    ax: int,
    ay: int,
    pw: int,
    ph: int,
    pattern: list[str],
    fg_idx: int,
    mid_idx: int,
) -> bool:
    th = len(pattern)
    tw = len(pattern[0])
    char_map = {"#": fg_idx, "+": mid_idx, ".": 0}

    already_ok = True
    for y in range(ph):
        row_pat = pattern[min(y >> 1, th - 1)]
        for x in range(pw):
            want = char_map[row_pat[min(x >> 1, tw - 1)]]
            if _get_pixel_4bpp(raw, ax + x, ay + y) != want:
                already_ok = False
                break
        if not already_ok:
            break
    if already_ok:
        return False

    for y in range(ph):
        row_pat = pattern[min(y >> 1, th - 1)]
        for x in range(pw):
            want = char_map[row_pat[min(x >> 1, tw - 1)]]
            _set_pixel_4bpp(raw, ax + x, ay + y, want)
    return True


def patch_heart_2x2(atlas: bytearray, texbin: bytearray) -> int:
    """原地将 ATLAS.BIN + TEXTURES.BIN 中的 16×16 心形及小尺寸战斗贴图替换为 2×2 对称像素画。

    返回实际修改的 TPAG 数量；若均已是 2×2 对称像素画则返回 0。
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

        pattern = _HEART_PATTERNS[HEART_ORIENTATION.get(ti, "up")]
        if _apply_pattern_2x2(raw, ax, ay, 16, 16, pattern, color_idx, 0):
            modified_aids.add(aid)
            changed_tpags += 1

    for ti, (exp_w, exp_h, fg_idx, mid_idx, pattern) in SMALL_SPRITE_SPECS.items():
        if ti >= n_tpag:
            continue
        aid, ax, ay, pw, ph, _tx, _ty, _bw, _bh, _clut, bpp = struct.unpack_from(
            "<HHHHHHHHHHB", atlas, tpag_base + ti * 21
        )
        if pw != exp_w or ph != exp_h or bpp != 4:
            continue
        if aid not in decoded:
            decoded[aid] = _decode_atlas_rle(texbin, atlas_offsets[aid])
        _hdr, raw = decoded[aid]

        if _apply_pattern_2x2(raw, ax, ay, pw, ph, pattern, fg_idx, mid_idx):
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
