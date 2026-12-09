# -*- coding: utf-8 -*-
"""负空间八项机检报数器（PR-4，承 TDCA-AMEND-L1SI246-CCHK-001-AMEND-1 §三）。

性质：机械报数器——只作机械推导，⛔重写判据；八项断言各引在册件号：
  NS-1 行＝条款级            ← S-1 ＋ G-1~G-3（TDCA-DESIGN-L1SI228-NEGSPACE-001）
  NS-2 每行四段齐            ← S-2（条件/处置/依据/归属；缺段即报）
  NS-3 五类分区              ← S-3 ＋ MASTER-028 §一（混排即报）
  NS-4 十五格状态表          ← S-4 ＋ D-4（空格须显式登记「暂无适用条款＋理由＋依据」，⛔以空充无）
  NS-5 归人档单列            ← S-5 ＋ D-2（owner=human ⛔入三处置统计）
  NS-6 依据可点              ← S-6 ＋ D-1（clause_ref 三段齐：件号＋册＋条款位，缺者拒收）
  NS-7 人读机读同源          ← S-7（人读页行数 ═ 机读条目数）
  NS-8 三操作符语义          ← NSFLSRC-001（5/5 已核；引在册 ⛔自定）

输入：负空间表 YAML（schema 照 NEGTABLE-001 §四，字段直取 S-2/S-3 与 N-6 模型，⛔新设字段体系）。
输出：逐项二值（pass/fail）＋明细；CLI exit 0/1（挂 CI 闸，红阻断）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

FIVE_CLASSES = ("法律", "公序良俗", "情绪", "信仰", "技术")
OPERATORS = ("⊗", "⊘", "⊙")  # 禁止／限制／观察（NSFLSRC-001 在册语义，⛔自定）
GRID_EXPECTED = 15           # 五类 × 三操作符（S-4）

ASSERTIONS = [
    ("NS-1", "行＝条款级", "S-1＋G-1~G-3（TDCA-DESIGN-L1SI228-NEGSPACE-001，designs/ 在册）"),
    ("NS-2", "每行四段齐（条件/处置/依据/归属）", "S-2（同件）"),
    ("NS-3", "五类分区", "S-3＋MASTER-028 §一"),
    ("NS-4", "十五格状态表（空格显式登记）", "S-4＋D-4（NEGTABLE-001）"),
    ("NS-5", "归人档单列", "S-5＋D-2（NEGTABLE-001）"),
    ("NS-6", "依据可点（clause_ref 三段齐）", "S-6＋D-1（NEGTABLE-001）"),
    ("NS-7", "人读与机读同源", "S-7（行数 ═ 条目数）"),
    ("NS-8", "三操作符语义（⊗禁止/⊘限制/⊙观察）", "NSFLSRC-001（checks/ 在册，5/5 已核）"),
]


def compute_metrics(table: dict) -> dict:
    """机械推导指标集（⛔判据重写：一切阈值与枚举均来自在册件，见各断言 basis）。"""
    rows = list(table.get("rows") or [])
    cells = list((table.get("grid") or {}).get("cells") or [])

    def seg(row) -> list:
        ref = row.get("clause_ref") or {}
        return [row.get("condition"), row.get("disposal"), ref, row.get("owner")]

    def ref_parseable(row) -> bool:
        ref = row.get("clause_ref")
        return isinstance(ref, dict) and all(str(ref.get(k) or "").strip() for k in ("doc", "registry", "clause"))

    empty_cells = [c for c in cells if not c.get("clauses") and c.get("status") != "has_clauses"]
    registered = [c for c in empty_cells
                  if str(c.get("status") or "") == "empty_registered"
                  and str(c.get("reason") or "").strip() and str(c.get("basis") or "").strip()]

    machine_rows = [r for r in rows if str(r.get("owner")) == "machine"]
    human_rows = [r for r in rows if str(r.get("owner")) == "human"]
    return {
        "rows_total": len(rows),
        "rows_with_ref": sum(1 for r in rows if isinstance(r.get("clause_ref"), dict) and any(
            str(v or "").strip() for v in (r.get("clause_ref") or {}).values())),
        "rows_four_segment": sum(1 for r in rows if all(s is not None and str(s).strip() if not isinstance(s, dict) else any(
            str(v or "").strip() for v in s.values()) for s in seg(r))),
        "rows_class_valid": sum(1 for r in rows if str(r.get("class") or "") in FIVE_CLASSES),
        "rows_ref_parseable": sum(1 for r in rows if ref_parseable(r)),
        "machine_rows": len(machine_rows),
        "machine_rows_operator_valid": sum(1 for r in machine_rows if str(r.get("disposal") or "") in OPERATORS),
        "human_rows": len(human_rows),
        "human_rows_in_disposal": sum(1 for r in human_rows if str(r.get("disposal") or "") in OPERATORS),
        "grid_cells": len(cells),
        "grid_empty_total": len(empty_cells),
        "grid_empty_registered": len(registered),
        "human_page_rows": int(table.get("human_page_rows") or -1),
        "machine_item_count": int(table.get("machine_item_count") or -1),
    }


def evaluate_table(table: dict) -> list[dict]:
    """八项断言逐项二值（pass/fail）＋明细。只引用 compute_metrics 之机械指标。"""
    m = compute_metrics(table)

    def same(a, b):
        return m[a] == m[b]

    checks = [
        ("NS-1", same("rows_total", "rows_with_ref"),
         f"有依据行 {m['rows_with_ref']}/{m['rows_total']}"),
        ("NS-2", same("rows_total", "rows_four_segment"),
         f"四段齐行 {m['rows_four_segment']}/{m['rows_total']}"),
        ("NS-3", same("rows_total", "rows_class_valid"),
         f"五类合法行 {m['rows_class_valid']}/{m['rows_total']}"),
        ("NS-4", m["grid_cells"] == GRID_EXPECTED and same("grid_empty_total", "grid_empty_registered"),
         f"格数 {m['grid_cells']}/{GRID_EXPECTED}；空格显式登记 {m['grid_empty_registered']}/{m['grid_empty_total']}"),
        ("NS-5", m["human_rows_in_disposal"] == 0,
         f"归人行误入三处置统计 {m['human_rows_in_disposal']}（归人档 {m['human_rows']} 行）"),
        ("NS-6", same("rows_total", "rows_ref_parseable"),
         f"clause_ref 三段齐 {m['rows_ref_parseable']}/{m['rows_total']}"),
        ("NS-7", same("human_page_rows", "machine_item_count"),
         f"人读 {m['human_page_rows']} 行 ═ 机读 {m['machine_item_count']} 条目"),
        ("NS-8", same("machine_rows", "machine_rows_operator_valid"),
         f"机判行操作符合法 {m['machine_rows_operator_valid']}/{m['machine_rows']}"),
    ]
    basis = {a[0]: a[2] for a in ASSERTIONS}
    name = {a[0]: a[1] for a in ASSERTIONS}
    return [{"id": cid, "name": name[cid], "basis": basis[cid],
             "verdict": "pass" if ok else "fail", "detail": detail}
            for cid, ok, detail in checks]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="neg_report")
    ap.add_argument("--table", type=Path, required=True, help="负空间表 YAML 路径")
    ap.add_argument("--out", type=Path, default=None, help="JSON 结果输出路径")
    args = ap.parse_args(argv)
    raw = yaml.safe_load(Path(args.table).read_text(encoding="utf-8")) or {}
    table = raw.get("neg_table", raw)  # 兼容裸表与带 neg_table 顶层键两种形态
    results = evaluate_table(table)
    payload = {"table": str(args.table), "assertion_count": len(results),
               "fail_count": sum(1 for r in results if r["verdict"] == "fail"),
               "nature": "机械报数（⛔判据重写；各断言 basis 为在册件号）",
               "results": results}
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    print(text)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"saved: {out}", file=sys.stderr)
    return 0 if payload["fail_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
