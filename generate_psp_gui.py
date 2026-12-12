#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""《传说之下 / Undertale》PSP 汉化修复版 全中文图形化生成器"""
import os
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from generate_psp import apply_utp


class UndertalePspBuilderApp:
    def __init__(self, root_win: tk.Tk):
        self.win = root_win
        self.win.title("《传说之下》PSP 汉化修复版 生成器")
        self.win.geometry("680x440")
        self.win.resizable(False, False)

        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        self.default_base = os.path.join(self.app_dir, "PSPreprocessor", "result")
        self.default_out = os.path.join(self.app_dir, "UNDERTALE_PSP")
        self.default_patch = os.path.join(self.app_dir, "patch", "cn_patch.utp")

        self.base_var = tk.StringVar(value=self.default_base)
        self.out_var = tk.StringVar(value=self.default_out)
        self.status_var = tk.StringVar(value="请先运行预处理工具生成 result 目录，或直接选择已有的预处理目录。")

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 14, "pady": 6}

        title = ttk.Label(
            self.win,
            text="《传说之下 / Undertale》PSP 汉化修复版 一键生成器",
            font=("Microsoft YaHei UI", 13, "bold"),
        )
        title.pack(pady=(12, 4))

        desc = ttk.Label(
            self.win,
            text="第一步：启动中文版预处理器并选择正版 PC 游戏目录，生成 result 文件夹。\n"
                 "第二步：点击下方“一键生成 PSP 版”，自动校验并应用汉化与摇杆/按键居中修复。",
            justify="left",
        )
        desc.pack(anchor="w", padx=16, pady=(0, 8))

        # 预处理目录选择
        f1 = ttk.Frame(self.win)
        f1.pack(fill="x", **pad)
        ttk.Label(f1, text="预处理目录 (result)：", width=18).pack(side="left")
        ttk.Entry(f1, textvariable=self.base_var).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(f1, text="浏览…", command=self.browse_base).pack(side="left")

        # 输出目录选择
        f2 = ttk.Frame(self.win)
        f2.pack(fill="x", **pad)
        ttk.Label(f2, text="输出目录：", width=18).pack(side="left")
        ttk.Entry(f2, textvariable=self.out_var).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(f2, text="浏览…", command=self.browse_out).pack(side="left")

        # 操作按钮
        btns = ttk.Frame(self.win)
        btns.pack(fill="x", padx=14, pady=10)
        self.prep_btn = ttk.Button(btns, text="1. 启动中文预处理器", command=self.launch_preprocessor)
        self.prep_btn.pack(side="left", padx=(0, 10))
        self.build_btn = ttk.Button(btns, text="2. 一键生成 PSP 版", command=self.start_build)
        self.build_btn.pack(side="left")

        # 日志区
        self.log_box = tk.Text(self.win, height=11, state="disabled", wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=14, pady=(2, 6))

        ttk.Label(self.win, textvariable=self.status_var).pack(anchor="w", padx=14, pady=(0, 10))

    def log(self, msg: str):
        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.win.after(0, _append)

    def browse_base(self):
        d = filedialog.askdirectory(title="选择 PSPreprocessor 生成的 result 目录")
        if d:
            self.base_var.set(d)

    def browse_out(self):
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self.out_var.set(d)

    def launch_preprocessor(self):
        exe = os.path.join(self.app_dir, "PSPreprocessor", "Butterscotch Preprocessor.exe")
        if not os.path.exists(exe):
            messagebox.showerror("未找到预处理器", f"找不到文件：\n{exe}")
            return
        self.log("正在启动中文版 Butterscotch PSP 预处理器…")
        subprocess.Popen([exe], cwd=os.path.dirname(exe))

    def start_build(self):
        self.build_btn.configure(state="disabled")
        self.status_var.set("正在校验并生成 PSP 汉化修复版，请稍候…")
        threading.Thread(target=self._run_build, daemon=True).start()

    def _run_build(self):
        try:
            base_dir = self.base_var.get().strip()
            out_dir = self.out_var.get().strip()
            if not os.path.exists(os.path.join(base_dir, "data.win")):
                raise RuntimeError("未在预处理目录中找到 data.win，请先运行预处理器处理正版游戏。")
            if not os.path.exists(self.default_patch):
                raise RuntimeError(f"未找到差量补丁文件：\n{self.default_patch}")

            self.log("正在校验正版文件并应用 cn_patch.utp 差量补丁…")
            apply_utp(base_dir, out_dir, self.default_patch, verify_base_hash=True)
            self.log("已还原 data.win、ATLAS.BIN、TEXTURES.BIN、CLUT4/8.BIN。")

            for extra in ["EBOOT.PBP", "CONFIG.JSN"]:
                src = os.path.join(self.app_dir, extra)
                if os.path.exists(src):
                    shutil.copy2(src, os.path.join(out_dir, extra))
                    self.log(f"已写入 {extra}")

            for fn in os.listdir(base_dir):
                dst = os.path.join(out_dir, fn)
                src = os.path.join(base_dir, fn)
                if os.path.isfile(src) and not os.path.exists(dst):
                    shutil.copy2(src, dst)
                    self.log(f"已复制附加文件 {fn}")

            self.log(f"\n全部完成！输出目录：{out_dir}")
            self.win.after(0, lambda: self.status_var.set("生成成功！可直接拷贝到 PSP/GAME/ 目录。"))
            self.win.after(0, lambda: messagebox.showinfo("生成完成", f"PSP 汉化修复版已生成：\n{out_dir}\n\n请将该文件夹复制到 PSP 记忆棒的 PSP/GAME/ 目录下。"))
        except Exception as e:
            err = str(e)
            self.log(f"错误：{err}")
            self.win.after(0, lambda: self.status_var.set("生成失败，请检查日志提示。"))
            self.win.after(0, lambda: messagebox.showerror("生成失败", err))
        finally:
            self.win.after(0, lambda: self.build_btn.configure(state="normal"))


if __name__ == "__main__":
    root = tk.Tk()
    app = UndertalePspBuilderApp(root)
    root.mainloop()
