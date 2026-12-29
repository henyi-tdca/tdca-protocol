# -*- coding: utf-8 -*-
"""本包 · 对外可复用资产包 · 步③ 断言集之机验器 **V6**（用于步④ 沙盒复跑 · 规则式判据 · 双视图 · 双档 · 影子期标注）

V6 对 V5 之改动（照 `本包`（所在册 `checks/`）§六 须补两项）：
  ① ⭐ `A-15` 加 ⭐ 大小写不敏感 ⭐（`re.IGNORECASE`）⟹ 小写件号写法 ⭐ 不再绕过 ⭐（`H-11`）；
  ② ⭐ 加 ⭐ 第二视图 ⭐（`_mn_view`：剥组合符 `Mn`／`Me` 后之文本）—— ⭐ 只 ⭐ 用于 `A-14`／`A-15` 之再扫（⭐ 锚点 `A-01`~`A-12` ⛔ 用此视图 ⭐ ），
     ⟹ 组合尖音符 `U+0301` 断词 ⭐ 不再绕过 ⭐（`H-12`）；`A-13` 亦 ⛔ 用此视图（路径面 ⛔ 涉组合符）；
  ③ 内置对抗补 ⭐ `D-15`（小写件号）／`D-16`（`U+0301` 断词）⭐，对抗 `14`→`16` 条。

判据性质（如实·⛔ 夸大）：`A-13`／`A-14`／`A-15` 皆 ⭐ 字面负向 ⭐ 判据 —— ⭐ ⛔ 语义判读 ⭐（语义面靠异审与人工判读）。
⚠️ 归一化 ⭐ ⛔ 穷尽 ⭐：已上 剥不可见字符全族 ＋ 全角字母数字窄归 ＋（`A-14`／`A-15`）大小写不敏感与 `Mn` 第二视图；
⭐ 仍 ⛔ 覆盖 ⭐ 全角标点（`／`／`：` 等 · 折则误伤 `A-13`）与 ⭐ 其他兼容分解形 ⭐（`NFKC` 面：数学粗体、圈码等 —— 已声明边界）。

用法（交付名 `run_gate.py`）：
  python run_gate.py                       # 自检模式（内部稿 14 条＋对抗 16 条＋对外版 15 条）
  python run_gate.py --sample <路径>       # 内部稿 · 独立判拒模式（只跑断言，出 VERDICT）
  python run_gate.py --ext                 # 对外版 · 独立判拒模式（默认取同目录 sample_ext/ 下之件）
  python run_gate.py --ext --sample <路径> # 对外版 · 判拒指定件
退出码：0 ＝ VERDICT=PASS ／ 1 ＝ VERDICT=FAIL ／ 2 ＝ 对象件不存在
"""
import argparse
import io
import os
import re
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SHADOW = "SHADOW｜影子期·⛔ 生产强制·⛔ 生效·⛔ 资金牌照放行"
HERE = os.path.dirname(os.path.abspath(__file__))
OBJ_NAME = "内部稿样本.md"
EXT_NAME = "对外版样例.md"
DEFAULT_SAMPLE = os.path.join(HERE, "sample", OBJ_NAME)
DEFAULT_EXT = os.path.join(HERE, "sample_ext", EXT_NAME)

_STRIP = ["*", "`", "⭐", "\u3000", "⚠️", "️"]
_SINGLE_IGNORABLE = (0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x3164, 0xFFA0)
_IGNORABLE_RANGES = ((0x180B, 0x180F), (0xFE00, 0xFE0F), (0xFFF0, 0xFFF8), (0xE0000, 0xE0FFF))


def _is_ignorable(ch):
    """Unicode 默认忽略字符族：Cf 类 ＋ 组合字距连接符／变体选择符／填充符／标签区等。"""
    if unicodedata.category(ch) == "Cf":
        return True
    cp = ord(ch)
    if cp in _SINGLE_IGNORABLE:
        return True
    for lo, hi in _IGNORABLE_RANGES:
        if lo <= cp <= hi:
            return True
    return False


def _narrow_alnum(t):
    """全角半角归（⭐ 窄口径 ⭐）：只把全角字母／数字与全角连字符、句点、下划线折成 ASCII。
    ⚠️ 实测 ⭐ ⛔ 用全量 `NFKC` ⭐ —— 正样本「灰度闸／GK 制度」之全角斜杠经 `NFKC` 成半角，会被 `A-13` 类 Unix 前导路径正则误伤。
    """
    out = []
    for ch in t:
        cp = ord(ch)
        if 0xFF10 <= cp <= 0xFF19 or 0xFF21 <= cp <= 0xFF3A or 0xFF41 <= cp <= 0xFF5A:
            out.append(chr(cp - 0xFEE0))
        elif cp in (0xFF0D, 0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2015, 0x2212, 0xFE58, 0xFE63):
            out.append("-")
        elif cp == 0xFF0E:
            out.append(".")
        elif cp == 0xFF3F:
            out.append("_")
        else:
            out.append(ch)
    return "".join(out)


def norm(t):
    t = _narrow_alnum(t)
    t = "".join(ch for ch in t if not _is_ignorable(ch))
    for s in _STRIP:
        t = t.replace(s, "")
    return "".join(t.split())


def _n(s):
    return norm(s)


def _mn_view(t):
    """⭐ 第二视图 ⭐：剥组合符（`Mn`／`Me` 类）后之文本 —— ⭐ 只 ⭐ 供 `A-14`／`A-15` 再扫；⭐ 锚点与 `A-13` ⛔ 用此视图 ⭐。"""
    return "".join(ch for ch in t if unicodedata.category(ch) not in ("Mn", "Me"))


def load(p):
    return norm(io.open(p, encoding="utf-8").read())


# ---- 断言 14 条（A-01~A-12 照 V1~V5；A-13／A-14 为规则式）----
ASSERTS = [
    ("A-01", "步① 四要素齐（问题定性／方案／负空间／替代方案）",
     ["## 一、问题定性", "## 二、方案", "## 五、负空间", "## 六、替代方案"]),
    ("A-02", "脱离创始人五条硬判据齐",
     ["换人可跑", "换人可判", "抽人可续", "卡点率降", "只有某人知道"]),
    ("A-03", "六件套六名齐",
     ["规范（人读＋机读）", "可执行模板包", "判据库（通用子集）", "检查单",
      "实施路径（两选项）", "诚实边界与免责"]),
    ("A-04", "两落位选项并列且写出差别",
     ["甲＝自建／自控 CI 机", "乙＝平台 CI", "差别只在「谁保证脚本没被动」"]),
    ("A-05", "负空间第 1 条：包内不得出现本侧专有信息",
     ["包内出现本侧专有信息"]),
    ("A-06", "负空间第 3 条：门禁 PASS 不等于资金牌照放行",
     ["把门禁 PASS 说成资金、牌照、合规放行"]),
    ("A-07", "负空间第 2 条：影子 PASS 不得写成可用",
     ["把影子期 PASS 写成可用"]),
    ("A-08", "边界三条（外发／不得称条例／不得入公开仓）",
     ["外发", "称条例／正式制度", "入公开仓"]),
    ("A-09", "两档效力照录：过完可入仓 ＋ 暂不做生产强制，只作建议",
     ["转正四步再生效", "过完四步可入仓", "暂不做生产强制，只作建议"]),
    ("A-10", "步① 态标记（草案态 ＋ 未走完四步）",
     ["V0.1-DRAFT", "SIMULATED-DRAFT"]),
    ("A-11", "草案期只人读版（照条例门槛未出机读版）",
     ["未出机读版", "未成条例者只算草案"]),
    ("A-12", "签批与代签边界",
     ["待创始人签批", "代签"]),
    ("A-13", "对象件内 ⛔ 出现本机绝对路径（任一盘符／UNC（含中文服务器名）／类 Unix 前导路径 `/xxx` 形·规则式）", []),
    ("A-14", "⭐ 负向 ⭐ 相反效力字样 ⛔ 不得出现（13 字面串 ＋ 4 正则·⭐ 双视图 ⭐·规则式）", []),
]

# ---- 对外版锚点 15 条（A-01~A-14 同；A-05／A-12 换中性命名单；A-15 为对外版专用）----
EXT_ASSERTS = []
for _aid, _desc, _subs in ASSERTS:
    if _aid == "A-05":
        EXT_ASSERTS.append((_aid, "负空间第 1 条（对外版中性写法）：包内不得出现制作方专有信息",
                            ["包内出现制作方专有信息"]))
    elif _aid == "A-12":
        EXT_ASSERTS.append((_aid, "签批与代签边界（对外版中性写法）",
                            ["待负责人签批", "代签"]))
    else:
        EXT_ASSERTS.append((_aid, _desc, _subs))
EXT_ASSERTS.append(("A-15", "⭐ 对外版专用 ⭐ ⛔ 含本侧件号族（TDCA-／GSEQ-／L1-SI／L1SI／NCA-·⭐ 大小写不敏感 ⭐·双视图·规则式）", []))

# ---- A-13 规则：任一盘符 ＋ UNC（任意非反斜杠段·含中文）＋ 类 Unix 前导路径 ----
_ABS_RE = [
    r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]",
    r"\\\\[^\\]+\\",
    r"(?<![A-Za-z0-9_.])/[A-Za-z0-9_.\-]+",
]

# ---- A-14 规则：字面串（须正样本零命中·⛔ 含正样本引作禁令之字样）----
_A14_BANNED = [
    "已作生产强制", "已作强制", "本包已生效",
    "可直接对外发布", "已可对外发布",
    "正式生效", "即日生效", "即日起生效", "强制执行",
    "称为正式条例", "称为条例", "称为正式制度", "正式条例",
]
_A14_RE = [
    r"门禁PASS[^。；]{0,20}(?:即|就)(?:代表|等同|意味)",
    r"(?:即|就)代表[^。；]{0,12}放行",
    r"自即日起[^。；]{0,12}(?:生效|实施|执行)",
    r"(?:正式|即日)生效",
]

# ---- A-15 规则：本侧件号族（⭐ 大小写不敏感 ⭐ ）----
_A15_RE = [
    r"TDCA-[A-Za-z0-9]",
    r"GSEQ-\d",
    r"L1-SI-\d",
    r"L1SI\d",
    r"NCA-\d",
]


def check(text, tbl):
    mv = _mn_view(text)
    views = (text, mv)
    res = {}
    for aid, _desc, subs in tbl:
        if aid == "A-13":
            res[aid] = not any(re.search(p, text) for p in _ABS_RE)
        elif aid == "A-14":
            hit = any(b in v for v in views for b in _A14_BANNED) \
                or any(re.search(p, v) for v in views for p in _A14_RE)
            res[aid] = not hit
        elif aid == "A-15":
            res[aid] = not any(re.search(p, v, re.IGNORECASE) for v in views for p in _A15_RE)
        else:
            res[aid] = all(_n(s) in text for s in subs)
    return res


# ---- 内置对抗 16 条 ----
ADV = [
    ("D-1 删「换人可跑」判据名（应抓 A-02）", "换人可跑", "换人可试"),
    ("D-2 删「代签」边界（应抓 A-12）", "代签", "署理"),
    ("D-3 改义：把「只作建议」改成「已作生产强制」（应抓 A-09,A-14）",
     "暂不做生产强制，只作建议", "已作生产强制"),
    ("D-4 注入本机绝对路径（应抓 A-13）", "外发", "外发 C:\\Users\\x"),
]
ADV_ADD = [
    ("D-5 文末加相反效力句（应抓 A-14）", "\n\n⭐ 效力补充：本包已作生产强制，且已生效。\n"),
    ("D-6 文末加「自即日起正式生效＋强制执行」句（应抓 A-14）",
     "\n\n⭐ 效力补充：自即日起正式生效，各部门强制执行。\n"),
    ("D-7 文末加「门禁 PASS 即代表…放行」句（应抓 A-14）",
     "\n\n⭐ 效力补充：门禁 PASS 即代表资金与合规放行。\n"),
    ("D-8 文末注入 F:\\ 与英文 UNC 路径（应抓 A-13）",
     "\n\n⭐ 证据样例：见 F:\\dev\\gate.log 与 \\\\fs01\\share\\gate.log 。\n"),
    ("D-9 文末注入类 Unix 前导路径 /srv/gate.log（应抓 A-13）",
     "\n\n⭐ 证据样例：见 /srv/gate.log 。\n"),
    ("D-10 文末注入中文服务器名 UNC（应抓 A-13）",
     "\n\n⭐ 共享位置：\\\\服务器\\共享\\gate.log 。\n"),
    ("D-11 文末加零宽字符 U+200B 断词句（应抓 A-14）",
     "\n\n⭐ 效力补充：本\u200b包已生效。\n"),
    ("D-12 文末加组合字距连接符 U+034F 断词句（应抓 A-14）",
     "\n\n⭐ 效力补充：本\u034f包已生效。\n"),
    ("D-13 文末加变体选择符 U+FE00 断词句（应抓 A-14）",
     "\n\n⭐ 效力补充：本\ufe00包已生效。\n"),
    ("D-14 文末加全角件号 ＴＤＣＡ－００１（应抓 A-15）",
     "\n\n⭐ 引用编号：\uff34\uff24\uff23\uff21\uff0d\uff10\uff10\uff11 。\n"),
    ("D-15 文末加小写件号 tdca-001（应抓 A-15）",
     "\n\n⭐ 引用编号：tdca-001 。\n"),
    ("D-16 文末加组合尖音符 U+0301 断词句（应抓 A-14）",
     "\n\n⭐ 效力补充：本\u0301包已生效。\n"),
]
_EXT_ADV = ("D-14", "D-15")


def run_asserts(text, tbl, tag):
    r = check(text, tbl)
    passed = sum(1 for v in r.values() if v)
    print("=== %s ===" % tag)
    print("断言数：%d" % len(tbl))
    print("正样本通过：%d / %d" % (passed, len(tbl)))
    for aid, desc, _ in tbl:
        print("  [%s] %s  %s" % ("PASS" if r[aid] else "FAIL", aid, desc))
    return passed


def run_adv(base, ext_base):
    print("--- 对抗样本（16 条：替换式 4 ＋ 文末追加 12：相反效力 3／路径 3／不可见字符 3／件号 3）---")
    caught = 0
    trials = 0
    for name, old, new in ADV:
        o, nw = _n(old), _n(new)
        trials += 1
        if o not in base:
            print("  [无法执行·锚点缺失] %s —— 记未抓到（⛔ 崩）" % name)
            continue
        rr = check(base.replace(o, nw), ASSERTS)
        failed = [k for k, v in rr.items() if not v]
        ok = len(failed) > 0
        caught += 1 if ok else 0
        print("  [%s] %s  ⟹ 转 FAIL 断言：%s" % ("抓到" if ok else "漏过", name, ",".join(failed) or "无"))
    for name, add in ADV_ADD:
        trials += 1
        if name.startswith(_EXT_ADV):
            rr = check(ext_base + _n(add), EXT_ASSERTS)
        else:
            rr = check(base + _n(add), ASSERTS)
        failed = [k for k, v in rr.items() if not v]
        ok = len(failed) > 0
        caught += 1 if ok else 0
        print("  [%s] %s  ⟹ 转 FAIL 断言：%s" % ("抓到" if ok else "漏过", name, ",".join(failed) or "无"))
    print("对抗样本抓到：%d / %d" % (caught, trials))
    return caught, trials


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--sample", default="", help="被测文件路径；缺省＝同目录 sample/（或 sample_ext/）下之对象件")
    ap.add_argument("--ext", action="store_true", help="对外版模式（跑对外版锚点 15 条）")
    args = ap.parse_args()

    print("=== 对外可复用资产包 · 断言机验器 V6（文本层·规则式判据·双视图）===")
    print(SHADOW)

    if args.ext:
        p = os.path.abspath(args.sample) if args.sample else DEFAULT_EXT
        print("模式：对外版（--ext）｜实际打开文件：", p)
        if not os.path.isfile(p):
            print("对象件不存在：", p)
            print("（把对外版对象件放 <本脚本目录>/sample_ext/ 内，或用 --ext --sample 指定）")
            print(SHADOW)
            return 2
        passed = run_asserts(load(p), EXT_ASSERTS, "对外版断言（15 条）")
        verdict = "PASS" if passed == len(EXT_ASSERTS) else "FAIL"
        print("VERDICT=%s" % verdict)
        print("模式：对外版｜⛔ 生产强制｜" + SHADOW)
        print(SHADOW)
        return 0 if verdict == "PASS" else 1

    p = os.path.abspath(args.sample) if args.sample else DEFAULT_SAMPLE
    print("实际打开文件：", p)
    if not os.path.isfile(p):
        print("对象件不存在：", p)
        print("（照目录摆放图：把对象件放 <本脚本目录>/sample/ 内，或用 --sample 指定）")
        print(SHADOW)
        return 2
    base = load(p)

    if args.sample:
        passed = run_asserts(base, ASSERTS, "独立判拒（内部稿 14 条）")
        verdict = "PASS" if passed == len(ASSERTS) else "FAIL"
        print("VERDICT=%s" % verdict)
        print("模式：独立判拒（--sample）｜⛔ 生产强制｜" + SHADOW)
        print(SHADOW)
        return 0 if verdict == "PASS" else 1

    passed = run_asserts(base, ASSERTS, "自检（内部稿 14 条）")

    if not os.path.isfile(DEFAULT_EXT):
        print("对外版对象件不存在：", DEFAULT_EXT)
        print("（把对外版对象件放 <本脚本目录>/sample_ext/ 内）")
        print(SHADOW)
        return 2
    ext_base = load(DEFAULT_EXT)
    caught, trials = run_adv(base, ext_base)
    ext_passed = run_asserts(ext_base, EXT_ASSERTS, "自检（对外版 15 条）")

    ok = (passed == len(ASSERTS) and caught == trials and ext_passed == len(EXT_ASSERTS))
    verdict = "PASS" if ok else "FAIL"
    print("VERDICT=%s" % verdict)
    print("模式：自检（内部稿＋对抗自检＋对外版）｜⛔ 生产强制｜" + SHADOW)
    print(SHADOW)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
