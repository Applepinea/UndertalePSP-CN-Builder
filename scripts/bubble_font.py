# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""气泡字体点对点缩放 + 宽窄气泡差异化缩放。

对 data.win 的 CODE[3184]（gml_Object_obj_base_writer_Draw_0）做原地字节码打补丁：
不新增也不迁移任何区段，只利用头部跳转钩子与两段死区，然后重连受影响的
VARI / FUNC 链表。文件大小保持不变。

用法（也可以被 apply_all_patches.py 直接 import）::

    from bubble_font import patch_bubble_font
    patch_bubble_font(data)      # data 是 bytearray，原地修改

实现要点
--------
GameMaker 的 VM 用「链表」记录每个变量的读写位置（VARI）和函数调用位置（FUNC），
用于运行时的可达性分析。我们在死区里塞进新指令后，必须：

1. 把原本指向 HOOK / DEAD1 / DEAD2 的引用全部摘掉（那些位置原来的指令已被覆盖）；
2. 把新指令引入的变量引用登记进去；
3. 按地址排序后重建每条链表的 next 偏移。

链表节点的编码是 next_val = (u5 << 27) | (delta & 0x07FFFFFF)，
其中 delta 是指向下一个节点的有符号相对偏移（以字节计）。
"""
# 现状说明（2026-12）
# ----------------
# scripts/apply_all_patches.py 是【重建记录】，不是可反复执行的流水线：
#   * 第 1 段（字库重排）假设输入是【尚未重排】的 data.win；
#   * 第 2 段（CODE[55]）假设 0x7711b4 处还是旧指令；
#   * 第 4 段（EBOOT）假设 PBP 还是原始版。
# 在已经打过这些补丁的 v10 成品上再跑，会在第 2 段的 assert 处停下。
#
# 本模块（bubble_font.py）与之相反：它是【幂等】的，
# 只依赖 v10 基线的精确字节内容，可单独调用：
#
#     from bubble_font import patch_bubble_font, patch_bubble_eboot
#     patch_bubble_font(data)   # bytearray，原地改
#     patch_bubble_eboot(eb)    # bytearray，原地改
#
# 实测：对 v10 的 data.win + EBOOT 调用后，哈希精确等于 v6：
#     data.win  8e166b2c0a299d218aa0562e7944f93abd0e076df617fb05769ad3caae1dfc54
#     EBOOT     6abb209bb28d5f794939f6c72af98a810b11ff742e90e2f7349314688dab6d59
import struct

# --- 目标函数 ---------------------------------------------------------------
TARGET_CODE_IDX = 3184          # gml_Object_obj_base_writer_Draw_0
TARGET_CODE_NAME = "gml_Object_obj_base_writer_Draw_0"
EXPECTED_BC_START = 0xAB3DB4    # 校验用；v10 基线里该函数的代码体起点

HOOK_LEN = 0x08
DEAD1_START_OFF = 0x15D0
DEAD1_END_OFF = 0x1850          # 640 字节
DEAD2_START_OFF = 0x226C
DEAD2_END_OFF = 0x242C          # 448 字节

# --- 变量索引（GameMaker 内置变量 ID）--------------------------------------
V_VTEXT = 666
V_MYFONT = 669
V_HTEXTSCALE = 675
V_VTEXTSCALE = 676
V_SPACING = 674
V_VSPACING = 667
V_IMAGE_XSCALE = 124
V_IMAGE_YSCALE = 126
V_WRITINGX = 643
V_WRITINGY = 642
V_WRITINGXEND = 645
V_X = 122
V_Y = 121
V_SPRITE_INDEX = 73
V_BBOX_TOP = 558
V_BBOX_BOTTOM = 2826
V_BBOX_RIGHT = 2827
V_BBOX_LEFT = 2828

# 本函数自己的局部变量槽
V_LOC_K = 6064      # 循环下标
V_LOC_OID = 6065    # 临时：当前气泡对象 id


def _parse_chunks(data):
    pos = 8
    chunks = {}
    while pos < len(data):
        cid = data[pos : pos + 4].decode("latin1")
        csz = struct.unpack_from("<I", data, pos + 4)[0]
        chunks[cid] = (pos, csz)
        pos += 8 + csz
    return chunks


def _read_str(data, off):
    end = data.find(b"\x00", off)
    return data[off:end].decode("utf-8", errors="replace")


def _get_list(data, chunks, cid):
    p, _sz = chunks[cid]
    cnt = struct.unpack_from("<I", data, p + 8)[0]
    return list(struct.unpack_from("<%dI" % cnt, data, p + 12))


def _parse_vari(data, chunks):
    vp, vsz = chunks["VARI"]
    num = (vsz - 12) // 20
    out = []
    for i in range(num):
        off = vp + 20 + i * 20
        nptr, itype, vid, occ, first = struct.unpack_from("<IiIII", data, off)
        name = _read_str(data, nptr)
        occs = []
        cur = first
        last_u5 = 0x14
        last_str = 0
        for k in range(occ):
            nxt = struct.unpack_from("<I", data, cur + 4)[0]
            u5 = nxt >> 27
            occs.append((cur, u5))
            if k == occ - 1:
                last_u5 = u5
                last_str = nxt & 0x07FFFFFF
            d = nxt & 0x07FFFFFF
            if d & 0x04000000:
                d -= 0x08000000
            cur += d
        out.append([name, itype, vid, occs, last_u5, last_str])
    return out


def _parse_func(data, chunks):
    fp, _fsz = chunks["FUNC"]
    fcnt = struct.unpack_from("<I", data, fp + 8)[0]
    out = []
    cur_off = fp + 12
    for _i in range(fcnt):
        nptr, occ, first = struct.unpack_from("<III", data, cur_off)
        cur_off += 12
        name = _read_str(data, nptr)
        occs = []
        cur = first
        last_u5 = 0
        last_str = 0
        for k in range(occ):
            nxt = struct.unpack_from("<I", data, cur + 4)[0]
            u5 = nxt >> 27
            occs.append((cur, u5))
            if k == occ - 1:
                last_u5 = u5
                last_str = nxt & 0x07FFFFFF
            d = nxt & 0x07FFFFFF
            if d & 0x04000000:
                d -= 0x08000000
            cur += d
        out.append([name, occs, last_u5, last_str])
    return out


class _Asm:
    """极简 GameMaker VM 汇编器：只发我们需要的指令，并记录变量引用。"""

    def __init__(self, base_addr):
        self.base_addr = base_addr
        self.words = []
        self.labels = {}
        self.fixups = []
        self.new_var_occs = []

    def cur_off(self):
        return len(self.words) * 4

    def cur_addr(self):
        return self.base_addr + self.cur_off()

    def label(self, name):
        self.labels[name] = len(self.words)

    def emit(self, w):
        self.words.append(w & 0xFFFFFFFF)

    def push_v(self, var_idx, inst=0xFFFF, u5=0x14):
        self.new_var_occs.append((var_idx, self.cur_addr(), u5))
        self.emit(0xC0050000 | (inst & 0xFFFF))
        self.emit(0xA0000000)

    def push_loc(self, var_idx):
        self.new_var_occs.append((var_idx, self.cur_addr(), 0x14))
        self.emit(0xC105FFF9)
        self.emit(0xA0000000)

    def pop_v_v(self, var_idx, inst=0xFFFF):
        self.new_var_occs.append((var_idx, self.cur_addr(), 0x14))
        self.emit(0x45550000 | (inst & 0xFFFF))
        self.emit(0xA0000000)

    def pop_loc_v(self, var_idx):
        self.new_var_occs.append((var_idx, self.cur_addr(), 0x14))
        self.emit(0x4555FFF9)
        self.emit(0xA0000000)

    def pop_loc_i(self, var_idx):
        self.new_var_occs.append((var_idx, self.cur_addr(), 0x14))
        self.emit(0x4525FFF9)
        self.emit(0xA0000000)

    def pop_v_i(self, var_idx, inst=0xFFFF):
        self.new_var_occs.append((var_idx, self.cur_addr(), 0x14))
        self.emit(0x45250000 | (inst & 0xFFFF))
        self.emit(0xA0000000)

    def pop_v_d(self, var_idx, inst=0xFFFF):
        self.new_var_occs.append((var_idx, self.cur_addr(), 0x14))
        self.emit(0x45050000 | (inst & 0xFFFF))
        self.emit(0xA0000000)

    def push_d(self, val):
        self.emit(0xC0000000)
        lo, hi = struct.unpack("<II", struct.pack("<d", float(val)))
        self.emit(lo)
        self.emit(hi)

    def push_i16(self, val):
        self.emit(0x840F0000 | (val & 0xFFFF))

    def branch(self, op, lbl):
        idx = len(self.words)
        self.emit(0)
        self.fixups.append((idx, op, lbl))

    def branch_abs(self, op, target_addr):
        idx = len(self.words)
        here = self.base_addr + idx * 4
        delta = (target_addr - here) // 4
        self.emit((op << 24) | (delta & 0x7FFFFF))

    def finalize(self):
        for idx, op, lbl in self.fixups:
            delta = self.labels[lbl] - idx
            self.words[idx] = (op << 24) | (delta & 0x7FFFFF)
        return b"".join(struct.pack("<I", w) for w in self.words)


def patch_bubble_font(data):
    """原地修改 data（bytearray）。调用前 data 必须是 v10 基线。

    返回 (part1_bytes_used, part2_bytes_used, n_vari, n_func) 供日志输出。
    """
    chunks = _parse_chunks(data)

    code_ptrs = _get_list(data, chunks, "CODE")
    cp = code_ptrs[TARGET_CODE_IDX]
    nptr, _clen, _locs, _args, bcrel = struct.unpack_from("<IIHHi", data, cp)
    if _read_str(data, nptr) != TARGET_CODE_NAME:
        raise RuntimeError(
            "CODE[%d] 不是 %s（实际：%s）。输入数据版本不符。"
            % (TARGET_CODE_IDX, TARGET_CODE_NAME, _read_str(data, nptr))
        )
    bc_start = cp + 12 + bcrel
    if bc_start != EXPECTED_BC_START:
        raise RuntimeError(
            "CODE[%d] 代码体偏移异常：%#x（期望 %#x）。输入数据不是 v10 基线。"
            % (TARGET_CODE_IDX, bc_start, EXPECTED_BC_START)
        )

    hook_start = bc_start
    hook_end = bc_start + HOOK_LEN
    dead1_start = bc_start + DEAD1_START_OFF
    dead1_end = bc_start + DEAD1_END_OFF
    dead2_start = bc_start + DEAD2_START_OFF
    dead2_end = bc_start + DEAD2_END_OFF

    vari_info = _parse_vari(data, chunks)
    func_info = _parse_func(data, chunks)

    # =====================================================================
    # PART 1 —— 写在 DEAD1（640 字节）
    #   if (myfont == 8 || myfont == 9) goto check_once
    #   if (myfont != 4) goto done_p1
    #   -> myfont = 1; htextscale = vtextscale = 0.88235
    #      spacing *= 1.12; vspacing *= 1.15
    #   check_once:
    #   if (image_xscale == 1) goto done_p1      # 只在首次绘制时处理
    #   image_xscale = 2                          # 标记已处理
    #   k = 0; goto DEAD2                          # 进入气泡遍历
    # =====================================================================
    a1 = _Asm(dead1_start)

    a1.push_v(V_MYFONT)
    a1.push_i16(8)
    a1.emit(0x15520300)
    a1.branch(0xB7, "check_once")

    a1.push_v(V_MYFONT)
    a1.push_i16(9)
    a1.emit(0x15520300)
    a1.branch(0xB7, "check_once")

    a1.push_v(V_MYFONT)
    a1.push_i16(4)
    a1.emit(0x15520300)
    a1.branch(0xB8, "done_p1")

    a1.label("is_font4")
    a1.push_i16(1)
    a1.pop_v_i(V_MYFONT)
    a1.push_d(0.88235)
    a1.pop_v_d(V_HTEXTSCALE)
    a1.push_v(V_HTEXTSCALE)
    a1.pop_v_v(V_VTEXTSCALE)

    a1.push_v(V_SPACING)
    a1.push_d(1.12)
    a1.emit(0x08500000)
    a1.pop_v_v(V_SPACING)

    a1.push_v(V_VSPACING)
    a1.push_d(1.15)
    a1.emit(0x08500000)
    a1.pop_v_v(V_VSPACING)

    a1.label("check_once")
    a1.push_v(V_IMAGE_XSCALE)
    a1.push_i16(1)
    a1.emit(0x15520300)
    a1.branch(0xB8, "done_p1")

    a1.push_i16(2)
    a1.pop_v_i(V_IMAGE_XSCALE)

    a1.push_i16(0)
    a1.pop_loc_i(V_LOC_K)
    a1.branch_abs(0xB6, dead2_start)

    # ---- fit_writer：按精灵选内边距 ----
    a1.label("fit_writer")
    fit_writer_addr = a1.cur_addr()

    def spr_cmp(sid, lbl):
        a1.push_v(V_SPRITE_INDEX)
        a1.push_i16(sid)
        a1.emit(0x15520300)
        a1.branch(0xB7, lbl)

    # 宽气泡：1.0x，直接去 set_all
    spr_cmp(38, "c_38")
    spr_cmp(39, "c_39")
    spr_cmp(37, "c_37")
    spr_cmp(36, "c_36")
    spr_cmp(33, "c_33")
    spr_cmp(34, "c_34")
    # 窄气泡：1.35x
    spr_cmp(31, "c_31_32")
    spr_cmp(32, "c_31_32")
    spr_cmp(29, "c_29_30")
    spr_cmp(30, "c_29_30")

    # 默认窄气泡 26 / 27 / 28 / 35
    a1.push_i16(10)
    a1.push_i16(26)
    a1.push_i16(-10)
    scale_narrow_fixup = len(a1.words)
    a1.emit(0)

    a1.label("c_31_32")
    a1.push_i16(6)
    a1.push_i16(14)
    a1.push_i16(-14)
    scale_narrow_fixup2 = len(a1.words)
    a1.emit(0)

    a1.label("c_29_30")
    a1.push_i16(10)
    a1.push_i16(10)
    a1.push_i16(-26)
    scale_rtail_fixup = len(a1.words)
    a1.emit(0)

    a1.label("c_38")
    a1.push_i16(12)
    a1.push_i16(38)
    a1.push_i16(-12)
    a1.branch(0xB6, "set_all")
    a1.label("c_39")
    a1.push_i16(12)
    a1.push_i16(12)
    a1.push_i16(-38)
    a1.branch(0xB6, "set_all")
    a1.label("c_37")
    a1.push_i16(12)
    a1.push_i16(34)
    a1.push_i16(-10)
    a1.branch(0xB6, "set_all")
    a1.label("c_36")
    a1.push_i16(30)
    a1.push_i16(32)
    a1.push_i16(-32)
    a1.branch(0xB6, "set_all")
    a1.label("c_33")
    a1.push_i16(10)
    a1.push_i16(12)
    a1.push_i16(-12)
    a1.branch(0xB6, "set_all")
    a1.label("c_34")
    a1.push_i16(22)
    a1.push_i16(12)
    a1.push_i16(-12)

    # ---- set_all：writingx / writingy / writingxend = bbox ± 内边距 ----
    a1.label("set_all")
    set_all_addr = a1.cur_addr()
    a1.push_v(V_BBOX_RIGHT)
    a1.emit(0x0C250000)
    a1.pop_v_v(V_WRITINGXEND, inst=0xFFFE)

    a1.push_v(V_BBOX_LEFT)
    a1.emit(0x0C250000)
    a1.pop_v_v(V_WRITINGX, inst=0xFFFE)

    a1.push_v(V_BBOX_TOP)
    a1.emit(0x0C250000)
    a1.pop_v_v(V_WRITINGY, inst=0xFFFE)

    with_end_fixup = len(a1.words)
    a1.emit(0)

    a1.label("done_p1")
    done_p1_addr = a1.cur_addr()
    a1.push_v(V_VTEXT)
    a1.branch_abs(0xB6, bc_start + 8)

    # =====================================================================
    # PART 2 —— 写在 DEAD2（448 字节）
    # 遍历 5 个气泡对象，找到包住当前 writer 坐标的那个，然后 fit_writer。
    # =====================================================================
    a2 = _Asm(dead2_start)

    a2.label("obj_loop")
    a2.push_loc(V_LOC_K)
    a2.push_i16(5)
    a2.emit(0x15520100)
    a2.branch_abs(0xB8, done_p1_addr)

    # k == 3 ? -> OBJ_BLCON(782) : k == 4 ? -> obj_tblcon(1684) : 187 + k
    a2.push_loc(V_LOC_K)
    a2.push_i16(3)
    a2.emit(0x15520100)
    a2.branch(0xB8, "chk_k3")
    a2.push_loc(V_LOC_K)
    a2.push_i16(187)
    a2.emit(0x0C520000)
    a2.pop_loc_v(V_LOC_OID)
    a2.branch(0xB6, "do_with")

    a2.label("chk_k3")
    a2.push_loc(V_LOC_K)
    a2.push_i16(3)
    a2.emit(0x15520300)
    a2.branch(0xB8, "chk_k4")
    a2.push_i16(782)
    a2.pop_loc_i(V_LOC_OID)
    a2.branch(0xB6, "do_with")

    a2.label("chk_k4")
    a2.push_i16(1684)
    a2.pop_loc_i(V_LOC_OID)

    a2.label("do_with")
    a2.push_loc(V_LOC_OID)
    a2.branch(0xBA, "with_end")

    a2.label("with_loop")
    a2.push_v(V_X, inst=0xFFFE)
    a2.push_v(V_BBOX_LEFT)
    a2.emit(0x15550500)
    a2.branch(0xB8, "with_end")

    a2.push_v(V_X, inst=0xFFFE)
    a2.push_v(V_BBOX_RIGHT)
    a2.emit(0x15550200)
    a2.branch(0xB8, "with_end")

    a2.push_v(V_Y, inst=0xFFFE)
    a2.push_v(V_BBOX_TOP)
    a2.emit(0x15550500)
    a2.branch(0xB8, "with_end")

    a2.push_v(V_Y, inst=0xFFFE)
    a2.push_v(V_BBOX_BOTTOM)
    a2.emit(0x15550200)
    a2.branch(0xB8, "with_end")

    a2.branch_abs(0xB6, fit_writer_addr)

    # ---- 窄气泡缩放 ----
    a2.label("scale_narrow")
    scale_narrow_addr = a2.cur_addr()
    a2.push_v(V_IMAGE_XSCALE)
    a2.push_i16(1)
    a2.emit(0x15520300)
    a2.branch(0xB8, "ret_set")
    a2.branch(0xB6, "scale_narrow_do")

    # ---- 右尾巴窄气泡（29, 30）：先左移再缩放 ----
    a2.label("scale_rtail")
    scale_rtail_addr = a2.cur_addr()
    a2.push_v(V_IMAGE_XSCALE)
    a2.push_i16(1)
    a2.emit(0x15520300)
    a2.branch(0xB8, "ret_set")
    a2.push_v(V_X)
    a2.push_i16(43)
    a2.emit(0x0D520000)
    a2.pop_v_v(V_X)

    a2.label("scale_narrow_do")
    a2.push_d(1.35)
    a2.pop_v_d(V_IMAGE_XSCALE)
    a2.push_v(V_IMAGE_XSCALE)
    a2.pop_v_v(V_IMAGE_YSCALE)

    a2.push_v(V_Y)
    a2.push_i16(250)
    a2.emit(0x15520100)
    a2.branch(0xB8, "chk_r")
    a2.push_v(V_Y)
    a2.push_i16(16)
    a2.emit(0x0D520000)
    a2.pop_v_v(V_Y)

    a2.label("chk_r")
    a2.push_v(V_X)
    a2.push_i16(490)
    a2.emit(0x15520600)
    a2.branch(0xB8, "ret_set")
    a2.push_i16(490)
    a2.pop_v_i(V_X)

    a2.label("ret_set")
    a2.branch_abs(0xB6, set_all_addr)

    a2.label("with_end")
    with_end_addr = a2.cur_addr()
    a2.branch(0xBB, "with_loop")

    a2.push_loc(V_LOC_K)
    a2.push_i16(1)
    a2.emit(0x0C520000)
    a2.pop_loc_i(V_LOC_K)
    a2.branch(0xB6, "obj_loop")

    for fx, tgt in [
        (with_end_fixup, with_end_addr),
        (scale_narrow_fixup, scale_narrow_addr),
        (scale_narrow_fixup2, scale_narrow_addr),
        (scale_rtail_fixup, scale_rtail_addr),
    ]:
        here = dead1_start + fx * 4
        delta = (tgt - here) // 4
        a1.words[fx] = (0xB6 << 24) | (delta & 0x7FFFFF)

    p1 = a1.finalize()
    p2 = a2.finalize()
    if len(p1) > dead1_end - dead1_start:
        raise RuntimeError(
            "DEAD1 空间不足：需要 %d 字节，只有 %d 字节"
            % (len(p1), dead1_end - dead1_start)
        )
    if len(p2) > dead2_end - dead2_start:
        raise RuntimeError(
            "DEAD2 空间不足：需要 %d 字节，只有 %d 字节"
            % (len(p2), dead2_end - dead2_start)
        )

    hook_delta = (dead1_start - hook_start) // 4
    struct.pack_into("<I", data, hook_start, (0xB6 << 24) | (hook_delta & 0x7FFFFF))
    struct.pack_into("<I", data, hook_start + 4, 0)

    data[dead1_start:dead1_end] = p1 + b"\x00" * ((dead1_end - dead1_start) - len(p1))
    data[dead2_start:dead2_end] = p2 + b"\x00" * ((dead2_end - dead2_start) - len(p2))

    def in_removed(cur):
        return (
            (hook_start <= cur < hook_end)
            or (dead1_start <= cur < dead1_end)
            or (dead2_start <= cur < dead2_end)
        )

    new_var_map = {}
    for vi, addr, u5 in a1.new_var_occs + a2.new_var_occs:
        new_var_map.setdefault(vi, []).append((addr, u5))

    vari_changed = 0
    for i, (_name, _itype, _vid, occs, _last_u5, last_str) in enumerate(vari_info):
        has_removed = any(in_removed(cur) for cur, _ in occs)
        has_new = i in new_var_map
        if not has_removed and not has_new:
            continue
        vari_changed += 1
        updated = [(cur, u5) for cur, u5 in occs if not in_removed(cur)]
        if has_new:
            updated.extend(new_var_map[i])
        updated.sort(key=lambda x: x[0])

        off = chunks["VARI"][0] + 20 + i * 20
        struct.pack_into("<I", data, off + 12, len(updated))
        if not updated:
            struct.pack_into("<I", data, off + 16, 0)
        else:
            struct.pack_into("<I", data, off + 16, updated[0][0])
            for k, (cur, u5) in enumerate(updated):
                if k + 1 < len(updated):
                    d = updated[k + 1][0] - cur
                    if not (0 < d <= 0x03FFFFFF):
                        raise RuntimeError("VARI[%d] 链表间距越界：%d" % (i, d))
                    val = (u5 << 27) | (d & 0x07FFFFFF)
                else:
                    val = (u5 << 27) | (last_str & 0x07FFFFFF)
                struct.pack_into("<I", data, cur + 4, val)

    func_changed = 0
    for i, (_name, occs, _last_u5, last_str) in enumerate(func_info):
        if not any(in_removed(cur) for cur, _ in occs):
            continue
        func_changed += 1
        updated = [(cur, u5) for cur, u5 in occs if not in_removed(cur)]
        updated.sort(key=lambda x: x[0])

        off = chunks["FUNC"][0] + 12 + i * 12
        struct.pack_into("<I", data, off + 4, len(updated))
        if not updated:
            struct.pack_into("<I", data, off + 8, 0)
        else:
            struct.pack_into("<I", data, off + 8, updated[0][0])
            for k, (cur, u5) in enumerate(updated):
                if k + 1 < len(updated):
                    d = updated[k + 1][0] - cur
                    if not (0 < d <= 0x03FFFFFF):
                        raise RuntimeError("FUNC[%d] 链表间距越界：%d" % (i, d))
                    val = (u5 << 27) | (d & 0x07FFFFFF)
                else:
                    val = (u5 << 27) | (last_str & 0x07FFFFFF)
                struct.pack_into("<I", data, cur + 4, val)

    return len(p1), len(p2), vari_changed, func_changed


# ---------------------------------------------------------------------------
# EBOOT.PBP：让运行器改用 data.win 里打过补丁的脚本，而不是它自己内建的旧版本
# ---------------------------------------------------------------------------
# PSP 运行器的 DATA.PSX 里，.rodata 段存有若干脚本名，由 .text 中的
# "jal 注册函数" 注册成「名字 -> 地址」映射。注册过的名字会盖掉 data.win 里的
# 同功能脚本，导致我们对 CODE[3184] 的补丁不生效。
#
# v6 的做法是把这三个名字的首字母从 'g' 改成 'x'（gml_ -> xml_），
# 使注册查表失败，运行器于是回落到 data.win 里的版本：
#
#   0x13f0b6  gml_Script_scr_blcon_ofs           -> xml_...
#   0x13f0d2  gml_Script_scr_blcon_x             -> xml_...
#   0x14035e  gml_Object_obj_base_writer_Draw_0  -> xml_...
#
# 其余 213 个 gml_ 名字保持不变，只动这 3 个。
EBOOT_SCRIPT_NAME_PATCHES = (
    (0x13F0B6, b"gml_Script_scr_blcon_ofs"),
    (0x13F0D2, b"gml_Script_scr_blcon_x"),
    (0x14035E, b"gml_Object_obj_base_writer_Draw_0"),
)
EBOOT_NEW_FIRST_BYTE = 0x78      # 'x'


def patch_bubble_eboot(eboot):
    """原地修改 eboot（bytearray）。把 3 个脚本名注册串的 'g' 改成 'x'。

    返回实际修改的字节数（正常为 3；已打过补丁则返回 0）。
    """
    changed = 0
    for off, name in EBOOT_SCRIPT_NAME_PATCHES:
        actual = bytes(eboot[off : off + len(name)])
        if actual == b"x" + name[1:]:
            continue                      # 已经打过
        if actual != name:
            raise RuntimeError(
                "EBOOT.PBP 与 v10 基线不符：偏移 %#x 期望 %r，实际 %r。"
                % (off, name, actual)
            )
        eboot[off] = EBOOT_NEW_FIRST_BYTE
        changed += 1
    return changed



if __name__ == "__main__":
    import sys

    src = sys.argv[1] if len(sys.argv) > 1 else "work/test_bubble/data.win.orig"
    dst = sys.argv[2] if len(sys.argv) > 2 else "work/test_bubble/data.win"
    with open(src, "rb") as f:
        buf = bytearray(f.read())
    p1, p2, nv, nf = patch_bubble_font(buf)
    print("Part 1: %d / %d bytes" % (p1, DEAD1_END_OFF - DEAD1_START_OFF))
    print("Part 2: %d / %d bytes" % (p2, DEAD2_END_OFF - DEAD2_START_OFF))
    print("Updated %d VARI chains, %d FUNC chains." % (nv, nf))
    with open(dst, "wb") as f:
        f.write(buf)
    print("Wrote %s (%d bytes)" % (dst, len(buf)))
