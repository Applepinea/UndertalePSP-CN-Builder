# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Applepinea
#
# This file is part of the Undertale PSP Simplified Chinese builder,
# distributed under the GNU Affero General Public License v3.0 or later.
# See the LICENSE file at the repository root for the full text.
"""v0.3.3 中文 data.win 文本补全。

汉化版 data.win 里还剩一些玩家能看到的英文（命名界面对 MERCY/BLOOKY 等名字的回应、
存档点区域名、Papyrus 约会图表、几位 NPC 的对话、手柄设置项等），状态界面的名字也丢了
PC 版的引号。本脚本按 STRG 序号逐条替换这些字符串。

* 每条先核对原字符串的 sha256 前 16 位，不符就报错退出，不会改错版本的 data.win；
* 新文本放得下就原地写入，放不下就追加到 STRG 末尾并整体平移后面的 TXTR/AUDO 指针
  （平移量按 128 字节对齐，PNG 与音频数据本身不变）；
* 中文按汉化版惯例在每个非 ASCII 字符后加一个空格（``_sp``）。
* 所有新字都已确认在 fnt_main 字库里。

这里只存序号、校验值和新译文，不含游戏原文。

用法::

    python scripts/cn_text_fixes.py 中文data.win 输出data.win
"""

import hashlib
import struct
import sys

CN = "cn"    # 新译文，写入前按汉化版惯例加空格
RAW = "raw"  # 原样写入

# STRG 序号 -> (当前字符串 sha256 前 16 位, 类型, 新文本)
FIXES = {
    3265: ("028534dff38ac0b9", CN, '...........#(他们无力#阻止你。)'),
    3269: ("0b37ac6d39ad2a66", CN, '这名字是不是#有点太直白了...？'),
    17220: ("3040ad6cd40ba9ad", CN, '随时都会来！&    /%%'),
    17222: ("8f6476dd6347a35c", CN, '随时...都会...&....来！/%%'),
    17226: ("78f32e3c40cadc97", CN, '..........&...(咳咳)/%%'),
    31658: ("601dde3533e2d3cf", CN, '雪镇'),
    31660: ("6b53bc225e0aae1d", CN, '瀑布'),
    31662: ("d32e076abbf4acd8", CN, '热域'),
    31664: ("419fb3b818e6e106", CN, '城堡'),
    31666: ("bfcf3bbd1af339b0", CN, '真实验室'),
    31668: ("7d249ed4eb75246b", CN, '美景'),
    31681: ("ca163ab4d5f52a17", CN, '摇杆灵敏度：'),
    31683: ("55faaeff460fd75c", CN, '摇杆灵敏度的灵敏度：'),
    31685: ("144238f3ff3a3622", CN, '方向输入：'),
    31687: ("db2cb3fe28e2c54f", CN, '普通'),
    31689: ("0447a35557e2084f", CN, '仅摇杆'),
    31691: ("09cc34432d1fcfcc", CN, '仅方向键'),
    31695: ("3b067bbe40021d56", CN, '已重置...'),
    31444: ("9b17d41998b5b110", RAW, '"\\[C]"'),
    32553: ("465b65d841008347", CN, ' (原来是这样#的感觉啊。)'),
    47861: ("f24844bfe9ea54e9", CN, '约会能量'),
    47862: ("02ed0923abedda4d", CN, '友谊'),
    50306: ("6d6ec000142a4cbc", CN, '* 在某处^1，一块蛋派&  最害怕的事成真了。/%%'),
    50307: ("e59ecc769cf243c5", CN, '* 另一条时间线上的&  一块蛋派。/%%'),
    50340: ("27f15116a240f786", CN, '* (你听到一个&  微弱的声音。)/'),
    50341: ("a14cf9ba705082ff", CN, '* 你怎么回事啊！/%%'),
    50408: ("d7555c729fb6be41", CN, '* 那边那个骷髅刚刚&  告诉我怎么躲开&  “橙色攻击”。/'),
    50409: ("6528782b1a6b6d32", CN, '* 他怎么说来着...？&* 好像是.../'),
    50410: ("bbf0585c016cd0ba", CN, '* “红绿灯上&  有三盏灯。”/'),
    50411: ("749989a9df1e59d4", CN, '* “第三盏灯^1，绿色的&  那盏^1，意思是走。”/'),
    50412: ("8fd81a6d43947e55", CN, '* “第一盏灯^1，红色的&  那盏^1，意思是停。”/'),
    50413: ("2455c0370537337c", CN, '* “第二盏灯^1，黄色的&  那盏^1，意思是让行。”/'),
    50414: ("e7928619bfd80ad0", CN, '* “想躲开橙色攻击^1，&  你就必须在移动。”/'),
    50415: ("55a577a27e9be8e7", CN, '* “所以^1，你就&  这么想...”/'),
    50416: ("fb21a9f36ff192f8", CN, '* “红灯和黄灯合在一起&  就是橙色。”/'),
    50417: ("45d6a327aa37b5f2", CN, '* “然后你就遵守剩下的&  绿灯的规则^1，&  也就是走。”/'),
    50418: ("1aa506725a58b1e4", CN, '* “简单吧^1，嗯？”/'),
    50419: ("bcce3f448b268471", CN, '* “想象一个又红又黄^1，&  其实却是绿灯的&  红绿灯就行。”/'),
    50420: ("a72dd72b51c504d2", CN, '* 嗯.../'),
    50421: ("5a2dbd55b5a1a88b", CN, '* 然后他就开始讲&  格子花纹攻击了.../%%'),
    50443: ("85d08abe11a685dc", CN, '* 我们正要第一次&  去雪镇看看。/'),
    50444: ("5e929395a0715d31", CN, '* 你刚从那边过来^1，&  对吧？/'),
    50445: ("ff899d62dada0e1a", CN, '* 那里怎么样...？/%%'),
    50446: ("9786fb86310b1707", CN, '* 你应该回雪镇去。/%%'),
    50462: ("9f558c3694d438eb", CN, '* 嘿^1，我以前没在&  这附近见过你。/'),
    50463: ("45e1abb8d1894cb4", CN, '* 认识新朋友^1，&  感觉很好吧？/%%'),
    50464: ("f2f3f22f42eb204d", CN, '* 我..^1.&* 我不认识你。/%%'),
    51017: ("8ec55d14e7390cb5", CN, '* 时尚^1！围巾^1！&* 多穿几层！^1！&* 胡萝卜！！！/%%'),
    51018: ("540bf033cbe8079a", CN, '* 这家伙的蠢爱好&  会害他融化的。/%%'),
    51019: ("610b2aa21791e464", CN, '* 嘿^1，小不点^1！&* 你看着就是&  经常挨揍的样子！/'),
    51020: ("3bd97fd05b62f638", CN, '* 不如去图书馆&  看看我写的&  打架新书？/'),
    51021: ("bace2b881fb100ce", CN, '* 前提是..^1.&* 你得够狠^1，&  狠到爱读书才行！/'),
    51022: ("eb859ef1e25dbbf9", CN, '* 吼！！/%%'),
    31482: ("98c050dc60bd9c4a", CN, '[按任意键]'),
    32900: ("247a45c3415e9336", CN, '无信息'),
    32902: ("4e66a588a253f072", CN, '活跃度 A'),
    32904: ("4b5ef3318a3ef120", CN, '活跃度 B'),
    32906: ("b1e0e28476b87433", CN, '活跃度 C'),
    32963: ("6b22df38aae231fa", CN, '[左]'),
    32964: ("a0b9e84526d0be31", CN, '[右]'),
    32965: ("39712ba8382df103", CN, '正在安装奖杯'),
    32969: ("53d4f1ae694b8d38", CN, '(仅此一次。)'),
}


def _sp(s):
    return "".join(ch + " " if ord(ch) > 127 else ch for ch in s)


def _chunks(d):
    assert d[:4] == b"FORM", "不是 GameMaker data.win"
    out, p = {}, 8
    while p + 8 <= len(d):
        tag = d[p:p + 4].decode("ascii", "replace")
        size = struct.unpack_from("<I", d, p + 4)[0]
        out[tag] = (p + 8, size)
        p += 8 + size
    return out


def apply_text_fixes(data: bytes) -> bytes:
    """返回打过补全的新 data.win；已打过则原样返回。"""
    d = bytearray(data)
    ch = _chunks(d)
    soff, ssz = ch["STRG"]
    n = struct.unpack_from("<I", d, soff)[0]
    plist = soff + 4
    ptrs = list(struct.unpack_from(f"<{n}I", d, plist))

    def cur(i):
        q = ptrs[i]
        ln = struct.unpack_from("<I", d, q)[0]
        return bytes(d[q + 4:q + 4 + ln])

    new = {}
    for i, (h, kind, text) in FIXES.items():
        want = (_sp(text) if kind == CN else text).encode("utf-8")
        have = cur(i)
        if have == want:
            continue
        if hashlib.sha256(have).hexdigest()[:16] != h:
            raise SystemExit(f"STRG #{i} 内容和预期不符，data.win 版本不对：{have[:60]!r}")
        new[i] = want
    if not new:
        return bytes(d)

    end = soff + ssz
    append = bytearray()
    reloc = {}
    for i, b in sorted(new.items()):
        p = ptrs[i]
        oldlen = struct.unpack_from("<I", d, p)[0]
        if len(b) <= oldlen:
            struct.pack_into("<I", d, p, len(b))
            d[p + 4:p + 5 + oldlen] = b + b"\0" * (oldlen + 1 - len(b))
        else:
            while (end + len(append)) % 4:
                append.append(0)
            reloc[i] = end + len(append)
            append += struct.pack("<I", len(b)) + b + b"\0"
    if append:
        append += b"\0" * ((-len(append)) % 128)
        shift = len(append)
        for tag in ("TXTR", "AUDO"):
            off, _ = ch[tag]
            assert off > end, f"{tag} 应在 STRG 之后"
            m = struct.unpack_from("<I", d, off)[0]
            for k, p in enumerate(struct.unpack_from(f"<{m}I", d, off + 4)):
                if tag == "TXTR":
                    png = struct.unpack_from("<I", d, p + 4)[0]
                    struct.pack_into("<I", d, p + 4, png + shift)
                struct.pack_into("<I", d, off + 4 + 4 * k, p + shift)
        for i, p in reloc.items():
            struct.pack_into("<I", d, plist + 4 * i, p)
        d[end:end] = append
        struct.pack_into("<I", d, soff - 4, ssz + shift)
        struct.pack_into("<I", d, 4, len(d) - 8)
    return bytes(d)


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[1], "rb") as f:
        data = f.read()
    out = apply_text_fixes(data)
    with open(argv[2], "wb") as f:
        f.write(out)
    print(f"[text-fixes] {len(FIXES)} 条，输出 {len(out)} 字节")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
