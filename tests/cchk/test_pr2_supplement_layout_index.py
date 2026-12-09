# -*- coding: utf-8 -*-
"""PR-2 补交（TDCA-HANDOFF-EXEC-L1SI246-CCHKPR2-001 核对）：
A-1 index 子命令、A-2 报告字段名与两栏并置空栏、覆盖诚实计数。"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from tools.cchk.cli import _cmd_index
from tools.cchk.evaluator import evaluate_case
from tools.cchk.loader import load_pack
from tools.cchk.report import build_report

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK = REPO_ROOT / "protocols" / "cchk" / "compliance-core"


def _report():
    meta, rules = load_pack(PACK / "pack.yaml")
    case = yaml.safe_load((PACK / "fixtures" / "CCHK-MOU-001-e4-fail.yaml").read_text(encoding="utf-8"))
    inputs = dict(case["inputs"])
    levels = inputs.get("规则包", None)
    return build_report(meta, meta.get("digest"), evaluate_case(rules, inputs, levels))


def test_report_fields_per_handoff_a2():
    report = _report()
    # 交办令 A-2 三字段名逐字在册
    assert "rule_pack_version" in report
    assert "evidence_digest" in report
    assert "report_sha256" in report and len(report["report_sha256"]) == 64


def test_two_column_layout_institution_state_empty():
    report = _report()
    for row in report["results"]:
        # 制度三态裁定栏：显式留空（None），不混写
        assert "institution_state" in row
        assert row["institution_state"] is None


def test_coverage_honesty_front_page_counts():
    report = _report()
    assert report["coverage"] == f"{len(report['covered_rings'])}/14"
    assert report["uncovered"] == len(report["uncovered_rings"])
    assert report["uncovered"] == 14 - len(report["covered_rings"])


def test_index_subcommand_deterministic_and_sorted():
    import io
    from contextlib import redirect_stdout

    def run_once() -> str:
        buf = io.StringIO()
        with redirect_stdout(buf):
            assert _cmd_index(PACK, None) == 0
        return buf.getvalue()

    out1 = run_once()
    out2 = run_once()
    assert out1 == out2  # 两次全值逐位相同（确定性）
    index = json.loads(out1)
    assert index["rule_count"] == 14
    ids = [r["id"] for r in index["rules"]]
    assert ids == sorted(ids)
    for row in index["rules"]:
        assert set(row["fixtures"]) >= {"pass", "fail"}
        assert row["source"]["doc"] and row["source"]["registry"] and row["source"]["clause"]
