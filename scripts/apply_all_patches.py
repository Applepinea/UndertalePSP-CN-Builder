# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.

import io
import json
import os
import struct
from PIL import Image, ImageDraw

from bubble_font import patch_bubble_font, patch_bubble_eboot
from eboot_sharp_bubble import patch_eboot_sharp_bubble
from heart_2x2 import patch_heart_2x2

GAME_DIR = "work/game"
ORIG_DIR = "work/orig"

with open(os.path.join(ORIG_DIR, "data.win"), "rb") as f:
    data = bytearray(f.read())
with open(os.path.join(ORIG_DIR, "ATLAS.BIN"), "rb") as f:
    atlas = bytearray(f.read())
with open(os.path.join(ORIG_DIR, "TEXTURES.BIN"), "rb") as f:
    texbin = bytes(f.read())
with open(os.path.join(ORIG_DIR, "EBOOT.PBP"), "rb") as f:
    eb = bytearray(f.read())
with open(os.path.join(ORIG_DIR, "CONFIG.JSN"), "r", encoding="utf-8") as f:
    cfg = json.load(f)

# ---------------------------------------------------------------------------
# 1. Repack 512px-crossing glyphs + add custom ○ (U+25CB), × (U+00D7), △ (U+25B3)
# ---------------------------------------------------------------------------
txtr_off = 0x1060607
tcount = struct.unpack_from("<I", data, txtr_off)[0]
tptrs = struct.unpack_from(f"<{tcount}I", data, txtr_off + 4)

def load_txtr(tid):
    _unk, png_off = struct.unpack_from("<II", data, tptrs[tid])
    iend = data.find(b"IEND", png_off)
    return Image.open(io.BytesIO(data[png_off:iend+8])).convert("RGBA")

ver, n_tpag, n_tile, n_atlas, n_mt_tpag, n_mt_tile = struct.unpack_from("<BHHHHH", atlas, 0)
atlas_offsets = list(struct.unpack_from(f"<{n_atlas}I", atlas, 11))

def decode_atlas_raw(aid):
    off = atlas_offsets[aid]
    hdr = texbin[off : off + 0x80]
    comp_size = struct.unpack_from("<I", hdr, 6)[0]
    comp = texbin[off + 0x80 : off + 0x80 + comp_size]
    raw = bytearray()
    for i in range(0, len(comp), 2):
        raw.extend([comp[i+1]] * comp[i])
    assert len(raw) == 512 * 256, f"Atlas {aid} len={len(raw)}"
    return bytearray(hdr), raw

def encode_atlas_rle(raw):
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

def set_pixel_4bpp(raw, x, y, val):
    idx = y * 256 + (x >> 1)
    if x & 1:
        raw[idx] = (raw[idx] & 0x0F) | ((val & 0x0F) << 4)
    else:
        raw[idx] = (raw[idx] & 0xF0) | (val & 0x0F)

mt_off = 11 + n_atlas * 4 + n_tpag * 21 + n_tile * 31
mt_tpags = {}
for i in range(n_mt_tpag):
    tpag_idx, n_pieces, tx, ty, bw, bh = struct.unpack_from("<HHHHHH", atlas, mt_off)
    mt_off += 12
    pieces = []
    for p in range(n_pieces):
        p_off = mt_off
        aid, ax, ay, pw, ph, ox, oy, clut, bpp = struct.unpack_from("<HHHHHHHHB", atlas, mt_off)
        mt_off += 17
        pieces.append({
            "off": p_off, "aid": aid, "ax": ax, "ay": ay,
            "pw": pw, "ph": ph, "ox": ox, "oy": oy, "clut": clut, "bpp": bpp
        })
    mt_tpags[tpag_idx] = pieces

# Pixel-art 9x13 icons (body in rows 3..11) for Font[2] (and scaled/drawn for other fonts)
CIRCLE_9x13 = [
    ".........",
    ".........",
    ".........",
    "..#####..",
    ".##...##.",
    "##.....##",
    "##.....##",
    "##.....##",
    "##.....##",
    "##.....##",
    ".##...##.",
    "..#####..",
    ".........",
]

CROSS_9x13 = [
    ".........",
    ".........",
    ".........",
    "##.....##",
    "###...###",
    ".##...##.",
    "..##.##..",
    "...###...",
    "..##.##..",
    ".##...##.",
    "###...###",
    "##.....##",
    ".........",
]

TRIANGLE_9x13 = [
    ".........",
    ".........",
    ".........",
    "...###...",
    "..##.##..",
    "..##.##..",
    ".##...##.",
    ".##...##.",
    "##.....##",
    "##.....##",
    "#########",
    "#########",
    ".........",
]

CIRCLE_5x13 = [
    ".....",
    ".....",
    ".....",
    ".....",
    ".###.",
    "#...#",
    "#...#",
    "#...#",
    ".###.",
    ".....",
    ".....",
    ".....",
    ".....",
]
CROSS_5x13 = [
    ".....",
    ".....",
    ".....",
    ".....",
    "#...#",
    ".#.#.",
    "..#..",
    ".#.#.",
    "#...#",
    ".....",
    ".....",
    ".....",
    ".....",
]
TRIANGLE_5x13 = [
    ".....",
    ".....",
    ".....",
    ".....",
    "..#..",
    ".#.#.",
    ".#.#.",
    "#...#",
    "#####",
    ".....",
    ".....",
    ".....",
    ".....",
]

CIRCLE_7x13 = [
    ".......",
    ".......",
    ".......",
    "..###..",
    ".#...#.",
    "#.....#",
    "#.....#",
    "#.....#",
    ".#...#.",
    "..###..",
    ".......",
    ".......",
    ".......",
]
CROSS_7x13 = [
    ".......",
    ".......",
    ".......",
    "#.....#",
    ".#...#.",
    "..#.#..",
    "...#...",
    "..#.#..",
    ".#...#.",
    "#.....#",
    ".......",
    ".......",
    ".......",
]
TRIANGLE_7x13 = [
    ".......",
    ".......",
    ".......",
    "...#...",
    "..#.#..",
    "..#.#..",
    ".#...#.",
    ".#...#.",
    "#.....#",
    "#######",
    ".......",
    ".......",
    ".......",
]
LBRACKET_SHIFT3_7x13 = [
    ".......",
    ".......",
    ".......",
    "...####",
    "...##..",
    "...##..",
    "...##..",
    "...##..",
    "...##..",
    "...##..",
    "...##..",
    "...####",
    ".......",
]

def make_icon_bitmap(kind, w, h, top_pad, bot_pad):
    """Returns w x h list of 0/1 pixels."""
    kind = {0x00D8: 0x25CB, 0x00DE: 0x25B3}.get(kind, kind)
    if w == 7 and h == 13 and top_pad == 3:
        pat = {0x25CB: CIRCLE_7x13, 0x00D7: CROSS_7x13, 0x25B3: TRIANGLE_7x13}[kind]
        return [[1 if c == "#" else 0 for c in row] for row in pat]
    if w == 5 and h == 13 and top_pad == 4:
        pat = {0x25CB: CIRCLE_5x13, 0x00D7: CROSS_5x13, 0x25B3: TRIANGLE_5x13}[kind]
        return [[1 if c == "#" else 0 for c in row] for row in pat]
    if w == 9 and h == 13 and top_pad == 3:
        pat = {0x25CB: CIRCLE_9x13, 0x00D7: CROSS_9x13, 0x25B3: TRIANGLE_9x13}[kind]
        return [[1 if c == '#' else 0 for c in row] for row in pat]

    # Render at 4x supersampling for crisp scaled fonts (e.g. Font[1] 18x26, Font[4,8,9])
    S = 4
    img = Image.new("L", (w * S, h * S), 0)
    draw = ImageDraw.Draw(img)
    y0 = top_pad * S
    y1 = (h - bot_pad) * S - 1
    x0 = 0
    x1 = w * S - 1
    stroke = max(S, int(round(min(x1 - x0, y1 - y0) * 0.20)))
    if kind == 0x25CB:  # ○
        draw.ellipse([x0, y0, x1, y1], outline=255, width=stroke)
    elif kind == 0x00D7:  # ×
        m = stroke // 2
        draw.line([x0 + m, y0 + m, x1 - m, y1 - m], fill=255, width=stroke)
        draw.line([x1 - m, y0 + m, x0 + m, y1 - m], fill=255, width=stroke)
    elif kind == 0x25B3:  # △
        cx = (x0 + x1) // 2
        pts = [(cx, y0), (x1, y1), (x0, y1)]
        draw.polygon(pts, fill=255)
        # Carve inner triangle
        inset_y_top = int(stroke * 1.6)
        inset_x = int(stroke * 1.35)
        inset_y_bot = stroke
        inner = [(cx, y0 + inset_y_top), (x1 - inset_x, y1 - inset_y_bot), (x0 + inset_x, y1 - inset_y_bot)]
        draw.polygon(inner, fill=0)

    small = img.resize((w, h), Image.Resampling.BILINEAR)
    return [[1 if small.getpixel((px, py)) >= 110 else 0 for px in range(w)] for py in range(h)]

# Font spec for custom icons: (w, h, shift, offset, top_pad, bot_pad)
# Note: Butterscotch PSP ignores glyph.offset during rendering (treats as 0).
# In Font[1] (obj_base_writer), '[' (w=8) advances 14px -> 6px left gap.
# ○/△ (ord>1024) advance 19px -> w=13 gives 6px right gap (6px left, 6px right!).
# × (ord<=1024) advances 14px -> w=9 gives 5px right gap (6px left, 5px right!).
ICON_SPECS = {
    1: (9, 26, 11, 0, 8, 9),
    2: (7, 13, 8, 0, 3, 3),
    4: (11, 15, 13, 1, 3, 1),
    8: (12, 16, 14, 1, 3, 2),
    9: (14, 18, 16, 1, 4, 2),
}
ICON_SPECS_CROSS_OVERRIDE = {
    1: (9, 26, 11, 0, 8, 9),
}

# Unused CJK slots to repurpose: 0x5623 -> 0x25CB (○), 0x5624 -> 0x00D7 (×), 0x62C7 -> 0x25B3 (△)
REMAP_CH = {
    0x5623: 0x00D8,
    0x5624: 0x00D7,
    0x62C7: 0x00DE,
}

FONT_JOBS = [
    (1, 26, 6550, [(7, 2, 510), (15, 2, 510)]),
    (2, 27, 6551, [(7, 2, 254)]),
    (4, 28, 6552, [(7, 2, 254)]),
    (5, 29, 6553, [(3, 322, 510)]),
    (8, 30, 6554, [(7, 2, 510)]),
    (9, 31, 6555, [(7, 2, 510)]),
]

font_off = 0x1ea530
fcount = struct.unpack_from("<I", data, font_off)[0]
fptrs = struct.unpack_from(f"<{fcount}I", data, font_off + 4)
modified_atlases = {}

def get_atlas_buf(aid):
    if aid not in modified_atlases:
        modified_atlases[aid] = decode_atlas_raw(aid)
    return modified_atlases[aid]

for font_idx, txtr_id, mt_id, targets in FONT_JOBS:
    p = fptrs[font_idx]
    gcount = struct.unpack_from("<I", data, p + 0x28)[0]
    g_ptrs = list(struct.unpack_from(f"<{gcount}I", data, p + 0x2c))
    txtr_img = load_txtr(txtr_id)
    pieces = mt_tpags[mt_id]

    crossing = []
    for gp in g_ptrs:
        ch, x, y, w, h, shift, offset = struct.unpack_from("<HHHHHhh", data, gp)
        if w > 0 and h > 0 and ch not in REMAP_CH:
            if (x // 512) != ((x + w - 1) // 512) or (y // 512) != ((y + h - 1) // 512):
                crossing.append((gp, ch, x, y, w, h))

    t_idx = 0
    cur_x = 2
    cur_y = targets[t_idx][1]
    row_h = 0

    for pi, _, _ in targets:
        tpc = pieces[pi]
        if tpc["clut"] != 295:
            struct.pack_into("<H", atlas, tpc["off"] + 14, 295)
            tpc["clut"] = 295

    def alloc_rect(w, h):
        global t_idx, cur_x, cur_y, row_h
        while True:
            _, _y_min, y_max = targets[t_idx]
            pc = pieces[targets[t_idx][0]]
            if cur_x + w + 2 > pc["pw"]:
                cur_x = 2
                cur_y += row_h + 2
                row_h = 0
            if cur_y + h + 2 <= y_max:
                break
            t_idx += 1
            assert t_idx < len(targets), f"Out of space in Font[{font_idx}]!"
            cur_x = 2
            cur_y = targets[t_idx][1]
            row_h = 0
        rx, ry = cur_x, cur_y
        cur_x += w + 2
        if h > row_h:
            row_h = h
        return pc, rx, ry

    for gp, ch, ox, oy, w, h in crossing:
        pc, rx, ry = alloc_rect(w, h)
        _, raw = get_atlas_buf(pc["aid"])
        dst_ax, dst_ay = pc["ax"] + rx, pc["ay"] + ry
        for py in range(h):
            for px in range(w):
                _, _, _, a = txtr_img.getpixel((ox + px, oy + py))
                set_pixel_4bpp(raw, dst_ax + px, dst_ay + py, 2 if a >= 128 else 0)
        struct.pack_into("<HH", data, gp + 2, pc["ox"] + rx, pc["oy"] + ry)

    if font_idx in ICON_SPECS:
        lbrack_metrics = None
        for gp in g_ptrs:
            if struct.unpack_from("<H", data, gp)[0] == 0x005b:
                lbrack_metrics = struct.unpack_from("<HHHHHhh", data, gp)
                break
        for gp in g_ptrs:
            ch = struct.unpack_from("<H", data, gp)[0]
            if ch == 0x68da:
                if font_idx == 2:
                    iw, ih, ishift, ioff = 7, 13, 8, 0
                    pc, rx, ry = alloc_rect(iw, ih)
                    _, raw = get_atlas_buf(pc["aid"])
                    dst_ax, dst_ay = pc["ax"] + rx, pc["ay"] + ry
                    for py in range(ih):
                        for px in range(iw):
                            set_pixel_4bpp(raw, dst_ax + px, dst_ay + py, 2 if LBRACKET_SHIFT3_7x13[py][px] == "#" else 0)
                    struct.pack_into("<HHHHHhh", data, gp, 0x00A4, pc["ox"] + rx, pc["oy"] + ry, iw, ih, ishift, ioff)
                else:
                    _, lx, ly, lw, lh, lshift, loff = lbrack_metrics
                    struct.pack_into("<HHHHHhh", data, gp, 0x00A4, lx, ly, lw, lh, lshift, loff)
                continue
            if ch in REMAP_CH:
                new_ch = REMAP_CH[ch]
                if new_ch == 0x00D7 and font_idx in ICON_SPECS_CROSS_OVERRIDE:
                    iw, ih, ishift, ioff, top_p, bot_p = ICON_SPECS_CROSS_OVERRIDE[font_idx]
                else:
                    iw, ih, ishift, ioff, top_p, bot_p = ICON_SPECS[font_idx]
                bmp = make_icon_bitmap(new_ch, iw, ih, top_p, bot_p)
                pc, rx, ry = alloc_rect(iw, ih)
                _, raw = get_atlas_buf(pc["aid"])
                dst_ax, dst_ay = pc["ax"] + rx, pc["ay"] + ry
                for py in range(ih):
                    for px in range(iw):
                        set_pixel_4bpp(raw, dst_ax + px, dst_ay + py, 2 if bmp[py][px] else 0)
                struct.pack_into("<HHHHHhh", data, gp, new_ch, pc["ox"] + rx, pc["oy"] + ry, iw, ih, ishift, ioff)

        # Re-sort g_ptrs by character codepoint in-place!
        g_ptrs.sort(key=lambda ptr: struct.unpack_from("<H", data, ptr)[0])
        struct.pack_into(f"<{gcount}I", data, p + 0x2c, *g_ptrs)
        print(f"Font[{font_idx}]: repacked {len(crossing)} crossing + added ○/×/△ icons, sorted={gcount}")

new_texbin = bytearray()
new_offsets = []
for aid in range(n_atlas):
    new_offsets.append(len(new_texbin))
    if aid in modified_atlases:
        hdr, raw = modified_atlases[aid]
        comp = encode_atlas_rle(raw)
        struct.pack_into("<I", hdr, 6, len(comp))
        new_texbin.extend(hdr)
        new_texbin.extend(comp)
    else:
        old_off = atlas_offsets[aid]
        old_end = atlas_offsets[aid + 1] if aid + 1 < n_atlas else len(texbin)
        new_texbin.extend(texbin[old_off:old_end])

struct.pack_into(f"<{n_atlas}I", atlas, 11, *new_offsets)

# ---------------------------------------------------------------------------
# 2. Patch CODE[55] (scr_namingscreen) to remove fullscreen line
# ---------------------------------------------------------------------------
assert struct.unpack_from("<I", data, 0x7711b4)[0] == 0x0c83
struct.pack_into("<I", data, 0x7711b4, 0x0c84)        # instr[3] = 'quit'
assert struct.unpack_from("<I", data, 0x7711e0)[0] == 0x840f0005
struct.pack_into("<I", data, 0x7711e0, 0x840f0004)    # num_instr = 4
assert struct.unpack_from("<I", data, 0x77151c)[0] == 0x840f008c
struct.pack_into("<I", data, 0x77151c, 0x840f007a)    # hp0 y = 122

# Patch CODE[526] (obj_quittingmessage_Draw_0) fade-in step 0.1 -> 0.027 (~30 frames / 1s)
assert abs(struct.unpack_from("<d", data, 0x940304)[0] - 0.1) < 1e-9
struct.pack_into("<d", data, 0x940304, 0.027)

# ---------------------------------------------------------------------------
# 3. Patch STRG strings (zero size change, reusing freed tail space)
# ---------------------------------------------------------------------------
strg_off = 0xc8f858
scnt = struct.unpack_from("<I", data, strg_off)[0]

def get_sp(idx):
    return struct.unpack_from("<I", data, strg_off + 4 + idx * 4)[0]

def set_sp(idx, ptr):
    struct.pack_into("<I", data, strg_off + 4 + idx * 4, ptr)

def write_str_at(ptr, text):
    b = text.encode("utf-8")
    struct.pack_into("<I", data, ptr, len(b))
    data[ptr + 4 : ptr + 4 + len(b)] = b
    data[ptr + 4 + len(b)] = 0
    return ptr + 4 + len(b) + 1

# Shorter/equal in-place replacements
inplace = {
    31498: "[START+SELECT]",
    31480: "[PRESS START]",
    35001: "\u00a4\u00d7]",
    35002: "\u00a4\u00d8]",
}
for idx, txt in inplace.items():
    sp = get_sp(idx)
    old_len = struct.unpack_from("<I", data, sp)[0]
    new_len = len(txt.encode("utf-8"))
    assert new_len <= old_len, f"STRG[{idx}] too long: {new_len} > {old_len}"
    write_str_at(sp, txt)

# Freed space from 19750, 19752, and unused/replaced slots 31496, 31485, 31488, 31491
free_pools = []

sp_19750 = get_sp(19750)
old_end_19750 = sp_19750 + 4 + struct.unpack_from("<I", data, sp_19750)[0] + 1
new_end_19750 = write_str_at(sp_19750, "\\X第 一 步 ..^1.按 下 &\u00a4\u00de]键 &以 开 启 &“ \\R约 会 面 板 \\X。 ” /")
free_pools.append([new_end_19750, old_end_19750 - new_end_19750])

sp_19752 = get_sp(19752)
old_end_19752 = sp_19752 + 4 + struct.unpack_from("<I", data, sp_19752)[0] + 1
new_end_19752 = write_str_at(sp_19752, "\\X第 一 步 ..^1.按 下 &\u00a4\u00de]键 &以 开 启 &“ \\R友 谊 面 板 \\X。 ” /")
free_pools.append([new_end_19752, old_end_19752 - new_end_19752])

for r_idx in (31496, 31485, 31488, 31491):
    sp_r = get_sp(r_idx)
    old_end_r = sp_r + 4 + struct.unpack_from("<I", data, sp_r)[0] + 1
    free_pools.append([sp_r, old_end_r - sp_r])

longer = {
    31485: "[\u00d8 圆圈]",
    31491: "[\u00de 三角]",
    31488: "[× 叉号]",
    6307: "\u00a4\u00d8]",
    6309: "\u00a4\u00d7]",
    6310: "\u00a4\u00de]",
}
for idx, txt in longer.items():
    need = 4 + len(txt.encode("utf-8")) + 1
    placed = False
    for pool in sorted(free_pools, key=lambda p: p[1]):
        if pool[1] >= need:
            write_str_at(pool[0], txt)
            set_sp(idx, pool[0])
            pool[0] += need
            pool[1] -= need
            placed = True
            break
    assert placed, f"No free pool space for STRG[{idx}] (need {need})"

# ---------------------------------------------------------------------------
# 4. Patch EBOOT.PBP (DATA.PSP) for multi-button combo mask matching & CONFIG.JSN
# ---------------------------------------------------------------------------
DATA_PSP_OFF = 0x24e1e
TEXT_VA = 0x08804000
TEXT_ELF_OFF = 0x100

def patch_mips(va, words):
    off = DATA_PSP_OFF + TEXT_ELF_OFF + (va - TEXT_VA)
    for i, w in enumerate(words):
        struct.pack_into("<I", eb, off + i * 4, w)

def j_insn(target_va):
    return 0x08000000 | ((target_va >> 2) & 0x03FFFFFF)

# Verify original instructions at 0x08804d30..0x08804d34
chk_off = DATA_PSP_OFF + TEXT_ELF_OFF + (0x08804d30 - TEXT_VA)
assert struct.unpack_from("<2I", eb, chk_off) == (0x02221824, 0x1460fff3)

# Verify 0x08804cfc..0x08804d00 and caves 0x08919960..0x089199b0 & 0x089199c0..0x08919a04
chk_analog_off = DATA_PSP_OFF + TEXT_ELF_OFF + (0x08804cfc - TEXT_VA)
assert struct.unpack_from("<2I", eb, chk_analog_off) == (0x10000007, 0x00008025)
cave_off = DATA_PSP_OFF + TEXT_ELF_OFF + (0x08919960 - TEXT_VA)
assert eb[cave_off : cave_off + 20 * 4] == b"\x00" * (20 * 4)
cave2_off = DATA_PSP_OFF + TEXT_ELF_OFF + (0x089199c0 - TEXT_VA)
assert eb[cave2_off : cave2_off + 17 * 4] == b"\x00" * (17 * 4)

# Hook 0x08804cfc -> analog stick -> D-pad OR into $s1
patch_mips(0x08804cfc, [
    j_insn(0x089199c0),  # j 0x089199c0
    0x00008025,          # move $s0, $zero (delay slot)
])

patch_mips(0x089199c0, [
    0x93a30020,          # 99c0: lbu   $v1, 0x20($sp)   (Lx)
    0x2c650040,          # 99c4: sltiu $a1, $v1, 64
    0x10a00002,          # 99c8: beqz  $a1, 0x089199d4
    0x2c6500c1,          # 99cc: sltiu $a1, $v1, 193
    0x36310080,          # 99d0: ori   $s1, $s1, 0x80   (Left)
    0x14a00002,          # 99d4: bnez  $a1, 0x089199e0
    0x93a30021,          # 99d8: lbu   $v1, 0x21($sp)   (Ly)
    0x36310020,          # 99dc: ori   $s1, $s1, 0x20   (Right)
    0x2c650040,          # 99e0: sltiu $a1, $v1, 64
    0x10a00002,          # 99e4: beqz  $a1, 0x089199f0
    0x2c6500c1,          # 99e8: sltiu $a1, $v1, 193
    0x36310010,          # 99ec: ori   $s1, $s1, 0x10   (Up)
    0x14a00002,          # 99f0: bnez  $a1, 0x089199fc
    0x00000000,          # 99f4: nop
    0x36310040,          # 99f8: ori   $s1, $s1, 0x40   (Down)
    j_insn(0x08804d1c),  # 99fc: j     0x08804d1c
    0x00000000,          # 9a00: nop
])

# Hook 0x08804d30 -> exact combo mask match + suppress START (8) when SELECT (1) is held
patch_mips(0x08804d30, [
    j_insn(0x08919960),  # j 0x08919960
    0x02221824,          # and $v1, $s1, $v0 (delay slot)
])

patch_mips(0x08919960, [
    0x00621826,          # 9960: xor   $v1, $v1, $v0   ($v1=0 iff curr matched)
    0x00c23824,          # 9964: and   $a3, $a2, $v0   ($a3 = prev & mask)
    0x00e23826,          # 9968: xor   $a3, $a3, $v0   ($a3=0 iff prev matched)
    0x2442fff8,          # 996c: addiu $v0, $v0, -8    ($v0=0 iff mask == 8)
    0x14400005,          # 9970: bnez  $v0, 0x08919988
    0x00000000,          # 9974: nop
    0x32220001,          # 9978: andi  $v0, $s1, 1     (curr & SELECT)
    0x00621825,          # 997c: or    $v1, $v1, $v0   (suppress curr START if SELECT held)
    0x30c20001,          # 9980: andi  $v0, $a2, 1     (prev & SELECT)
    0x00e23825,          # 9984: or    $a3, $a3, $v0   (suppress prev START if SELECT held)
    0x14600003,          # 9988: bnez  $v1, 0x08919998
    0x2ce20001,          # 998c: sltiu $v0, $a3, 1     ($v0 = prev_matched ? 1 : 0)
    j_insn(0x08804d04),  # 9990: j     0x08804d04      (curr matched -> check keyDown)
    0x00000000,          # 9994: nop
    0x10400003,          # 9998: beqz  $v0, 0x089199a8
    0x00000000,          # 999c: nop
    j_insn(0x08804d44),  # 99a0: j     0x08804d44      (!curr && prev -> keyUp)
    0x00000000,          # 99a4: nop
    j_insn(0x08804d10),  # 99a8: j     0x08804d10      (!curr && !prev -> next)
    0x26100001,          # 99ac: addiu $s0, $s0, 1
])

# ---------------------------------------------------------------------------
# 5. Bubble font: point-exact scaling + wide/narrow bubble adaptation
#    (v6) —— 原地字节码补丁，不改变任何文件大小
# ---------------------------------------------------------------------------
_p1, _p2, _nv, _nf = patch_bubble_font(data)
print(f"[bubble] DEAD1 {_p1}/640 B, DEAD2 {_p2}/448 B, "
      f"{_nv} VARI + {_nf} FUNC chains relinked")
_n_eb = patch_bubble_eboot(eb)
print(f"[bubble] EBOOT script-name registrations neutralised: {_n_eb} byte(s)")
_n_cave = patch_eboot_sharp_bubble(eb)
print(f"[sharp-bubble] EBOOT code cave injected: {_n_cave} byte(s)")
_n_hearts = patch_heart_2x2(atlas, new_texbin)
print(f"[heart-2x2] 16x16 symmetrical heart TPAGs patched: {_n_hearts}")
# Update CONFIG.JSN: "8": 13 (START -> Enter/Confirm), "9": 27 (START + SELECT -> ESC/Quit)
cm = cfg["controllerMappings"]
cm["8"] = 13
cm["9"] = 27

with open(os.path.join(GAME_DIR, "data.win"), "wb") as f:
    f.write(data)
with open(os.path.join(GAME_DIR, "ATLAS.BIN"), "wb") as f:
    f.write(atlas)
with open(os.path.join(GAME_DIR, "TEXTURES.BIN"), "wb") as f:
    f.write(new_texbin)
with open(os.path.join(GAME_DIR, "EBOOT.PBP"), "wb") as f:
    f.write(eb)
with open(os.path.join(GAME_DIR, "CONFIG.JSN"), "w", encoding="utf-8") as f:
    json.dump(cfg, f, separators=(",", ":"))
with open(os.path.join(GAME_DIR, "linearfilter.txt"), "wb") as f:
    pass

print("All patches applied successfully!")
