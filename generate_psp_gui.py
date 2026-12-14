#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""《传说之下 / Undertale》PSP 汉化修复版 —— 一键生成器（全中文图形界面）

把原先分开的两步合并为一个流程：
  1. 预处理：正版 PC data.win  ->  PSP 资源（CLUT4/CLUT8/TEXTURES/ATLAS/SOUNDS）
  2. 打补丁：应用 patch/cn_patch.utp -> 汉化数据
  3. 组装：复制 EBOOT.PBP / CONFIG.JSN -> 生成可直接拷进记忆棒的 UNDERTALE_PSP/

用户只需选择一次游戏目录，点一次「开始生成」。
"""

import os
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, scrolledtext, ttk

# --------------------------------------------------------------------------
# 版本
# --------------------------------------------------------------------------
APP_VERSION = "0.3.2"


# --------------------------------------------------------------------------
# 路径
# --------------------------------------------------------------------------
def _app_dir():
    """用户可见数据目录（result/ 与 replacement/）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


APP_DIR = _app_dir()
RESULT_DIR = os.path.join(APP_DIR, "PSPreprocessor", "result")
REPLACEMENT_DIR = os.path.join(APP_DIR, "PSPreprocessor", "replacement")
OUTPUT_DIR = os.path.join(APP_DIR, "UNDERTALE_PSP")
PATCH_PATH = os.path.join(APP_DIR, "patch", "cn_patch.utp")

# --------------------------------------------------------------------------
# butterscotch 预处理后端
# --------------------------------------------------------------------------
# 优先用随包附带的 bslib/（从官方预处理器提取的同版本模块），
# 这样用户无需单独运行 Butterscotch Preprocessor.exe。
_bs_ready = False
_bs_error = None


def _ensure_butterscotch():
    """导入 butterscotch 预处理后端。"""
    global _bs_ready, _bs_error
    if _bs_ready:
        return True
    if _bs_error:
        return False
    candidates = [
        os.path.join(APP_DIR, "bslib"),
        os.path.join(getattr(sys, "_MEIPASS", ""), "bslib"),
    ]
    for c in candidates:
        if c and os.path.isdir(c):
            sys.path.insert(0, c)
            break
    try:
        import butterscotch  # noqa: F401
        _bs_ready = True
        return True
    except Exception as e:
        _bs_error = str(e)
        return False


def find_data_win(folder):
    """在游戏目录顶层查找唯一的 data.win。"""
    if not os.path.isdir(folder):
        raise RuntimeError("游戏目录不存在：" + str(folder))
    hits = [
        os.path.join(folder, n)
        for n in os.listdir(folder)
        if n.lower() == "data.win" and os.path.isfile(os.path.join(folder, n))
    ]
    if not hits:
        raise RuntimeError("在 " + folder + " 中没有找到 data.win，请确认选择的是正版游戏根目录。")
    if len(hits) > 1:
        raise RuntimeError("在 " + folder + " 中找到多个 data.win，无法确定使用哪一个。")
    return hits[0]


def find_credits_txt(folder):
    """查找 credits.txt（可选）。"""
    p = os.path.join(folder, "credits.txt")
    return p if os.path.isfile(p) else None


def load_external_audio(folder, log=None):
    """加载游戏目录顶层的 .ogg / .wav（流式音频）。"""
    out = {}
    if not os.path.isdir(folder):
        return out
    for n in os.listdir(folder):
        low = n.lower()
        if low.endswith(".ogg") or low.endswith(".wav"):
            try:
                with open(os.path.join(folder, n), "rb") as f:
                    out[n] = f.read()
                if log:
                    log("发现外部音频：" + n)
            except OSError as e:
                if log:
                    log("警告：无法读取 " + n + "：" + str(e))
    return out


# 与官方发行包 CONFIG.JSN 一致：○ = 确认（Z），× = 取消（X）。
# 不做成可选项——默认值搞反会让玩家以为按键坏了。
CONFIG_JSN = (
    '{"deferDrawToAfterAllSteps":true,"debugOverlayEnabled":false,"fileSystem":{},'
    '"controllerMappings":{"8":13,"64":40,"128":37,"16":38,"32":39,"4096":67,'
    '"8192":90,"16384":88,"9":27},"disabledObjects":[]}'
)
LINEARFILTER_TXT = ""


def run_preprocess(folder, log):
    """第一步：正版 data.win -> PSP 资源，写入 PSPreprocessor/result/。"""
    if not _ensure_butterscotch():
        raise RuntimeError(
            "预处理后端不可用（缺少 bslib 目录或依赖）。\n"
            "请确认压缩包完整，或先安装 Pillow：python -m pip install Pillow\n"
            "原始错误：" + str(_bs_error)
        )
    import butterscotch

    data_win = find_data_win(folder)
    credits_src = find_credits_txt(folder)
    log("找到 data.win：" + data_win)
    if credits_src:
        log("找到 credits.txt：" + credits_src)

    log("正在读取 data.win ...")
    with open(data_win, "rb") as f:
        data = f.read()
    log("  " + str(len(data)) + " 字节")

    replacements = {}
    if os.path.isdir(REPLACEMENT_DIR):
        try:
            replacements = butterscotch.load_replacements(REPLACEMENT_DIR, log=log)
        except Exception as e:
            log("警告：替换资源加载失败：" + str(e))
    external_audio = load_external_audio(folder, log=log)

    started = time.time()
    result = butterscotch.process_data_win(
        data,
        log=log,
        replacements=replacements,
        external_audio_files=external_audio,
    )
    elapsed = time.time() - started

    os.makedirs(RESULT_DIR, exist_ok=True)
    out_files = {
        "CLUT4.BIN": result.clut4_bin,
        "CLUT8.BIN": result.clut8_bin,
        "TEXTURES.BIN": result.textures_bin,
        "ATLAS.BIN": result.atlas_bin,
        "SOUNDS.BIN": result.sounds_bin,
    }
    for fname, blob in out_files.items():
        path = os.path.join(RESULT_DIR, fname)
        with open(path, "wb") as f:
            f.write(blob)
        log("已写入 " + path + " (" + str(len(blob)) + " 字节)")

    # SOUNDBNK.BIN
    sbnk = os.path.join(REPLACEMENT_DIR, "SOUNDBNK.BIN")
    if os.path.isfile(sbnk):
        dst = os.path.join(RESULT_DIR, "SOUNDBNK.BIN")
        shutil.copy2(sbnk, dst)
        log("已复制 " + sbnk + " -> " + dst)
    else:
        log("未找到 SOUNDBNK.BIN：" + sbnk)

    # CONFIG.JSN
    with open(os.path.join(RESULT_DIR, "CONFIG.JSN"), "w", encoding="utf-8") as f:
        f.write(CONFIG_JSN)
    log("已写入 CONFIG.JSN")

    with open(os.path.join(RESULT_DIR, "linearfilter.txt"), "w", encoding="utf-8") as f:
        f.write(LINEARFILTER_TXT)
    log("已写入 linearfilter.txt")

    if credits_src:
        shutil.copy2(credits_src, os.path.join(RESULT_DIR, "credits.txt"))
        log("已复制 credits.txt")

    # 把原始 data.win 也放进去，供第二步作为 base
    shutil.copy2(data_win, os.path.join(RESULT_DIR, "data.win"))
    log("已复制 data.win 到 result/")

    game_name = getattr(result, "game_name", "") or "UNDERTALE"
    log("处理完成，耗时 " + ("%.1f" % elapsed) + " 秒 — 输出目录：" + RESULT_DIR)
    return game_name


# --------------------------------------------------------------------------
# UTP1 差量补丁应用
# --------------------------------------------------------------------------
def _xor_bytes(a, b):
    if len(a) != len(b):
        raise ValueError("XOR 长度不一致")
    if not a:
        return b""
    ia = int.from_bytes(a, "little")
    ib = int.from_bytes(b, "little")
    return (ia ^ ib).to_bytes(len(a), "little")


def _parse_iff_chunks(data):
    import struct
    if data[:4] != b"FORM":
        raise RuntimeError("不是有效的 GameMaker data.win（缺少 FORM 头）")
    chunks = {}
    pos = 8
    n = len(data)
    while pos + 8 <= n:
        tag = data[pos : pos + 4].decode("ascii", errors="replace")
        size = struct.unpack_from("<I", data, pos + 4)[0]
        chunks[tag] = data[pos + 8 : pos + 8 + size]
        pos += 8 + size
    return chunks


def apply_utp(base_dir, out_dir, utp_path, verify_base_hash=True, log=None):
    """第二步：把 cn_patch.utp 应用到 base_dir，输出到 out_dir。"""
    import hashlib
    import json
    import lzma
    import struct

    def _log(m):
        if log:
            log(m)

    with open(utp_path, "rb") as f:
        magic = f.read(4)
        if magic != b"UTP1":
            raise RuntimeError("无效的 .utp 补丁文件（魔数不匹配）")
        hlen = struct.unpack("<I", f.read(4))[0]
        manifest = json.loads(f.read(hlen).decode("utf-8"))
        blobs = f.read()

    os.makedirs(out_dir, exist_ok=True)

    win_info = manifest["files"]["data.win"]
    with open(os.path.join(base_dir, "data.win"), "rb") as f:
        base_win = f.read()

    actual = hashlib.sha256(base_win).hexdigest()
    if verify_base_hash and actual != win_info["base_sha256"]:
        raise RuntimeError(
            "输入的 data.win 校验不匹配！\n"
            "期望 SHA-256: " + win_info["base_sha256"] + "\n"
            "实际 SHA-256: " + actual + "\n"
            "请确认放入的是正版《Undertale》v1.08 文件。"
        )

    base_chunks = _parse_iff_chunks(base_win)
    body = bytearray()
    for ch in manifest["data_win_chunks"]:
        tag = ch["tag"]
        action = ch["action"]
        if action == "copy_base":
            payload = base_chunks[tag]
        elif action == "xor_base":
            comp = blobs[ch["blob_off"] : ch["blob_off"] + ch["blob_len"]]
            payload = _xor_bytes(base_chunks[tag], lzma.decompress(comp))
        else:
            comp = blobs[ch["blob_off"] : ch["blob_off"] + ch["blob_len"]]
            payload = lzma.decompress(comp)
        if hashlib.sha256(payload).hexdigest() != ch["sha256"]:
            raise RuntimeError("数据块 " + tag + " 校验失败")
        body.extend(tag.encode("ascii"))
        body.extend(struct.pack("<I", len(payload)))
        body.extend(payload)

    out_win = b"FORM" + struct.pack("<I", len(body)) + bytes(body)
    if hashlib.sha256(out_win).hexdigest() != win_info["target_sha256"]:
        raise RuntimeError("生成的 data.win 校验失败")
    with open(os.path.join(out_dir, "data.win"), "wb") as f:
        f.write(out_win)
    _log("已生成汉化 data.win (" + str(len(out_win)) + " 字节)")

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
            data = _xor_bytes(b_data, lzma.decompress(comp))
        else:
            comp = blobs[info["blob_off"] : info["blob_off"] + info["blob_len"]]
            data = lzma.decompress(comp)
        if hashlib.sha256(data).hexdigest() != info["target_sha256"]:
            raise RuntimeError("文件 " + fn + " 校验失败")
        with open(os.path.join(out_dir, fn), "wb") as f:
            f.write(data)
        _log("已生成汉化 " + fn)


# --------------------------------------------------------------------------
# 第三步：组装成品
# --------------------------------------------------------------------------
def assemble(out_dir, log):
    """复制 EBOOT.PBP / CONFIG.JSN 等，组装成可运行的 UNDERTALE_PSP/。"""
    copied = []
    for extra in ["EBOOT.PBP", "CONFIG.JSN"]:
        src = os.path.join(APP_DIR, extra)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(out_dir, extra))
            copied.append(extra)
            log("已写入 " + extra)
        else:
            log("警告：缺少 " + extra + "，生成的包将无法在 PSP 上运行")

    with open(os.path.join(out_dir, "linearfilter.txt"), "wb") as f:
        pass
    copied.append("linearfilter.txt")
    log("已写入 linearfilter.txt (0 字节)")

    scripts_dir = os.path.join(APP_DIR, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from heart_2x2 import patch_heart_2x2
    atlas_p = os.path.join(out_dir, "ATLAS.BIN")
    tex_p = os.path.join(out_dir, "TEXTURES.BIN")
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
            log("已应用 2x2 对称心形贴图 (" + str(_nh) + " 个 TPAG)")

    for fn in os.listdir(RESULT_DIR):
        if fn.startswith("."):
            continue  # skip .gitkeep / hidden placeholders
        dst = os.path.join(out_dir, fn)
        src = os.path.join(RESULT_DIR, fn)
        if os.path.isfile(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            log("已复制附加文件 " + fn)
    return copied


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------
class OneClickApp:
    def __init__(self, root):
        self.win = root
        self.win.title("《传说之下》PSP 汉化修复版 一键生成器  v" + APP_VERSION)
        self.win.geometry("720x560")
        self.win.resizable(False, False)

        self.game_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="请选择正版《Undertale》游戏目录，然后点击「一键生成」。" )
        self._build()

    def _build(self):
        pad = {"padx": 14, "pady": 6}

        ttk.Label(
            self.win,
            text="《传说之下 / Undertale》PSP 汉化修复版 一键生成器",
            font=("Microsoft YaHei UI", 14, "bold"),
        ).pack(pady=(12, 2))

        ttk.Label(
            self.win,
            text="选择正版 PC 版《Undertale》v1.08 的游戏根目录（内含 data.win），\n"
            "程序会自动完成「预处理 → 汉化 → 组装」全过程。",
            justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 4))

        ttk.Label(
            self.win,
            text="版本 v" + APP_VERSION + "  ·  含锐利文字、1:1 无裁剪气泡与 0 字节 linearfilter.txt",
            foreground="#777777",
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", padx=16, pady=(0, 8))

        f1 = ttk.Frame(self.win)
        f1.pack(fill="x", **pad)
        ttk.Label(f1, text="游戏目录：", width=12).pack(side="left")
        ttk.Entry(f1, textvariable=self.game_var).pack(
            side="left", fill="x", expand=True, padx=(0, 6)
        )
        ttk.Button(f1, text="浏览…", command=self.browse).pack(side="left")

        f2 = ttk.Frame(self.win)
        f2.pack(fill="x", padx=14, pady=(0, 2))
        ttk.Label(
            f2,
            text="按键：○ 确认 / × 取消（与官方一致）",
            foreground="#555555",
        ).pack(side="left")

        btns = ttk.Frame(self.win)
        btns.pack(fill="x", padx=14, pady=8)
        self.go_btn = ttk.Button(btns, text="一键生成", command=self.start)
        self.go_btn.pack(side="left")
        ttk.Button(btns, text="打开输出目录", command=self.open_output).pack(
            side="left", padx=(10, 0)
        )

        self.log_box = scrolledtext.ScrolledText(
            self.win, height=17, state="disabled", wrap="word"
        )
        self.log_box.pack(fill="both", expand=True, padx=14, pady=(2, 6))

        ttk.Label(self.win, textvariable=self.status_var).pack(
            anchor="w", padx=14, pady=(0, 10)
        )

    # --- helpers ---
    def log(self, msg):
        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", str(msg) + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")

        self.win.after(0, _append)

    def set_status(self, text):
        self.win.after(0, lambda: self.status_var.set(text))

    def browse(self):
        d = filedialog.askdirectory(title="选择正版《Undertale》游戏根目录")
        if d:
            self.game_var.set(d)

    def open_output(self):
        if os.path.isdir(OUTPUT_DIR):
            try:
                os.startfile(OUTPUT_DIR)
            except AttributeError:
                subprocess.Popen(["xdg-open", OUTPUT_DIR])
        else:
            messagebox.showinfo("提示", "还没有生成输出目录。")

    # --- main flow ---
    def start(self):
        folder = self.game_var.get().strip()
        if not folder:
            messagebox.showwarning("请先选择目录", "请选择正版《Undertale》游戏根目录。")
            return
        if not os.path.isdir(folder):
            messagebox.showerror("目录无效", "目录不存在：\n" + folder)
            return
        if not os.path.exists(PATCH_PATH):
            messagebox.showerror("缺少补丁", "未找到差量补丁：\n" + PATCH_PATH)
            return
        self.go_btn.configure(state="disabled")
        self.set_status("正在生成，请稍候…")
        threading.Thread(target=self._run, args=(folder,), daemon=True).start()

    def _run(self, folder):
        try:
            self.log("=" * 52)
            self.log("【第 1 步 / 共 3 步】预处理正版游戏资源")
            self.log("=" * 52)
            run_preprocess(folder, self.log)

            self.log("")
            self.log("=" * 52)
            self.log("【第 2 步 / 共 3 步】应用简体中文汉化补丁")
            self.log("=" * 52)
            apply_utp(RESULT_DIR, OUTPUT_DIR, PATCH_PATH, verify_base_hash=True, log=self.log)

            self.log("")
            self.log("=" * 52)
            self.log("【第 3 步 / 共 3 步】组装 PSP 成品")
            self.log("=" * 52)
            assemble(OUTPUT_DIR, self.log)

            self.log("")
            self.log("全部完成！输出目录：" + OUTPUT_DIR)
            self.set_status("生成成功！可复制到 PSP/GAME/ 目录。")
            self.win.after(
                0,
                lambda: messagebox.showinfo(
                    "生成完成",
                    "PSP 汉化修复版已生成：\n" + OUTPUT_DIR + "\n\n"
                    "请把该文件夹复制到记忆棒的 PSP/GAME/ 目录下。",
                ),
            )
        except Exception as e:
            tb = traceback.format_exc()
            self.log("")
            self.log("错误：" + str(e))
            self.log(tb)
            self.set_status("生成失败，请查看日志。")
            err = str(e)
            self.win.after(0, lambda: messagebox.showerror("生成失败", err))
        finally:
            self.win.after(0, lambda: self.go_btn.configure(state="normal"))


def _cli(argv):
    """无界面模式：--cli <游戏目录>
    供自动化测试与高级用户使用。"""
    folder = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--cli" and i + 1 < len(argv):
            folder = argv[i + 1]
            i += 2
            continue
        i += 1
    if not folder:
        return False

    def log(m):
        print(str(m), flush=True)

    try:
        log("【1/3】预处理")
        run_preprocess(folder, log)
        log("【2/3】应用汉化补丁")
        apply_utp(RESULT_DIR, OUTPUT_DIR, PATCH_PATH, True, log)
        log("【3/3】组装成品")
        assemble(OUTPUT_DIR, log)
        log("完成：" + OUTPUT_DIR)
        return True
    except Exception as e:
        import traceback
        log("错误：" + str(e))
        log(traceback.format_exc())
        return False


def main():
    if len(sys.argv) > 1 and "--cli" in sys.argv:
        ok = _cli(sys.argv[1:])
        sys.exit(0 if ok else 1)
    root = tk.Tk()
    OneClickApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
