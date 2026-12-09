# -*- coding: utf-8 -*-
"""PR-4 负空间八项机检测试：逐项二值（pass/fail），单项缺陷单项命中。

样例表（protocols/cchk/neg-samples/）：
- neg-table-pass.yaml：八项全 pass（合规表）
- neg-table-fail-mixed.yaml：八项全 fail（逐项演示机检命中）
另以正例为底做单项变异，断言各变异恰使对应项翻 fail（逐项隔离；clause_ref 整体缺失
系 NS-1/NS-2/NS-6 共因，如实断言三项齐翻）。
"""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

from tools.cchk.neg_report import ASSERTIONS, evaluate_table

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES = REPO_ROOT / "protocols" / "cchk" / "neg-samples"


def _load(name: str) -> dict:
    return yaml.safe_load((SAMPLES / name).read_text(encoding="utf-8"))["neg_table"]


def _verdicts(table: dict) -> dict:
    return {r["id"]: r["verdict"] for r in evaluate_table(table)}


def _failing(table: dict) -> set:
    return {k for k, x in _verdicts(table).items() if x == "fail"}


def test_pass_sample_all_eight_pass():
    v = _verdicts(_load("neg-table-pass.yaml"))
    assert set(v) == {a[0] for a in ASSERTIONS}
    assert all(x == "pass" for x in v.values()), v


def test_mixed_fail_sample_hits_all_eight():
    assert _failing(_load("neg-table-fail-mixed.yaml")) == {f"NS-{i}" for i in range(1, 9)}


def test_each_defect_isolates_expected_assertions():
    base = _load("neg-table-pass.yaml")

    def mutate(fn) -> set:
        t = copy.deepcopy(base)
        fn(t)
        return _failing(t)

    # clause_ref 整体缺失：行无条款级依据（NS-1）、四段不齐（NS-2）、ref 不可解析（NS-6）——共因如实断言
    assert mutate(lambda t: t["rows"][0].update(clause_ref=None)) == {"NS-1", "NS-2", "NS-6"}
    assert mutate(lambda t: t["rows"][0].update(condition=None)) == {"NS-2"}
    assert mutate(lambda t: t["rows"][0].update(**{"class": "其他"})) == {"NS-3"}
    assert mutate(lambda t: t["grid"]["cells"].pop()) == {"NS-4"}
    assert mutate(lambda t: t["grid"]["cells"][6].update(status="no_clauses")) == {"NS-4"}
    assert mutate(lambda t: t["rows"][3].update(disposal="⊗")) == {"NS-5"}
    assert mutate(lambda t: t["rows"][0]["clause_ref"].pop("clause")) == {"NS-6"}
    assert mutate(lambda t: t.update(human_page_rows=9)) == {"NS-7"}
    assert mutate(lambda t: t["rows"][0].update(disposal="禁止")) == {"NS-8"}


def test_assertions_ordered_and_cited():
    results = evaluate_table(_load("neg-table-pass.yaml"))
    assert [r["id"] for r in results] == [f"NS-{i}" for i in range(1, 9)]
    for r in results:
        assert r["basis"] and r["name"], r["id"]
    # S-2 挂接法「缺段即 red」与 mirror 档封顶黄之张力：报数器只出二值，
    # 判级（red/yellow）归智库侧裁定栏，本侧⛔判级（照 G-4 两栏并置）。
