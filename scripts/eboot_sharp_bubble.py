# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""EBOOT.PBP 锐利显示与对话气泡 1:1 无裁剪补丁。

在保持 320×240（0.5×）整数视口的前提下，向 EBOOT.PBP 注入一个 4 KB 的
MIPS 代码洞（PH[3]，vaddr=0x08a52000，RW 数据区 0x08a53000），实现：

1. 全局非气泡文字（含黄色/彩色 FONT[2]）强制使用 ``GU_NEAREST``（``0x088e8920 = move $s1, $zero``），
   消除彩色文字发虚与边缘重影；
2. 战斗/过场对话气泡（``blcon``）按 1:1 比例放大（``boost = 1.0 / vsx``，右边界钳位至
   ``472px``，即离屏幕右边留 8px）。放大后的底边不超过 ``max(原始底边, 138px)``，
   超出就整体上移，这样气泡不会压住默认位置的战斗框（顶边 y=141），顶边至少留 4px；
   同时临时放开 ``sceGuScissor(0, 0, 480, 272)``，使气泡不再被 320×240 视口裁剪；
3. 气泡内文字同步按气泡倍率放大，并仅在气泡内部启用 ``GU_LINEAR``（``$s1 = 1``）
   防止中文 1px 细笔画在非整数放大倍率下断线；
4. 在 ``hook_draw_text`` 中从 ``$a0`` 备份原始 scissor 矩形至 ``DATA+0x120..0x12c``，
   在 ``hook_draw_text_ret`` 中恢复，避免 ``$s4`` 已被恢复导致的空指针崩溃。

用法（也可被 apply_all_patches.py 直接 import）::

    from eboot_sharp_bubble import patch_eboot_sharp_bubble
    patch_eboot_sharp_bubble(eb)   # eb 是 bytearray，原地修改
"""

import struct

_REGS = {
    "zero": 0, "at": 1, "v0": 2, "v1": 3, "a0": 4, "a1": 5, "a2": 6, "a3": 7,
    "t0": 8, "t1": 9, "t2": 10, "t3": 11, "t4": 12, "t5": 13, "t6": 14, "t7": 15,
    "s0": 16, "s1": 17, "s2": 18, "s3": 19, "s4": 20, "s5": 21, "s6": 22, "s7": 23,
    "t8": 24, "t9": 25, "k0": 26, "k1": 27, "gp": 28, "sp": 29, "fp": 30, "ra": 31,
}


def _r(name):
    return _REGS[name.lstrip("$")]


def _f(name):
    return int(name.lstrip("$f"))


class _MipsAsm:
    def __init__(self, base):
        self.base = base
        self.words = []
        self.labels = {}
        self.fixups = []

    def pc(self):
        return self.base + len(self.words) * 4

    def label(self, name):
        self.labels[name] = self.pc()

    def emit(self, w):
        self.words.append(w & 0xFFFFFFFF)

    def nop(self):
        self.emit(0)

    def _r(self, op, rs, rt, rd, sh, fn):
        self.emit((op << 26) | (rs << 21) | (rt << 16) | (rd << 11) | (sh << 6) | fn)

    def _i(self, op, rs, rt, imm):
        self.emit((op << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))

    def _j(self, op, target):
        self.emit((op << 26) | ((target >> 2) & 0x03FFFFFF))

    def addiu(self, rt, rs, imm):
        self._i(0x09, _r(rs), _r(rt), imm)

    def lui(self, rt, imm):
        self._i(0x0F, 0, _r(rt), imm)

    def addu(self, rd, rs, rt):
        self._r(0, _r(rs), _r(rt), _r(rd), 0, 0x21)

    def sll(self, rd, rt, sh):
        self._r(0, 0, _r(rt), _r(rd), sh, 0x00)

    def sltiu(self, rt, rs, imm):
        self._i(0x0B, _r(rs), _r(rt), imm)

    def lw(self, rt, imm, rs):
        self._i(0x23, _r(rs), _r(rt), imm)

    def sw(self, rt, imm, rs):
        self._i(0x2B, _r(rs), _r(rt), imm)

    def lhu(self, rt, imm, rs):
        self._i(0x25, _r(rs), _r(rt), imm)

    def lwc1(self, ft, imm, rs):
        self._i(0x31, _r(rs), _f(ft), imm)

    def swc1(self, ft, imm, rs):
        self._i(0x39, _r(rs), _f(ft), imm)

    def mtc1(self, rt, fs):
        self._r(0x11, 4, _r(rt), _f(fs), 0, 0)

    def cvt_s_w(self, fd, fs):
        self._r(0x11, 0x14, 0, _f(fs), _f(fd), 0x20)

    def trunc_w_s(self, fd, fs):
        self._r(0x11, 0x10, 0, _f(fs), _f(fd), 0x0D)

    def mov_s(self, fd, fs):
        self._r(0x11, 0x10, 0, _f(fs), _f(fd), 0x06)

    def add_s(self, fd, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), _f(fd), 0x00)

    def sub_s(self, fd, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), _f(fd), 0x01)

    def mul_s(self, fd, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), _f(fd), 0x02)

    def div_s(self, fd, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), _f(fd), 0x03)

    def c_eq_s(self, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), 0, 0x32)

    def c_lt_s(self, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), 0, 0x3C)

    def c_le_s(self, fs, ft):
        self._r(0x11, 0x10, _f(ft), _f(fs), 0, 0x3E)

    def _br(self, op, rs, rt, lbl):
        idx = len(self.words)
        self.fixups.append((idx, lbl))
        self.emit((op << 26) | (rs << 21) | (rt << 16))

    def beq(self, rs, rt, lbl):
        self._br(0x04, _r(rs), _r(rt), lbl)

    def bne(self, rs, rt, lbl):
        self._br(0x05, _r(rs), _r(rt), lbl)

    def beqz(self, rs, lbl):
        self.beq(rs, "$zero", lbl)

    def bnez(self, rs, lbl):
        self.bne(rs, "$zero", lbl)

    def b(self, lbl):
        self.beq("$zero", "$zero", lbl)

    def bc1t(self, lbl):
        self._br(0x11, 8, 1, lbl)

    def bc1f(self, lbl):
        self._br(0x11, 8, 0, lbl)

    def j(self, target):
        self._j(0x02, target)

    def jal(self, target):
        self._j(0x03, target)

    def jr(self, rs):
        self._r(0, _r(rs), 0, 0, 0, 8)

    def move(self, rd, rs):
        self.addu(rd, rs, "$zero")

    def li_addr(self, rt, addr):
        hi = (addr >> 16) & 0xFFFF
        lo = addr & 0xFFFF
        if lo >= 0x8000:
            hi = (hi + 1) & 0xFFFF
        self.lui(rt, hi)
        if lo != 0:
            self.addiu(rt, rt, lo)

    def finish(self):
        for idx, lbl in self.fixups:
            tgt = self.labels[lbl]
            pc4 = self.base + (idx + 1) * 4
            off = (tgt - pc4) // 4
            assert -32768 <= off <= 32767, f"Branch out of range for {lbl}: {off}"
            self.words[idx] |= (off & 0xFFFF)
        return b"".join(struct.pack("<I", w) for w in self.words)


def _j_enc(target):
    return (0x02 << 26) | ((target >> 2) & 0x03FFFFFF)


def _jal_enc(target):
    return (0x03 << 26) | ((target >> 2) & 0x03FFFFFF)


def patch_eboot_sharp_bubble(eb: bytearray) -> int:
    """原地为 EBOOT.PBP 注入锐利文字 + 1:1 无裁剪气泡代码洞。

    返回写入的 MIPS 代码洞字节数；若已是当前版本则返回 0。
    已打过旧版本本补丁的 EBOOT 会被原地升级到当前版本。
    """
    offs = list(struct.unpack_from("<8I", eb, 8))
    elf_start, elf_end = offs[6], offs[7]
    elf = bytearray(eb[elf_start:elf_end])
    psar = eb[elf_end:]

    def v2o(va):
        return va - 0x08803F00

    def read_w(va):
        return struct.unpack_from("<I", elf, v2o(va))[0]

    def patch_w(va, val):
        struct.pack_into("<I", elf, v2o(va), val)

    e_phoff = struct.unpack_from("<I", elf, 28)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", elf, 42)
    # 已打过旧版本补丁的 EBOOT：原地换成当前版本的代码洞（升级路径）
    upgrade = e_phnum == 4 and read_w(0x088E8920) == 0x00008821 and read_w(0x088DF4F4) == _j_enc(0x08A52000)
    assert upgrade or e_phnum == 3, f"Unexpected ELF program header count: {e_phnum}"

    # 强制非气泡文字（含黄色/彩色 FONT[2]）使用 GU_NEAREST（$s1 = 0）
    patch_w(0x088E8920, 0x00008821)  # move $s1, $zero

    # DATA 布局（0x08a53000）：
    # +0x00: blcon_count
    # +0x04: sprite_scissor_flag
    # +0x08: text_scissor_flag
    # +0x0c..+0x18: sprite saved_scissor[4]
    # +0x20..+0x11f: blcon_rects[8] * 32 bytes
    # +0x120..+0x12c: text saved_scissor[4]
    data_addr = 0x08A53000
    const_addr = 0x08A52800
    sce_gu_scissor = 0x088F7128

    a = _MipsAsm(0x08A52000)

    # --- hook_begin_frame (0x088df4f4) ---
    a.label("hook_begin_frame")
    a.li_addr("$v1", data_addr)
    a.sw("$zero", 0x00, "$v1")
    a.sw("$zero", 0x04, "$v1")
    a.sw("$zero", 0x08, "$v1")
    a.lw("$v0", 0x78, "$a0")
    a.lw("$a3", 0x7C, "$a0")
    a.j(0x088DF4FC)
    a.nop()

    # --- hook_draw_sprite (0x088e3f80) ---
    a.label("hook_draw_sprite")
    a.move("$s1", "$a1")
    a.move("$s2", "$a2")
    a.mtc1("$zero", "$f0")
    a.c_eq_s("$f20", "$f0")
    a.nop()
    a.bc1f("ds_done")
    a.nop()
    a.li_addr("$t0", const_addr)
    a.lwc1("$f0", 0x00, "$t0")  # 0.99
    a.c_lt_s("$f0", "$f22")
    a.nop()
    a.bc1f("ds_not_blcon")
    a.nop()
    a.c_lt_s("$f0", "$f25")
    a.nop()
    a.bc1f("ds_not_blcon")
    a.nop()
    a.addiu("$t1", "$t0", 0x20)
    a.label("ds_chk_loop")
    a.lw("$t2", 0, "$t1")
    a.addiu("$t3", "$zero", -1)
    a.beq("$t2", "$t3", "ds_not_blcon")
    a.nop()
    a.beq("$t2", "$s1", "ds_is_blcon")
    a.addiu("$t1", "$t1", 4)
    a.b("ds_chk_loop")
    a.nop()

    a.label("ds_not_blcon")
    a.b("ds_done")
    a.nop()

    a.label("ds_is_blcon")
    a.addiu("$sp", "$sp", -0x20)
    a.sw("$ra", 0x00, "$sp")
    a.sw("$a0", 0x04, "$sp")
    a.sw("$a1", 0x18, "$sp")
    a.sw("$v0", 0x08, "$sp")
    a.sw("$v1", 0x0C, "$sp")
    a.sw("$a3", 0x10, "$sp")
    a.swc1("$f19", 0x14, "$sp")

    a.li_addr("$t4", data_addr)
    a.lw("$t5", 0x00, "$t4")
    a.sltiu("$t6", "$t5", 8)
    a.beqz("$t6", "ds_restore")
    a.nop()
    a.lw("$t6", 0x8C, "$s0")
    a.beqz("$t6", "ds_restore")
    a.sll("$t7", "$s1", 3)
    a.addu("$t7", "$t7", "$s1")
    a.sll("$t7", "$t7", 2)
    a.addu("$t6", "$t6", "$t7")

    a.lhu("$t1", 0x0A, "$t6")
    a.mtc1("$t1", "$f0")
    a.cvt_s_w("$f0", "$f0")
    a.lhu("$t1", 0x0E, "$t6")
    a.mtc1("$t1", "$f1")
    a.cvt_s_w("$f1", "$f1")
    a.add_s("$f1", "$f0", "$f1")
    a.sub_s("$f0", "$f0", "$f21")
    a.sub_s("$f1", "$f1", "$f21")
    a.mul_s("$f0", "$f0", "$f22")
    a.mul_s("$f1", "$f1", "$f22")
    a.add_s("$f2", "$f23", "$f0")
    a.add_s("$f3", "$f23", "$f1")

    a.lhu("$t1", 0x0C, "$t6")
    a.mtc1("$t1", "$f0")
    a.cvt_s_w("$f0", "$f0")
    a.lhu("$t1", 0x10, "$t6")
    a.mtc1("$t1", "$f1")
    a.cvt_s_w("$f1", "$f1")
    a.add_s("$f1", "$f0", "$f1")
    a.sub_s("$f0", "$f0", "$f24")
    a.sub_s("$f1", "$f1", "$f24")
    a.mul_s("$f0", "$f0", "$f25")
    a.mul_s("$f1", "$f1", "$f25")
    a.add_s("$f4", "$f26", "$f0")
    a.add_s("$f5", "$f26", "$f1")

    a.lwc1("$f6", 0x28, "$s0")
    a.lwc1("$f7", 0x2C, "$s0")
    a.lwc1("$f8", 0x30, "$s0")
    a.lwc1("$f9", 0x34, "$s0")
    a.lw("$t1", 0x40, "$s0")
    a.mtc1("$t1", "$f10")
    a.cvt_s_w("$f10", "$f10")
    a.lw("$t1", 0x44, "$s0")
    a.mtc1("$t1", "$f11")
    a.cvt_s_w("$f11", "$f11")

    a.sub_s("$f12", "$f2", "$f10")
    a.mul_s("$f12", "$f12", "$f6")
    a.add_s("$f12", "$f12", "$f8")
    a.sub_s("$f13", "$f3", "$f10")
    a.mul_s("$f13", "$f13", "$f6")
    a.add_s("$f13", "$f13", "$f8")
    a.sub_s("$f13", "$f13", "$f12")

    a.sub_s("$f14", "$f4", "$f11")
    a.mul_s("$f14", "$f14", "$f7")
    a.add_s("$f14", "$f14", "$f9")
    a.sub_s("$f15", "$f5", "$f11")
    a.mul_s("$f15", "$f15", "$f7")
    a.add_s("$f15", "$f15", "$f9")
    a.sub_s("$f15", "$f15", "$f14")

    a.lwc1("$f16", 0x04, "$t0")  # 1.0
    a.div_s("$f17", "$f16", "$f6")
    a.lwc1("$f18", 0x08, "$t0")  # 472.0（右侧留 8px）
    a.mul_s("$f0", "$f13", "$f17")
    a.add_s("$f0", "$f12", "$f0")
    a.c_lt_s("$f18", "$f0")
    a.nop()
    a.bc1f("ds_boost_ok")
    a.nop()
    a.sub_s("$f0", "$f18", "$f12")
    a.div_s("$f17", "$f0", "$f13")
    a.label("ds_boost_ok")
    a.c_lt_s("$f17", "$f16")
    a.nop()
    a.bc1f("ds_boost_min_ok")
    a.nop()
    a.mov_s("$f17", "$f16")
    a.label("ds_boost_min_ok")

    # 纵向：放大后的气泡底边不超过 max(原始底边, 屏幕 y=138)，即默认战斗框顶边（y=141）之上，
    # 超出部分整体上移；上移后顶边至少留 4px 屏幕边距。
    a.mtc1("$zero", "$f19")
    a.mul_s("$f0", "$f15", "$f17")
    a.add_s("$f0", "$f14", "$f0")      # 放大后底边（屏幕坐标）
    a.add_s("$f1", "$f14", "$f15")     # 原始底边
    a.lwc1("$f18", 0x0C, "$t0")  # 138.0
    a.c_lt_s("$f1", "$f18")
    a.nop()
    a.bc1f("ds_lim_ok")
    a.nop()
    a.mov_s("$f1", "$f18")
    a.label("ds_lim_ok")
    a.c_lt_s("$f1", "$f0")
    a.nop()
    a.bc1f("ds_top_chk")
    a.nop()
    a.sub_s("$f19", "$f1", "$f0")
    a.label("ds_top_chk")
    a.add_s("$f1", "$f14", "$f19")     # 上移后的顶边
    a.lwc1("$f18", 0x10, "$t0")  # 4.0
    a.c_lt_s("$f1", "$f18")
    a.nop()
    a.bc1f("ds_yoff_ok")
    a.nop()
    a.sub_s("$f0", "$f18", "$f1")
    a.add_s("$f19", "$f19", "$f0")
    a.label("ds_yoff_ok")
    a.div_s("$f19", "$f19", "$f7")     # 屏幕像素 -> 房间坐标

    a.sll("$t6", "$t5", 5)
    a.addu("$t6", "$t4", "$t6")
    a.addiu("$t6", "$t6", 0x20)
    a.addiu("$t5", "$t5", 1)
    a.sw("$t5", 0x00, "$t4")

    a.lwc1("$f0", 0x10, "$t0")  # 4.0 padding
    a.sub_s("$f1", "$f2", "$f0")
    a.swc1("$f1", 0x00, "$t6")
    a.sub_s("$f1", "$f4", "$f0")
    a.swc1("$f1", 0x04, "$t6")
    a.add_s("$f1", "$f3", "$f0")
    a.swc1("$f1", 0x08, "$t6")
    a.add_s("$f1", "$f5", "$f0")
    a.swc1("$f1", 0x0C, "$t6")
    a.swc1("$f2", 0x10, "$t6")
    a.swc1("$f4", 0x14, "$t6")
    a.swc1("$f19", 0x18, "$t6")
    a.swc1("$f17", 0x1C, "$t6")

    a.sub_s("$f0", "$f23", "$f2")
    a.mul_s("$f0", "$f0", "$f17")
    a.add_s("$f23", "$f2", "$f0")

    a.sub_s("$f0", "$f26", "$f4")
    a.mul_s("$f0", "$f0", "$f17")
    a.add_s("$f0", "$f4", "$f0")
    a.add_s("$f26", "$f0", "$f19")

    a.mul_s("$f22", "$f22", "$f17")
    a.mul_s("$f25", "$f25", "$f17")

    a.lw("$t1", 0x50, "$s0")
    a.sw("$t1", 0x0C, "$t4")
    a.lw("$t1", 0x54, "$s0")
    a.sw("$t1", 0x10, "$t4")
    a.lw("$t1", 0x58, "$s0")
    a.sw("$t1", 0x14, "$t4")
    a.lw("$t1", 0x5C, "$s0")
    a.sw("$t1", 0x18, "$t4")
    a.addiu("$t1", "$zero", 1)
    a.sw("$t1", 0x04, "$t4")
    a.addiu("$t2", "$zero", 480)
    a.addiu("$t3", "$zero", 272)
    a.sw("$zero", 0x50, "$s0")
    a.sw("$zero", 0x54, "$s0")
    a.sw("$t2", 0x58, "$s0")
    a.sw("$t3", 0x5C, "$s0")
    a.move("$a0", "$zero")
    a.move("$a1", "$zero")
    a.addiu("$a2", "$zero", 480)
    a.jal(sce_gu_scissor)
    a.addiu("$a3", "$zero", 272)

    a.label("ds_restore")
    a.lwc1("$f19", 0x14, "$sp")
    a.lw("$a3", 0x10, "$sp")
    a.lw("$v1", 0x0C, "$sp")
    a.lw("$v0", 0x08, "$sp")
    a.lw("$a1", 0x18, "$sp")
    a.lw("$a0", 0x04, "$sp")
    a.lw("$ra", 0x00, "$sp")
    a.addiu("$sp", "$sp", 0x20)

    a.label("ds_done")
    a.jr("$ra")
    a.nop()

    # --- hook_draw_sprite_ret (0x088e43b0) ---
    a.label("hook_draw_sprite_ret")
    a.li_addr("$t4", data_addr)
    a.lw("$t1", 0x04, "$t4")
    a.beqz("$t1", "dsr_skip")
    a.nop()
    a.sw("$zero", 0x04, "$t4")
    a.lw("$a0", 0x0C, "$t4")
    a.sw("$a0", 0x50, "$s0")
    a.lw("$a1", 0x10, "$t4")
    a.sw("$a1", 0x54, "$s0")
    a.lw("$a2", 0x14, "$t4")
    a.sw("$a2", 0x58, "$s0")
    a.lw("$a3", 0x18, "$t4")
    a.sw("$a3", 0x5C, "$s0")
    a.jal(sce_gu_scissor)
    a.nop()
    a.label("dsr_skip")
    a.lw("$ra", 0x54, "$sp")
    a.lui("$v0", 1)
    a.j(0x088E43B8)
    a.nop()

    # --- hook_draw_text (0x088e8924) ---
    a.label("hook_draw_text")
    a.li_addr("$t4", data_addr)
    a.lw("$t5", 0x00, "$t4")
    a.beqz("$t5", "dt_done")
    a.addiu("$t6", "$t4", 0x20)
    a.label("dt_loop")
    a.lwc1("$f0", 0x00, "$t6")
    a.c_le_s("$f0", "$f12")
    a.nop()
    a.bc1f("dt_next")
    a.nop()
    a.lwc1("$f0", 0x08, "$t6")
    a.c_le_s("$f12", "$f0")
    a.nop()
    a.bc1f("dt_next")
    a.nop()
    a.lwc1("$f0", 0x04, "$t6")
    a.c_le_s("$f0", "$f13")
    a.nop()
    a.bc1f("dt_next")
    a.nop()
    a.lwc1("$f0", 0x0C, "$t6")
    a.c_le_s("$f13", "$f0")
    a.nop()
    a.bc1f("dt_next")
    a.nop()

    a.lwc1("$f1", 0x10, "$t6")
    a.lwc1("$f2", 0x14, "$t6")
    a.lwc1("$f3", 0x18, "$t6")
    a.lwc1("$f4", 0x1C, "$t6")
    a.sub_s("$f12", "$f12", "$f1")
    a.mul_s("$f12", "$f12", "$f4")
    a.add_s("$f12", "$f12", "$f1")
    a.sub_s("$f13", "$f13", "$f2")
    a.mul_s("$f13", "$f13", "$f4")
    a.add_s("$f13", "$f13", "$f2")
    a.add_s("$f13", "$f13", "$f3")
    a.mul_s("$f14", "$f14", "$f4")
    a.mul_s("$f15", "$f15", "$f4")
    a.addiu("$s1", "$zero", 1)  # 气泡内文字启用 GU_LINEAR

    a.lw("$t1", 0x50, "$a0")
    a.sw("$t1", 0x120, "$t4")
    a.lw("$t1", 0x54, "$a0")
    a.sw("$t1", 0x124, "$t4")
    a.lw("$t1", 0x58, "$a0")
    a.sw("$t1", 0x128, "$t4")
    a.lw("$t1", 0x5C, "$a0")
    a.sw("$t1", 0x12C, "$t4")
    a.addiu("$t1", "$zero", 1)
    a.sw("$t1", 0x08, "$t4")
    a.addiu("$sp", "$sp", -0x18)
    a.sw("$ra", 0x00, "$sp")
    a.sw("$a0", 0x04, "$sp")
    a.sw("$a1", 0x08, "$sp")
    a.sw("$a2", 0x0C, "$sp")
    a.sw("$v0", 0x10, "$sp")
    a.move("$a0", "$zero")
    a.move("$a1", "$zero")
    a.addiu("$a2", "$zero", 480)
    a.jal(sce_gu_scissor)
    a.addiu("$a3", "$zero", 272)
    a.lw("$v0", 0x10, "$sp")
    a.lw("$a2", 0x0C, "$sp")
    a.lw("$a1", 0x08, "$sp")
    a.lw("$a0", 0x04, "$sp")
    a.lw("$ra", 0x00, "$sp")
    a.addiu("$sp", "$sp", 0x18)
    a.b("dt_done")
    a.nop()

    a.label("dt_next")
    a.addiu("$t5", "$t5", -1)
    a.bnez("$t5", "dt_loop")
    a.addiu("$t6", "$t6", 0x20)

    a.label("dt_done")
    a.mov_s("$f23", "$f16")
    a.mov_s("$f29", "$f15")
    a.jr("$ra")
    a.nop()

    # --- hook_draw_text_ret (0x088e8a8c) ---
    a.label("hook_draw_text_ret")
    a.li_addr("$t4", data_addr)
    a.lw("$t1", 0x08, "$t4")
    a.beqz("$t1", "dtr_skip")
    a.nop()
    a.sw("$zero", 0x08, "$t4")
    a.lw("$a0", 0x120, "$t4")
    a.lw("$a1", 0x124, "$t4")
    a.lw("$a2", 0x128, "$t4")
    a.jal(sce_gu_scissor)
    a.lw("$a3", 0x12C, "$t4")
    a.label("dtr_skip")
    a.lw("$ra", 0x7C, "$sp")
    a.jr("$ra")
    a.addiu("$sp", "$sp", 0xB0)

    # --- hook_snap_x (0x088e41dc) & hook_snap_y (0x088e4248) ---
    # 仅在 angle == 0 时将最终 PSP 屏幕坐标 (sx0, sy0) 对齐至整数像素并保持宽高不变，
    # 修复 0.5x 视口下奇数坐标精灵（如战斗「行动」「物品」按钮）右侧 2px 边框丢失问题。
    a.label("hook_snap_x")
    a.add_s("$f16", "$f16", "$f7")
    a.add_s("$f18", "$f18", "$f7")
    a.c_le_s("$f16", "$f18")
    a.nop()
    a.bc1f("hsx_neg")
    a.nop()
    a.trunc_w_s("$f5", "$f18")
    a.cvt_s_w("$f5", "$f5")
    a.c_eq_s("$f5", "$f18")
    a.nop()
    a.bc1t("hsx_pos_keep_max")
    a.nop()
    a.sub_s("$f5", "$f18", "$f16")
    a.trunc_w_s("$f16", "$f16")
    a.cvt_s_w("$f16", "$f16")
    a.jr("$ra")
    a.add_s("$f18", "$f16", "$f5")
    a.label("hsx_pos_keep_max")
    a.trunc_w_s("$f16", "$f16")
    a.jr("$ra")
    a.cvt_s_w("$f16", "$f16")

    a.label("hsx_neg")
    a.trunc_w_s("$f5", "$f16")
    a.cvt_s_w("$f5", "$f5")
    a.c_eq_s("$f5", "$f16")
    a.nop()
    a.bc1t("hsx_neg_keep_max")
    a.nop()
    a.sub_s("$f5", "$f16", "$f18")
    a.trunc_w_s("$f18", "$f18")
    a.cvt_s_w("$f18", "$f18")
    a.jr("$ra")
    a.add_s("$f16", "$f18", "$f5")
    a.label("hsx_neg_keep_max")
    a.trunc_w_s("$f18", "$f18")
    a.jr("$ra")
    a.cvt_s_w("$f18", "$f18")

    a.label("hook_snap_y")
    a.add_s("$f3", "$f3", "$f17")
    a.add_s("$f0", "$f0", "$f17")
    a.c_le_s("$f3", "$f0")
    a.nop()
    a.bc1f("hsy_neg")
    a.nop()
    a.trunc_w_s("$f5", "$f0")
    a.cvt_s_w("$f5", "$f5")
    a.c_eq_s("$f5", "$f0")
    a.nop()
    a.bc1t("hsy_pos_keep_max")
    a.nop()
    a.sub_s("$f5", "$f0", "$f3")
    a.trunc_w_s("$f3", "$f3")
    a.cvt_s_w("$f3", "$f3")
    a.jr("$ra")
    a.add_s("$f0", "$f3", "$f5")
    a.label("hsy_pos_keep_max")
    a.trunc_w_s("$f3", "$f3")
    a.jr("$ra")
    a.cvt_s_w("$f3", "$f3")

    a.label("hsy_neg")
    a.trunc_w_s("$f5", "$f3")
    a.cvt_s_w("$f5", "$f5")
    a.c_eq_s("$f5", "$f3")
    a.nop()
    a.bc1t("hsy_neg_keep_max")
    a.nop()
    a.sub_s("$f5", "$f3", "$f0")
    a.trunc_w_s("$f0", "$f0")
    a.cvt_s_w("$f0", "$f0")
    a.jr("$ra")
    a.add_s("$f3", "$f0", "$f5")
    a.label("hsy_neg_keep_max")
    a.trunc_w_s("$f0", "$f0")
    a.jr("$ra")
    a.cvt_s_w("$f0", "$f0")

    code_bytes = a.finish()
    assert len(code_bytes) <= 0x800, f"Code cave too big: {len(code_bytes)}"

    seg = bytearray(0x1000)
    seg[0:len(code_bytes)] = code_bytes
    struct.pack_into("<7f", seg, 0x800, 0.99, 1.0, 472.0, 138.0, 4.0, 0.5, 2.0)
    blcon_tpags = [35, 36, 41, 45, 48, 49, 51, 52, 57, 107, 338, 354, 360, -1]
    struct.pack_into(f"<{len(blcon_tpags)}i", seg, 0x820, *blcon_tpags)

    if upgrade:
        seg_file_off = struct.unpack_from("<I", elf, e_phoff + 3 * e_phentsize + 4)[0]
        if bytes(elf[seg_file_off:seg_file_off + 0x1000]) == bytes(seg):
            return 0
        elf[seg_file_off:seg_file_off + 0x1000] = seg
    else:
        pad = (0x1000 - (len(elf) % 0x1000)) % 0x1000
        seg_file_off = len(elf) + pad
        elf.extend(b"\x00" * pad)
        elf.extend(seg)

    struct.pack_into("<H", elf, 44, 4)
    struct.pack_into(
        "<8I",
        elf,
        e_phoff + 3 * e_phentsize,
        1,
        seg_file_off,
        0x08A52000,
        0x08A52000,
        0x1000,
        0x2000,
        7,
        0x1000,
    )

    patch_w(0x088DF4F4, _j_enc(a.labels["hook_begin_frame"]))
    patch_w(0x088E3F80, _jal_enc(a.labels["hook_draw_sprite"]))
    patch_w(0x088E3F84, 0)
    patch_w(0x088E43B0, _j_enc(a.labels["hook_draw_sprite_ret"]))
    patch_w(0x088E43B4, 0)
    patch_w(0x088E8924, _jal_enc(a.labels["hook_draw_text"]))
    patch_w(0x088E8928, 0)
    patch_w(0x088E41DC, _jal_enc(a.labels["hook_snap_x"]))
    patch_w(0x088E41E0, 0)
    patch_w(0x088E4248, _jal_enc(a.labels["hook_snap_y"]))
    patch_w(0x088E424C, 0)
    patch_w(0x088E8A8C, _j_enc(a.labels["hook_draw_text_ret"]))
    patch_w(0x088E8A90, 0)

    new_pbp = bytearray(eb[:elf_start])
    new_pbp.extend(elf)
    offs[7] = len(new_pbp)
    struct.pack_into("<8I", new_pbp, 8, *offs)
    new_pbp.extend(psar)

    eb[:] = new_pbp
    return len(code_bytes)
