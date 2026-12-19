# -*- coding: utf-8 -*-
"""PR-1 验收：加载器对三类坏输入皆拒绝装载（TDCA-SIGNOFF-L1SI246-CCHKPACK-001 §四）。"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from tools.cchk.loader import LoadError, load_pack, load_rule

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK = REPO_ROOT / "protocols" / "cchk" / "compliance-core"


def _write(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def _base_rule(rid: str) -> dict:
    return {
        "id": rid,
        "title": "样例",
        "revision": 1,
        "source": {"doc": "X", "registry": "docs/", "clause": "§一"},
        "law": "X", "article": "§一", "law_version": "2026-12-09",
        "verification_level": "verified",
        "applies_to": ["签约"],
        "trigger": {"all": [{"present": "a"}]},
        "predicate": {"all": [{"present": "a"}]},
        "evidence": {"required": ["a"], "digest_required": False},
        "on_fail": "yellow",
        "owner": "machine",
        "element_class": "none",
        "law_layer": "interp",
        "fixtures": {"pass": "fx-pass.yaml", "fail": "fx-fail.yaml"},
        "adjudication": {"order_no": "T", "role": "r", "date": "2026-12-09"},
    }


def _with_fixtures(tmp: Path, rule: dict) -> Path:
    for side, expected in (("pass", "green"), ("fail", "yellow")):
        _write(tmp / f"fx-{side}.yaml", {"case": side, "inputs": {"a": 1}, "expected": expected})
    return _write(tmp / f"{rule['id']}.yaml", rule)


# ---- 正样例：14 条规则（PR-3 后）＋fixtures 全包可装载 ----

def test_pack_loads_five_sample_rules():
    meta, rules = load_pack(PACK / "pack.yaml")
    assert meta["pack"] == "compliance-core"
    assert len(rules) == 14
    ids = {r.id for r in rules}
    assert ids == {f"CCHK-CON-{i:03d}" for i in range(1, 6)} | {f"CCHK-MOU-{i:03d}" for i in (1, 7, 8, 9, 10)} | {
        "CCHK-SELF-001", "CCHK-SELF-002", "CCHK-SELF-003", "CCHK-SELF-004"}


def test_e4_rule_present_and_loader_enforces_it(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    rule["element_class"] = "agent"
    rule["e4"] = None  # 涉要素集而无 e4 → 拒装
    _with_fixtures(tmp_path, rule)
    with pytest.raises(LoadError, match="E-4"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


def test_e4_on_missing_must_be_yellow(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    rule["element_class"] = "agent"
    rule["evidence"]["required"] = ["a", "b"]
    rule["e4"] = {"check": {"present": "b"}, "on_missing": "green"}
    _with_fixtures(tmp_path, rule)
    with pytest.raises(LoadError, match="E-4"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


# ---- 坏输入一：✕ 级（unverified）拒装（L1） ----

def test_rejects_unverified_level(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    rule["verification_level"] = "unverified"
    _with_fixtures(tmp_path, rule)
    with pytest.raises(LoadError, match="L1"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


# ---- 坏输入二：无 fixture 拒装（L4） ----

def test_rejects_missing_fixture(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    _write(tmp_path / "fx-pass.yaml", {"case": "p", "inputs": {"a": 1}, "expected": "green"})
    # 不写 fx-fail.yaml
    _write(tmp_path / "CCHK-MOU-099.yaml", rule)
    with pytest.raises(LoadError, match="L4"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


# ---- 坏输入三：证据脱节拒装（L3） ----

def test_rejects_evidence_detachment(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    rule["predicate"] = {"all": [{"field": "ghost_field", "op": "<=", "value": 60}]}
    _with_fixtures(tmp_path, rule)
    with pytest.raises(LoadError, match="L3"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


# ---- L2：mirror 封顶黄（on_fail=red 拒装） ----

def test_mirror_capped_below_red(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    rule["verification_level"] = "mirror"
    rule["on_fail"] = "red"
    _with_fixtures(tmp_path, rule)
    with pytest.raises(LoadError, match="L2"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


# ---- 来源条文三段齐（⛔ 造条文） ----

def test_source_three_part_required(tmp_path):
    rule = _base_rule("CCHK-MOU-099")
    rule["source"] = {"doc": "X", "registry": ""}  # 缺 clause/registry
    _with_fixtures(tmp_path, rule)
    with pytest.raises(LoadError, match="SCHEMA"):
        load_rule(tmp_path / "CCHK-MOU-099.yaml")


def test_five_state_fixture_expectations():
    """正反 fixture 期望态与规则失败级一致（样例包自检）。"""
    _, rules = load_pack(PACK / "pack.yaml")
    by_id = {r.id: r for r in rules}
    assert by_id["CCHK-MOU-001"].on_fail.value == "red"
    assert by_id["CCHK-SELF-004"].on_fail.value == "red"
    assert by_id["CCHK-MOU-001"].e4["on_missing"] == "yellow"
    assert {s.value for s in by_id["CCHK-MOU-001"].five_state_output()} == {
        "green", "yellow", "red", "not_applicable",
    }
