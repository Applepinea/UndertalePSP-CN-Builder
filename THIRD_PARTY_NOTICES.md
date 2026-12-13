# 第三方组件与许可声明 / Third-Party Notices

**本仓库整体以 [GNU Affero General Public License v3.0](LICENSE)（AGPL-3.0）发布。**

本仓库包含的所有原创构建脚本（`generate_psp.py`、`generate_psp_gui.py`、`make_cn_diff.py`、
`scripts/apply_all_patches.py`、`scripts/bubble_font.py`、`tools/*.py`）与上游 **Butterscotch** 保持一致，
统一采用 **AGPL-3.0**，而非单独的宽松许可。这样做的目的是让整个工具链（脚本 + 运行器 +
预处理流程）处于**同一许可证**之下，避免原创脚本与衍生运行器之间出现许可边界争议。

**This repository is distributed as a whole under the
[GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0).** All original build scripts are
licensed under **AGPL-3.0**, matching the upstream **Butterscotch** runner, so the entire
toolchain (scripts + runner + preprocessing workflow) sits under a single license.

---

## 1. Butterscotch — AGPL-3.0

- **组件**：GameMaker: Studio 运行器实现，以及 `EBOOT.PBP` 内与之对应的 PSP MIPS 运行时代码。
- **作者**：MrPowerGamerBR
- **来源**：https://github.com/ButterscotchRunner/Butterscotch
- **许可证**：**GNU Affero General Public License v3.0 (AGPL-3.0)**

`EBOOT.PBP` 是 Butterscotch 运行器的 PSP 移植与修改版本（含摇杆映射、按键与退出逻辑补丁），
属于 AGPL-3.0 定义的衍生作品。**分发 `EBOOT.PBP` 或包含它的构建包时，必须遵守 AGPL-3.0**：
随附完整许可证文本、提供对应源代码、保留版权声明与致谢。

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
  这些组件**不因本项目的 AGPL-3.0 而改变许可**，其原始条款继续有效。
  **本仓库源码树不包含该文件**，仅在 Releases 运行包中分发。

## 4. 《传说之下 / Undertale》简体中文文本与字库

- **来源**：**百度 Undertale 吧 · 贴吧汉化组**（Undertale Tieba Localization Group，
  现名「好人汉化组」）2016/05/01 首发的 PC 版简体中文翻译与基础中文字库；
  以及后续 **依旧W如此** 制作的 PSV / PC 移植版（补充翻译：**百影虱子**；
  测试与支持：**_小狸飞刀_**/AdventCirno）。
- **核心成员**：组长 / 主力程序 **好人Ⅲ（DEMO）**(@此人没有名字)，及初翻、校对、
  润色、美工、测试等全体成员（完整名单见仓库
  [README.md](README.md#汉化--chinese-localization) 的「致谢」章节）。
- **权利状态**：**版权归 Undertale吧_贴吧汉化组（现「好人汉化组」）与原作者
  Toby Fox 所有**，本项目不主张任何权利，仅依据 AGPL-3.0 开源精神致谢引用。
- **重要**：**游戏资产与文本不受 AGPL-3.0 覆盖**。本仓库的 AGPL-3.0 仅适用于本项目
  自己编写的代码；它不能也不授权任何人分发游戏本体资源。
- **合规说明**：本仓库**不包含**任何游戏文本、字库、`data.win`、`*.BIN`、`*.PBP` 或完整成品包。
  用户须自备正版 PC 版游戏，补丁在本地由用户自己的正版文件合成。

## 5. PPSSPP

- **用途**：仅作为测试与验证环境（`480×272` 渲染、字库排版、按键映射）。
- **来源**：https://www.ppsspp.org/
- **许可证**：GPL-2.0-or-later
- **说明**：本项目不包含也不分发 PPSSPP。

---

## 使用 AGPL-3.0 的实际影响 / What AGPL-3.0 Means Here

| 场景 | 要求 |
|---|---|
| 修改脚本并**仅自己使用** | 无需公开，AGPL 不限制私人使用 |
| **分发**修改后的脚本或构建包 | 必须以 AGPL-3.0 提供**完整对应源代码**，并保留版权声明 |
| 通过网络**提供服务**（SaaS） | AGPL 第 13 条：须向网络用户提供获取源代码的方式 |
| 打包分发给普通玩家 | 需随附 LICENSE 全文与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 致谢 |

> 本项目的定位是**本地离线构建工具**，不提供网络服务，因此 AGPL 第 13 条的
> 网络交互义务在常规使用下不会被触发；但一旦有人把它做成在线服务，该条款即适用。

---

## 合规红线 / Compliance Red Lines

1. **禁止**在源码仓库、Issue、PR 或文档中附带 `data.win`、`*.BIN`、`*.PBP`、
   `*.exe`、`*.utp` 或任何游戏本体资源与完整成品压缩包。
2. 分发本项目（含 `EBOOT.PBP`）时，**必须**遵守 AGPL-3.0：随附许可证全文、
   提供对应源代码、保留全部致谢。
3. **AGPL-3.0 不授予任何游戏资产权利**。游戏文本、字库与美术资源仍归
   **Undertale吧_贴吧汉化组**（现「好人汉化组」）与原作者 Toby Fox 所有，
   本项目不因开源许可而获得或转授这些权利。

---

*本文件仅为许可信息的汇总说明，不构成法律意见。各组件的最终解释以其原始许可证文本为准。*
