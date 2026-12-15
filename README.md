# Undertale PSP 简体中文版生成器 / Undertale PSP Chinese Patcher

**当前版本 / Current version: v0.3.3** —— 心形和小弹幕按 PC 原版朝向与形状重画；对话气泡不再压住战斗框、不再贴屏幕右边；补译 62 条遗漏的英文；锐利点对点文字渲染与 0 字节 `linearfilter.txt`。

一个用于本地生成《传说之下 / Undertale》PSP 简体中文版的差量构建工具。本仓库**不包含任何游戏本体资源、音乐或版权文件**，需要你自备 PC 正版游戏文件并在本地合成最终的 PSP 自制程序包。

A local delta-patch builder for the Simplified Chinese PSP port of *Undertale*. This repository **contains no copyrighted game assets, audio, or binaries**—you provide your own legal PC copy of the game and build the PSP package locally.

---

## ⚠️ 机型兼容性（重要，请先确认）/ Hardware Compatibility

> **本作需要 PSP 的 64 MB 内存模式（`MEMSIZE=1`）。
> PSP-1000 只有 32 MB 内存，无法运行，请勿尝试。**

| 机型 | 内存 | 是否支持 |
|---|---|---|
| **PSP-1000**（初代"厚机"） | 32 MB | ❌ **不支持** |
| **PSP-2000**（Slim & Lite） | 64 MB | ✅ 支持 |
| **PSP-3000**（Brite） | 64 MB | ✅ 支持 |
| **PSP Go**（PSP-N1000） | 64 MB | ✅ 支持 |
| **PSP Street**（PSP-E1000） | 64 MB | ✅ 支持 |
| **PPSSPP**（电脑 / 手机模拟器） | — | ✅ 支持 |

**不支持 PSP-1000 的原因**：本作的 PSP 移植需要一次性把大量资源载入内存，
运行器以 64 MB 模式构建（`PARAM.SFO` 中 `MEMSIZE=1`）。PSP-1000 的 32 MB
物理内存无法满足该模式的启动条件，会在启动阶段失败，**不是可以通过设置绕过的问题**。

除此之外还需满足：

- 记忆棒可用空间 **≥ 200 MB**（成品约 170 MB），格式为 **FAT32**
- 已安装**自制固件（CFW）或 HEN**——官方系统无法运行自制程序
- 系统版本建议 **6.60 / 6.61**（PRO / LME 系列均可）

**Model summary (English)**: Requires the 64 MB PSP memory mode. **PSP-1000 is NOT
supported** (32 MB only). PSP-2000 / 3000 / Go / E1000 and PPSSPP all work. A custom
firmware (CFW) or HEN is required to run homebrew.

---

## 使用方法 / Quick Start

### 一、准备 / Prerequisites

**你要准备一台能运行自制程序的 PSP**（PSP-1000 除外，见上方兼容性说明），
以及一台 Windows 电脑用来生成。

| 项目 | 要求 |
|---|---|
| PC 游戏 | **正版 PC 版 Undertale v1.08**（Steam / GOG 均可） |
| 电脑系统 | Windows 10 / 11（64 位） |
| 电脑硬盘 | 空闲 **≥ 500 MB**（中间文件 + 成品约 330 MB） |
| PSP 机型 | **PSP-2000 / 3000 / Go / E1000**（**PSP-1000 不行**） |
| PSP 系统 | 已装 **自制固件（CFW）或 HEN**，建议 **6.60 / 6.61** |
| 记忆棒 | 可用 **≥ 200 MB**，**FAT32** 格式 |
| 其他 | 无需安装 Python，无需任何第三方库 |

找到游戏安装目录——即**包含 `data.win` 的那个文件夹**：

```
Steam 默认位置：
C:\Program Files (x86)\Steam\steamapps\common\Undertale
```

### 二、生成 / Build

1. 从 **Releases** 下载 `undertale_psp_cn_builder.zip`，**完整解压**到一个文件夹
   （不要直接在压缩包里双击运行）

2. 双击 **`UndertalePSP_CN_Builder.exe`**

3. 点「浏览…」，选中包含 `data.win` 的**游戏根目录**

4. 点「一键生成」，等待约 2 分钟

   程序自动依次完成：

   | 步骤 | 说明 |
   |---|---|
   | **1/3 预处理** | 正版 `data.win` → PSP 资源（CLUT4 / CLUT8 / TEXTURES / ATLAS / SOUNDS） |
   | **2/3 汉化** | 校验并应用 `patch/cn_patch.utp`（字库重排 + 文本 + 按键图标） |
   | **3/3 组装** | 复制 `EBOOT.PBP` / `CONFIG.JSN`，输出成品 `UNDERTALE_PSP/` |

5. 把生成的 `UNDERTALE_PSP` 文件夹整个复制到记忆棒的 `PSP/GAME/` 目录下

> 压缩包内附带 **`使用说明.txt`**，包含更详细的图文步骤、常见问题与故障排查。

**生成过程中的时间与空间**（实测）：

| 项目 | 数值 |
|---|---|
| 生成耗时 | 约 **2 分钟**（预处理占绝大部分） |
| 中间文件 `PSPreprocessor/result/` | 约 **160 MB**（生成后可删） |
| 成品 `UNDERTALE_PSP/` | 约 **170 MB** |
| 电脑总占用 | 建议预留 **500 MB** |

### 三、在 PSP 上运行 / Controls

**安装位置**：

```
PSP-2000 / 3000 / Street : ms0:/PSP/GAME/UNDERTALE_PSP/
PSP Go                   : ef0:/PSP/GAME/UNDERTALE_PSP/
```

放进「游戏」菜单后即可启动。**必须整个文件夹一起复制**，不能只拷 `EBOOT.PBP`。

| 按键 | 功能 |
|---|---|
| ○ | 确认 |
| × | 取消 |
| 左摇杆 / 十字键 | 移动 |
| START | 开始游戏 / 确认 |
| START + SELECT | 退出游戏 |

标题画面出现 `[PRESS START]` 时，按 `START` 开始。

> 高级用法（无界面，供自动化 / 批量使用）：
> `UndertalePSP_CN_Builder.exe --cli "<游戏目录完整路径>"`

### For English Users

1. Download `undertale_psp_cn_builder.zip` from **Releases** and extract it fully.
2. Run **`UndertalePSP_CN_Builder.exe`**.
3. Click **Browse…** and select the root folder of your **legal PC v1.08 *Undertale*** copy (the one containing `data.win`).
4. Click **一键生成** and wait ~2 minutes. The tool preprocesses, applies the Chinese patch, and assembles the final `UNDERTALE_PSP/` in one pass.
5. Copy the whole `UNDERTALE_PSP` folder to `PSP/GAME/` on your Memory Stick.

> Headless usage: `UndertalePSP_CN_Builder.exe --cli "<game folder>"`

---

## 修复与改动 / What's Fixed & Changed

- **中文字库重排 / Chinese Font Repacking**：修复多组字库（`Font[1, 2, 4, 8, 9]`）跨 `512px` 纹理页的切分与显示问题。
- **按键图标对齐 / Pixel-Aligned Button Prompts**：在对话主字体 `Font[2]` 中重绘 `7×7` 像素的 `[○]`、`[×]`、`[△]` 图标并修正垂直与水平居中偏移。
- **锐利文字与 1:1 无裁剪对话气泡 / Sharp Text & 1:1 Unclipped Speech Bubbles**（`scripts/eboot_sharp_bubble.py`）：
  保持 `320×240`（`0.5×`）整数视口不变，向 `EBOOT.PBP` 注入 4 KB MIPS 代码洞（`PH[3]`，`0x08a52000`）：
  - 全局非气泡文字（含黄色/彩色 `FONT[2]`）强制使用 `GU_NEAREST`（`0x088e8920 = move $s1, $zero`），彻底消除彩色文字发虚；
  - 战斗/过场气泡（`blcon`）按 `1:1` 比例放大（右边界钳位至 `472px`，离屏幕右边留 `8px`；放大后的底边不超过 `max(原始底边, 138px)`，超出就整体上移，不压默认位置的战斗框，顶边至少留 `4px`）并临时放开 `sceGuScissor(0, 0, 480, 272)`，气泡不再被 `320×240` 视口裁剪；
  - 气泡内文字同步放大并仅在气泡内部启用 `GU_LINEAR`，防止中文 1px 细笔画在非整数放大倍率下断线；
  - 输出 0 字节 `linearfilter.txt` 清空原版纹理线性过滤名单，使战斗按钮与 UI 精灵保持锐利；
  - `hook_snap_x` / `hook_snap_y`（`0x088e41dc` / `0x088e4248`）：在 `angle == 0` 时将最终 PSP 屏幕左上角 `min(sx0, sx1)` / `min(sy0, sy1)` 对齐至整数像素并保持宽高不变（兼容负缩放翻转精灵），彻底修复 `0.5×` 视口下战斗「行动」「物品」按钮缺边与战斗框边角突出问题；
  - **2×2 对称战斗心形（`scripts/heart_2x2.py`）**：将 `ATLAS.BIN` / `TEXTURES.BIN` 中 43 个 `16×16` 战斗心形 `TPAG` 重绘为严格 `2×2` 块对齐的 `8×8` 对称心形，在 `GU_NEAREST` 下既锐利又完全对称不变形。倒置、朝左、朝右的心形（白色怪物灵魂、蓝心、黄心等）按 PC 原图朝向旋转或翻转模板；十字弹、眨眼星等小弹幕按原图轮廓重画。
- **气泡字体点对点缩放 / Bubble Font Pixel-Exact Scaling**：`myfont == 4` 的对话改用 `FONT[1]`（`fnt_main`），
  设 `htextscale = vtextscale = 0.88235`，在 PSP `480×272` 上配合视口实现精确 2:1 点对点缩放（`0.5000×`），
  并微调 `spacing × 1.12`、`vspacing × 1.15`。`myfont == 8`（Sans）/ `9`（Papyrus）保留各自原字体，但同样进入气泡适配流程。
- **宽窄气泡差异化缩放 / Wide & Narrow Bubble Adaptation**：仅初次绘制执行一次（以 `image_xscale == 1` 为标志），
  遍历 5 个气泡对象（`obj_blconsm` / `obj_blconwdflowey` / `obj_blconwideslave` / `OBJ_BLCON` / `obj_tblcon`）匹配当前 writer：
  - **宽气泡** 保持 `1.0×`，不左移不放大，**修复 Flowey 与 Toriel 被气泡挡脸**；
  - **窄气泡** 放大 `1.35×` 防止中文溢出；右尾巴窄气泡左移避开怪物；`y < 250` 时上移 `16px` 避开战斗框；
    `x > 490` 时钳位到 `490` 防止超出 `640px` 房间右边界；
  - 按精灵白底像素边界**精确设置内边距**（`writingx` / `writingy` / `writingxend`），逐精灵定制（详见下方说明）。
- **摇杆映射 / Analog Stick Support**：在 `EBOOT.PBP` 中将 PSP 左摇杆（`Lx`/`Ly`）映射至十字键输入，可直接用摇杆移动。
- **开始与退出键位 / Start & Exit Controls**：主界面补充 `[PRESS START]` 提示并将 `START` 映射为确认；保留 `START + SELECT` 组合键退出并恢复 `QUITTING.` 渐显提示（按住 `SELECT` 时不会误触发 `START` 确认）。
- **一键生成 / One-Click Build**：把「预处理 → 汉化 → 组装」合并为单个流程。选一次游戏目录、点一次按钮，
  直接产出可玩成品；无需单独运行预处理器，也无需安装 Python 或第三方库。
- **全中文工具界面 / Localized UI**：一键生成器界面全中文（含预处理后端），并提供命令行模式。
- **正版差量校验 / Official-Copy Verification**：通过 `UTP1` 块级异或 + LZMA 差量补丁（`cn_patch.utp`）校验正版 `data.win` 的 SHA-256，确保输入为原版文件且输出字节级一致。

### 气泡内边距明细 / Per-Sprite Padding

按精灵编号定制（`wy`/`wx`/`wxe` 分别对应 `writingy`/`writingx+…`/`writingxend−…`）：

| SPRT | 偏移 |
|---|---|
| 38 | `wy=+12`, `wx=+38`, `wxe=-12` |
| 39 | `wy=+12`, `wx=+12`, `wxe=-38` |
| 37 | `wy=+12`, `wx=+34`, `wxe=-10` |
| 36 | `wy=+30`, `wx=+32`, `wxe=-32` |
| 33 | `wy=+10`, `wx=+12`, `wxe=-12` |
| 34 | `wy=+22`, `wx=+12`, `wxe=-12` |
| 31, 32 | `wy=+6`, `wx=+14`, `wxe=-14` |
| 29, 30 | `wy=+10`, `wx=+10`, `wxe=-26` |
| 26, 27, 28, 35 | `wy=+10`, `wx=+26`, `wxe=-10` |

> **实现方式 / How it is implemented**：不新增也不迁移任何区段。利用
> `CODE[3184] gml_Object_obj_base_writer_Draw_0` 的头部跳转钩子（`+0x0000..+0x0008`）
> 与两段死区 **DEAD1**（`+0x15d0..+0x1850`，用 636/640 B）和 **DEAD2**（`+0x226c..+0x242c`，用 444/448 B），
> 并重连受影响的 28 条 `VARI` 链表与 5 条 `FUNC` 链表。
> 最终效果：`data.win` 与 `EBOOT.PBP` **文件大小完全不变**。

气泡补丁的**可读逻辑**见 `scripts/bubble_font.py`，它提供两个幂等函数：

```python
from bubble_font import patch_bubble_font, patch_bubble_eboot

patch_bubble_font(data)   # bytearray，原地改；返回 (P1字节, P2字节, VARI数, FUNC数)
patch_bubble_eboot(eboot) # bytearray，原地改；返回修改的字节数
```

> **关于 EBOOT 那 3 个字节**：PSP 运行器的 `.rodata` 里存着若干脚本名，由 `.text` 中的
> 注册调用建立「名字 → 地址」映射。这些名字会**盖掉** `data.win` 里的同功能脚本，
> 导致补丁不生效。v6 把这三个名字的首字母从 `g` 改成 `x`（`gml_…` → `xml_…`），
> 使注册查表失败，运行器于是回落到 `data.win` 里我们改过的版本：
>
> ```
> 0x13f0b6  gml_Script_scr_blcon_ofs           -> xml_…
> 0x13f0d2  gml_Script_scr_blcon_x             -> xml_…
> 0x14035e  gml_Object_obj_base_writer_Draw_0  -> xml_…
> ```
>
> 其余 213 个 `gml_` 名字保持不变。

---

## 常见问题 / FAQ

**Q：PSP-1000 能玩吗？**
不能。32 MB 内存无法满足本作的 64 MB 模式，会在启动阶段失败，无法通过设置绕过。
请用 PSP-2000 / 3000 / Go / E1000，或 PPSSPP。

**Q：提示「游戏无法启动」/ 错误码 `80020148`？**
多半是以下之一：
- 用的是官方系统，没装自制固件（CFW / HEN）
- 文件夹位置不对（应为 `ms0:/PSP/GAME/UNDERTALE_PSP/EBOOT.PBP`）
- 复制不完整，或记忆棒不是 FAT32

**Q：提示「输入的 data.win 校验不匹配」？**
说明游戏不是 v1.08，或文件被改动过。本补丁只支持正版 PC v1.08。

**Q：生成要多久？占多少空间？**
约 2 分钟；中间文件约 160 MB，成品约 170 MB。生成后 `PSPreprocessor/result/` 可删。

**Q：想批量 / 自动化生成？**
用无界面模式：`UndertalePSP_CN_Builder.exe --cli "<游戏目录>"`。

---

## 仓库结构 / Repository Structure

```text
.
├── generate_psp.py          # 差量补丁应用与打包脚本 / CLI patcher & packager
├── generate_psp_gui.py      # 一键生成器（预处理+汉化+组装）/ One-click builder
├── make_cn_diff.py          # 从原版与汉化成品生成 UTP1 差量补丁 / Diff generator
├── 使用说明.txt              # 面向玩家的详细使用说明 / Player-facing manual
├── LICENSE                  # AGPL-3.0 许可证全文 / AGPL-3.0 license text
├── THIRD_PARTY_NOTICES.md   # 上游 AGPL-3.0 等第三方许可声明
├── scripts/
│   ├── apply_all_patches.py # 字库/图标/EBOOT 重建记录 / Rebuild reference
│   ├── bubble_font.py       # 气泡字体字节码补丁 / Bubble-font bytecode patch
│   ├── cn_text_fixes.py     # 中文 data.win 遗漏英文补译（生成补丁前使用）/ Missing CN strings
│   ├── eboot_sharp_bubble.py # 锐利文字与 1:1 无裁剪气泡 EBOOT 代码洞 / Sharp text & unclipped bubble
│   └── heart_2x2.py          # 2×2 对称战斗心形贴图补丁 / 2x2 symmetrical heart sprites
├── tools/
│   └── extract_bslib.py      # 从官方预处理器提取后端 / Extract backend
└── .github/workflows/
    └── python-checks.yml    # CI：语法检查、ruff 静态检查、资产合规守卫
```

注：`*.exe`、`*.PBP`、`*.utp` 等二进制文件不直接放在源码树中，请从 Releases 获取完整构建包，或使用 `make_cn_diff.py` 自行生成差量补丁。

Note: Binary files (`*.exe`, `*.PBP`, `*.utp`) are excluded from the Git tree and distributed via Releases (or generated locally with `make_cn_diff.py`).

---

## 致谢与引用项目 / Credits & Referenced Projects

本项目基于以下开源项目、移植作品与汉化成果构建，特此感谢：

This project builds upon the following open-source projects, ports, and localization work:

- **Butterscotch** — GameMaker: Studio runner re-implementation (AGPL-3.0, by MrPowerGamerBR)  
  https://github.com/ButterscotchRunner/Butterscotch
- **butterscotch-psp** — PSP port of Butterscotch & local official-copy build workflow (by SandstoneDev)  
  https://github.com/SandstoneDev/butterscotch-psp
- **UNDERTALE PSP Port** — PSP port & `PSPreprocessor` (`Butterscotch Preprocessor.exe`) (by Sérgiodev)  
  https://www.reddit.com/r/PSP/comments/1xa3gcc/undertale_psp_port_by_s%C3%A9rgiodev/

### 汉化 / Chinese Localization

本项目使用的简体中文文本与基础中文字库，来自 **百度 Undertale 吧 · 贴吧汉化组**
（现「好人汉化组」）的汉化成果，以及后续的 PSV / PC 移植版。**衷心感谢以下每一位译者：**

The Simplified Chinese text and base glyphs used by this project come from the
**Undertale Tieba Localization Group** (百度 Undertale 吧 · 贴吧汉化组, now known as
「好人汉化组」) and the later PSV / PC ports. **Our sincere thanks to every contributor below:**

**贴吧汉化组 · PC 版原创翻译（2016/05/01 首发）**

| 分工 | 成员 |
|---|---|
| 组长 / 主力程序 | 好人Ⅲ（DEMO）(@此人没有名字) |
| 初翻 | Selina_616earth、丸鸟、Wiike、稀神梅莉、Yig、Chara小三(@凉壳)、米粒(@Emily爱薄荷)、祈雨(@几近冰封_温柔)、洋酒(@来杯红茶吗)、JH |
| 校对 | 凤凰山芭蕉、米粒、丸鸟、稀神梅莉 |
| 润色 | stargazy(@转转神)—主力、凤凰山芭蕉、好人Ⅲ（DEMO）、reminiscence、Wiike、洋酒 |
| 程序协力 | VShawn、SomVinden |
| 海外协助 | 미리칸 |
| 美工 | Goneking(@wzlsBai)、☆狂乱Z绮罗魂☆、JH |
| 测试 | Ashley、爱吃牛奶的猫、BlackJack、CoCo水君、草薙火铭、郭小胖胖、憨熊、火半们都惊呆了、教授小可爱、☆狂乱Z绮罗魂☆、King、凉壳、MrUrest、Q爪吉蒂、讨厌君、天双、雨矢、小疋猫 |

**PSV / PC 移植与后续维护**

| 分工 | 成员 |
|---|---|
| PSV / PC 版移植、简校、测试 | **依旧W如此** |
| 补充文本翻译 | **百影虱子** |
| 测试 & 支持 | **_小狸飞刀_**（AdventCirno） |
| NoNpDrm 版相关 | 凱kane159 |

> 本项目的简体中文文本经比对确认即为该组译名体系（安黛因、帕派瑞斯、艾菲斯、镁塔顿、
> 杉斯、托丽尔等），标志性台词「你充满了决心」亦为该组译法。
> **游戏文本与字库版权归 Undertale吧_贴吧汉化组（现「好人汉化组」）与原作者 Toby Fox 所有，
> 本项目不主张任何权利。**

**其他 / Others**

- **PPSSPP** — 用于 `480×272` 渲染、字库排版与按键映射测试 (Rendering & input verification)  
  https://www.ppsspp.org/

---

## 许可证 / License

本项目**整体**以 **GNU Affero General Public License v3.0（AGPL-3.0）** 发布，
许可证全文见 [LICENSE](LICENSE)。

选择 AGPL-3.0 而非更宽松的许可，是为了让**整个工具链处于同一许可证之下**：
本仓库的构建脚本（`generate_psp.py`、`generate_psp_gui.py`、`make_cn_diff.py`、
`scripts/apply_all_patches.py`、`tools/extract_bslib.py`）与它们生成的 `EBOOT.PBP`——
后者衍生自 **Butterscotch**（MrPowerGamerBR，AGPL-3.0）——保持一致，避免脚本与
衍生运行器之间出现许可边界争议。

> **重要**：AGPL-3.0 **不授予任何游戏资产权利**。`Butterscotch Preprocessor.exe`
> 来自 Sérgiodev 的 PSP 移植，内含 PyInstaller / Python / Pillow / NumPy / Tcl-Tk
> 等组件，各自沿用原始许可证；游戏文本与字库版权归 **Undertale吧_贴吧汉化组**
> （现「好人汉化组」）与原作者 Toby Fox 所有，详见上方「汉化 / Chinese Localization」。
> 各组件的详细许可信息见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

### 你需要做什么 / What You Must Do

| 场景 | 要求 |
|---|---|
| 自己使用、本地构建 | 无额外义务，AGPL 不限制私人使用 |
| **分发**修改后的脚本或构建包 | 必须以 AGPL-3.0 提供**完整对应源代码**，随附 `LICENSE` 全文，保留全部致谢 |
| 把它做成**在线服务** | AGPL 第 13 条：须向网络用户提供获取源代码的方式 |

**This repository is distributed as a whole under the
[GNU Affero General Public License v3.0](LICENSE).** AGPL-3.0 was chosen so the entire
toolchain — the build scripts **and** the `EBOOT.PBP` they produce (derived from
**Butterscotch**, AGPL-3.0) — sits under one license with no boundary ambiguity.

> **AGPL-3.0 grants no rights to any game asset.** `Butterscotch Preprocessor.exe` comes from
> Sérgiodev's PSP port and bundles PyInstaller / Python / Pillow / NumPy / Tcl-Tk under their
> own licenses; the game text and glyphs belong to the original translation group and Toby Fox.
> See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for per-component details.

If you **distribute** a modified build or package, you must provide the complete corresponding
source under AGPL-3.0, ship the full `LICENSE` text, and keep every attribution. If you turn
this into a **network service**, AGPL section 13 requires offering the source to users.

### 持续集成 / CI

仓库配置了 GitHub Actions（`.github/workflows/python-checks.yml`），在每次 push 与 PR 时：

1. 对所有受版本控制的 `.py` 文件执行 `py_compile` 语法检查（Python 3.10 / 3.12）；
2. 运行 `ruff` 检查真实缺陷类规则（`E9, F63, F7, F82, F401, F811, F841`），不强制纯风格规则；
3. 执行**资产合规守卫**——若 `data.win`、`*.BIN`、`*.PBP`、`*.exe`、`*.utp` 等
   游戏本体文件被提交，CI 直接失败。

Every push and pull request runs `py_compile` on all tracked `.py` files (Python 3.10/3.12),
`ruff` on genuine-defect rules only (`E9, F63, F7, F82, F401, F811, F841`), and a
**compliance guard** that fails the build if any game asset (`data.win`, `*.BIN`, `*.PBP`,
`*.exe`, `*.utp`, …) is committed.
