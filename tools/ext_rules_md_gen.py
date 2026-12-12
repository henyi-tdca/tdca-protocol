# -*- coding: utf-8 -*-
# SPDX-License-Identifier: TDCA-Internal
"""PIPELINE-004 段D：ext-rules 机读 yaml → 人读 md 生成器（产出链闭合）。

口径（TDCA-HANDOFF-EXEC-L1SI251-PIPELINE-004 §段D）：
  - 只由机读件（docs/ext-rules/*.yaml）生成人读件（同名族 *.md），⛔ 手改人读件；
  - 生成可复算：同一 yaml 输入必得同一 md 字节（utf-8，\\n）；
  - ⛔ 改既有件正文语义——模板只搬运 yaml 字段（题名／发布机构／文号／日期／来源／原文全文）；
  - 停手 S-5：复算与在库人读件不一致 ⟹ 本脚本只报告差异（check 模式退出码 1），
    ⛔ 强行覆盖；确属需再生成时由人显式加 --write 并另行留痕。

用法：
  python tools/ext_rules_md_gen.py            # check：逐件比对，PASS/FAIL 打印，退出码 0/1
  python tools/ext_rules_md_gen.py --write    # 再生成落盘（仅当有意重建产出链时）
  python tools/ext_rules_md_gen.py --root <仓根>  # 指定仓根（CI 用）
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# 七件法条机读↔人读对（yaml -> md）。md 文件名不恒等于题名（带「（删除权）」等括注），
# 故配对表入册于此；脚本自检：md 的 H1 必须逐字等于 yaml 题名（防配对漂移）。
PAIRS = {
    "中华人民共和国个人信息保护法第四十七条.yaml":
        "中华人民共和国个人信息保护法第四十七条（删除权）.md",
    "中华人民共和国仲裁法第二十七、二十八条.yaml":
        "中华人民共和国仲裁法（2025修订）第二十七、二十八条（附旧法对应条）.md",
    "中华人民共和国民法典第四百九十六条.yaml":
        "中华人民共和国民法典第四百九十六条（格式条款）.md",
    "中华人民共和国涉外民事关系法律适用法第三、四十一条.yaml":
        "中华人民共和国涉外民事关系法律适用法第三、四十一条.md",
    "中华人民共和国电子签名法第十三、十四条.yaml":
        "中华人民共和国电子签名法（2019修正）第十三、十四条.md",
    "保障中小企业款项支付条例第九条.yaml":
        "保障中小企业款项支付条例（2025修订）第九条（付款期限）.md",
    "最高人民法院关于适用民法典合同编通则若干问题的解释第十条.yaml":
        "最高人民法院关于适用《中华人民共和国民法典》合同编通则若干问题的解释第十条（格式条款提示说明义务）.md",
}

FIELDS = ("发布机构", "文号或案号", "发布日期", "生效日期", "来源URL")

# yaml 机读键 -> md 人读标签（在册七件之既有标签口径，⛔ 改）
LABELS = {"发布机构": "发布机关", "文号或案号": "文号", "来源URL": "来源"}


def render(doc: dict) -> str:
    """yaml 机读件 → 人读 md 文本（唯一生成路径，可复算）。"""
    title = (doc.get("题名") or "").strip()
    lines = [f"# {title}", ""]
    for key in FIELDS:
        value = (doc.get(key) or "").strip()
        lines.append(f"**{LABELS.get(key, key)}**：{value}")
    body = (doc.get("原文全文") or "").rstrip("\n")
    lines += ["", "---", "", body, ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--write", action="store_true", help="再生成落盘（默认 check）")
    args = ap.parse_args()
    base = Path(args.root) / "docs" / "ext-rules"

    import yaml  # 延迟导入：check 机读件可解析性亦在断言面内

    fails = []
    passes = 0
    for yname, mname in sorted(PAIRS.items()):
        ypath = base / yname
        mpath = base / mname
        if not ypath.is_file():
            fails.append(f"MISSING_YAML {yname}")
            continue
        if not mpath.is_file():
            fails.append(f"MISSING_MD {mname}")
            continue
        doc = yaml.safe_load(ypath.read_text(encoding="utf-8"))
        expected = render(doc)
        actual = mpath.read_text(encoding="utf-8")
        h1 = actual.splitlines()[0].lstrip("# ").strip() if actual else ""
        if h1 != (doc.get("题名") or "").strip():
            fails.append(f"H1_MISMATCH {mname}: md「{h1}」≠ yaml 题名")
            continue
        if actual == expected:
            passes += 1
            print(f"PASS {mname}")
        else:
            fails.append(f"DIFF {mname}（yaml 重生成与在库件不一致——"
                         f"按 S-5 只报差异，⛔ 本脚本不覆盖）")
            print(f"FAIL {mname}")
            if args.write:
                mpath.write_text(expected, encoding="utf-8", newline="\n")
                print(f"  REWRITTEN {mname}")

    print(f"\n合计：PASS {passes}／{len(PAIRS)}；FAIL {len(fails)}")
    for f_ in fails:
        print(" -", f_)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
