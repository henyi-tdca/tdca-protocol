# -*- coding: utf-8 -*-
"""PR-3 测试：DSL 新算子（same／cross_doc_consistent）＋人读页 S-7 同源。"""
from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from tools.cchk.cli import _cmd_index, _index_markdown
from tools.cchk.evaluator import _eval_condition, evaluate_case
from tools.cchk.loader import load_pack
from tools.cchk.schema import CheckState, iter_condition_fields

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK = REPO_ROOT / "protocols" / "cchk" / "compliance-core"
MD_PAGE = PACK / "规则索引.md"


def _rules():
    return load_pack(PACK / "pack.yaml")[1]


# ---- 算子一：same（SELF-001 版本现行；S-7 行数同源共用此算子） ----

def test_same_operator_equal_nonblank():
    assert _eval_condition({"same": ["a", "b"]}, {"a": "2021-01-01", "b": "2021-01-01"}, None)


def test_same_operator_mismatch():
    assert not _eval_condition({"same": ["a", "b"]}, {"a": "2020-05-28", "b": "2021-01-01"}, None)


def test_same_operator_blank_is_false():
    assert not _eval_condition({"same": ["a", "b"]}, {"a": "", "b": ""}, None)
    assert not _eval_condition({"same": ["a", "b"]}, {"a": "x", "b": None}, None)


def test_same_fields_walked_for_l3():
    assert set(iter_condition_fields({"same": ["cited_version", "registry_current"]})) == {
        "cited_version", "registry_current"}


# ---- 算子二：cross_doc_consistent（SELF-003 跨文档一致性） ----

def test_cross_doc_consistent_green():
    node = {"cross_doc_consistent": ["doc_a_text", "doc_b_text"]}
    ok = {"doc_a_text": "sorry=0；本机已机验", "doc_b_text": "sorry=0；本机已机验"}
    assert _eval_condition(node, ok, None)


def test_cross_doc_consistent_conflict_false():
    node = {"cross_doc_consistent": ["doc_a_text", "doc_b_text"]}
    bad = {"doc_a_text": "sorry 5 处", "doc_b_text": "sorry=0"}
    assert not _eval_condition(node, bad, None)


def test_cross_doc_fields_walked_for_l3():
    assert set(iter_condition_fields({"cross_doc_consistent": ["doc_a_text", "doc_b_text"]})) == {
        "doc_a_text", "doc_b_text"}


def test_self003_rule_emits_key_listing_note():
    meta, rules = load_pack(PACK / "pack.yaml")
    by_id = {r.id: r for r in rules}
    evs = {ev.rule.id: ev for ev in evaluate_case(
        rules, {"doc_a_text": "sorry 5 处", "doc_b_text": "sorry=0；[proof: pending]"})}
    ev = evs["CCHK-SELF-003"]
    assert ev.state == CheckState.YELLOW
    assert "sorry_count" in ev.note  # 逐键列示


# ---- S-7 人读机读同源：md 表格行数═规则条目数，且人读页与机读 index 同源自现算 ----

def test_md_page_row_count_equals_rule_count():
    meta, rules = load_pack(PACK / "pack.yaml")
    text = MD_PAGE.read_text(encoding="utf-8")
    rows = [l for l in text.splitlines() if l.startswith("| CCHK-")]
    assert len(rows) == len(rules) == 14


def test_md_page_matches_freshly_generated():
    """人读页须与机读 index 现算逐位一致（⛔手写、⛔滞后）。"""
    meta, rules = load_pack(PACK / "pack.yaml")
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert _cmd_index(PACK, None) == 0
    index = json.loads(buf.getvalue())
    assert MD_PAGE.read_text(encoding="utf-8") == _index_markdown(index)
