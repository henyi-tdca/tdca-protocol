# -*- coding: utf-8 -*-
"""PR-2 硬门槛：确定性——同案两次 report_sha256 相同（附条 2）。"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from tools.cchk.evaluator import evaluate_case
from tools.cchk.loader import load_pack
from tools.cchk.report import build_report

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK = REPO_ROOT / "protocols" / "cchk" / "compliance-core"


def _run(case_path: Path) -> str:
    meta, rules = load_pack(PACK / "pack.yaml")
    inputs = yaml.safe_load(case_path.read_text(encoding="utf-8"))["inputs"]
    levels = inputs.get("规则包", None)  # 包级检查：输入保留，levels 另传
    report = build_report(meta, meta.get("digest"), evaluate_case(rules, inputs, levels))
    return report["report_sha256"]


def test_determinism_same_case_twice():
    case = PACK / "fixtures" / "CCHK-CON-003-pass.yaml"
    r1 = _run(case)
    r2 = _run(case)
    assert r1 == r2 and len(r1) == 64


def test_all_sample_fixtures_match_expected_state():
    meta, rules = load_pack(PACK / "pack.yaml")
    for fx in sorted((PACK / "fixtures").glob("*.yaml")):
        data = yaml.safe_load(fx.read_text(encoding="utf-8"))
        inputs = dict(data["inputs"])
        levels = inputs.get("规则包", None)  # 包级检查：输入保留（trigger 引用「规则包」字段），levels 另传
        import re
        rid = re.match(r"(CCHK-(?:MOU|SELF|NS|CON)-\d{3})", fx.name).group(1)
        evs = {ev.rule.id: ev for ev in evaluate_case(rules, inputs, levels)}
        state = evs[rid].state.value
        assert state == data["expected"], f"{fx.name}: 期望 {data['expected']} 实得 {state}"


def test_report_coverage_honesty():
    """未覆盖 6 环强制单列（发现/相遇/握手/验收/履约准备/争议裁决），⛔ 以未覆盖充通过。"""
    meta, rules = load_pack(PACK / "pack.yaml")
    inputs = yaml.safe_load((PACK / "fixtures" / "CCHK-CON-003-pass.yaml").read_text(encoding="utf-8"))["inputs"]
    report = build_report(meta, None, evaluate_case(rules, inputs))
    assert report["coverage"] == "2/14"
    assert report["uncovered_rings"] == ["授权配置", "注册缔约", "发现", "相遇", "握手", "交付",
                                          "验收", "履约准备", "履约", "结算分配", "信用及遗产管理", "争议裁决"]
    assert report["pack_status"] == "frozen-effective"
    payload = json.dumps({k: v for k, v in report.items() if k != "report_sha256"},
                         ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    import hashlib
    assert report["report_sha256"] == hashlib.sha256(payload.encode("utf-8")).hexdigest()
