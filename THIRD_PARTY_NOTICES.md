# 第三方组件与许可声明 / Third-Party Notices

本仓库中的**原创构建脚本**（`generate_psp.py`、`generate_psp_gui.py`、`make_cn_diff.py`、
`scripts/apply_all_patches.py` 及 `一键生成PSP版.bat`）以 **MIT** 协议发布，详见 [LICENSE](LICENSE)。

但本项目**产出物与运行包**包含或依赖下列第三方组件，它们各自适用**不同的许可证**。
MIT 许可仅覆盖上述原创脚本，**不覆盖**下列组件。

The original build scripts in this repository are released under the **MIT** license
(see [LICENSE](LICENSE)). The build **outputs and release packages** include or depend on
the third-party components below, each governed by its **own** license. The MIT license
does **not** extend to these components.

---

## 1. Butterscotch — AGPL-3.0

- **组件**：GameMaker: Studio 运行器实现，以及 `EBOOT.PBP` 内与之对应的 PSP MIPS 运行时代码。
- **作者**：MrPowerGamerBR
- **来源**：https://github.com/ButterscotchRunner/Butterscotch
- **许可证**：**GNU Affero General Public License v3.0 (AGPL-3.0)**

`EBOOT.PBP` 是 Butterscotch 运行器的 PSP 移植与修改版本（含摇杆映射、按键与退出逻辑补丁），
属于 AGPL-3.0 定义的衍生作品。**任何分发 `EBOOT.PBP` 或包含它的构建包的行为，都必须遵守 AGPL-3.0**，
包括但不限于：随附完整许可证文本、提供对应源代码、保留版权声明与致谢。

> AGPL-3.0 全文：https://www.gnu.org/licenses/agpl-3.0.txt

## 2. butterscotch-psp — PSP 移植与预处理工作流

- **组件**：PSP 平台移植、`PSPreprocessor` 目录结构与本地构建流程。
- **作者**：SandstoneDev
- **来源**：https://github.com/SandstoneDev/butterscotch-psp
- **许可证**：沿用上游 Butterscotch 的 AGPL-3.0（除非该仓库另有声明）。

## 3. UNDERTALE PSP Port — `Butterscotch Preprocessor.exe`

- **组件**：PSP 移植版配套的资源预处理工具（`PSPreprocessor/Butterscotch Preprocessor.exe`）。
- **作者**：Sérgiodev
- **来源**：https://www.reddit.com/r/PSP/comments/1xaa3gcc/undertale_psp_port_by_s%C3%A9rgiodev/
- **说明**：该二进制由 PyInstaller 打包，内含 Python 3.14 运行时、Pillow、NumPy、
  Tcl/Tk 等组件，各自适用其原始许可证（PSF License、HPND、BSD-3-Clause 等）。
  **本仓库源码树不包含该文件**，仅在 Releases 运行包中分发。

## 4. 《传说之下 / Undertale》简体中文文本与字库

- **来源**：原 PC 版《Undertale》简体中文汉化组的翻译成果与基础中文字库。
- **权利状态**：**版权归原汉化组与原作者 Toby Fox 所有**，本项目不主张任何权利。
- **合规说明**：本仓库**不包含**任何游戏文本、字库、`data.win`、`*.BIN`、`*.PBP` 或完整成品包。
  用户须自备正版 PC 版游戏，补丁在本地由用户自己的正版文件合成。

## 5. PPSSPP

- **用途**：仅作为测试与验证环境（`480×272` 渲染、字库排版、按键映射）。
- **来源**：https://www.ppsspp.org/
- **许可证**：GPL-2.0-or-later
- **说明**：本项目不包含也不分发 PPSSPP。

---

## 合规红线 / Compliance Red Lines

1. **禁止**在源码仓库、Issue、PR 或文档中附带 `data.win`、`*.BIN`、`*.PBP`、
   `*.exe`、`*.utp` 或任何游戏本体资源与完整成品压缩包。
2. 分发含 `EBOOT.PBP` 的运行包时，**必须**遵守 AGPL-3.0 并保留上述全部致谢。
3. 上游采用 AGPL-3.0 的组件，其修改与分发不受本仓库 MIT 许可的影响或豁免。

---

*本文件仅为许可信息的汇总说明，不构成法律意见。各组件的最终解释以其原始许可证文本为准。*
