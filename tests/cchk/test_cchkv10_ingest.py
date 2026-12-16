# -*- coding: utf-8 -*-
"""CCHKV10-INGEST-001（L1SI257）落地三测：未生效条文处置／黄区放行留痕／触发点两处。

依据：TDCA-STD-CCHK-001 V1.0-FROZEN 第七条（三）＋TDCA-AMEND-L1SI257-CCHKV10-D1D5-001
第十八条（四要素）／第二十四条（触发点两处皆挂）。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.cchk.loader import LoadError, load_rule  # noqa: E402
from tools.cchk.evaluator import partition_not_yet_effective  # noqa: E402
from tools.cchk.report import build_release_record  # noqa: E402
from tools.cchk.schema import TRIGGER_POINTS  # noqa: E402


def _rule_yaml(tmp: Path, extra: str) -> Path:
    """最小合法规则件（fixtures 指向真实文件由 pack_dir fixture 准备）。"""
    p = tmp / "CCHK-MOU-099.yaml"
    p.write_text(
        "# test fixture rule\n"
        "id: CCHK-MOU-099\n"
        "title: 测试规则\n"
        "revision: 1\n"
        "source: {doc: 测试件, registry: governance/standards/, clause: 第七条}\n"
        "law: 测试法\n"
        "article: 第一条\n"
        "law_version: '2026-12-17'\n"
        "verification_level: mirror\n"
        "applies_to: [发现]\n"
        "trigger: {present: doc}\n"
        "predicate: {present: doc}\n"
        "evidence: {required: [doc]}\n"
        "on_fail: yellow\n"
        "owner: machine\n"
        "element_class: none\n"
        "law_layer: interp\n"
        "fixtures: {pass: fixtures/p.yaml, fail: fixtures/f.yaml}\n"
        "adjudication: {order_no: TEST-001, role: 测试, date: '2026-12-17'}\n"
        + extra,
        encoding="utf-8",
    )
    return p


@pytest.fixture()
def pack_dir(tmp_path):
    fx = tmp_path / "fixtures"
    fx.mkdir()
    (fx / "p.yaml").write_text("expected: green\ninputs: {doc: x}\n", encoding="utf-8")
    (fx / "f.yaml").write_text("expected: yellow\ninputs: {}\n", encoding="utf-8")
    return tmp_path


def test_effective_date_schema_ok_and_bad(pack_dir):
    """L-schema：effective_date 合法值装载通过；非法形态拒装（fail-closed）。"""
    r = load_rule(_rule_yaml(pack_dir, "effective_date: '2027-03-01'\n"), pack_dir)
    assert r.effective_date == "2027-03-01"
    r2 = load_rule(_rule_yaml(pack_dir, "effective_date: not-yet\n"), pack_dir)
    assert r2.effective_date == "not-yet"
    bad = _rule_yaml(pack_dir, "effective_date: '17-03-2027'\n")
    with pytest.raises(LoadError) as ei:
        load_rule(bad, pack_dir)
    assert "effective_date" in str(ei.value)


def test_partition_not_yet_effective(pack_dir):
    """第七条（三）：未到生效日 ⟹ 出 not_yet 观测列（可读可列可报·⛔出红⛔出绿）；
    as_of 缺而包内有生效日期规则 ⟹ 拒跑。"""
    future = load_rule(_rule_yaml(pack_dir, "effective_date: '2027-03-01'\n"), pack_dir)
    plain = load_rule(_rule_yaml(pack_dir, ""), pack_dir)
    active, not_yet = partition_not_yet_effective([future, plain], "2026-12-17")
    assert [r.id for r in not_yet] == ["CCHK-MOU-099"]
    assert len(active) == 1
    active2, not_yet2 = partition_not_yet_effective([future, plain], "2027-06-01")
    assert not_yet2 == [] and len(active2) == 2
    with pytest.raises(ValueError):
        partition_not_yet_effective([future], None)


def test_release_record_four_elements():
    """第十八条：四要素齐 → 成件带 sha256；缺一拒（fail-closed）。"""
    rec = build_release_record("有权者甲", "2026-12-17T09:00:00+08:00",
                               "要件存疑经复核可放行", "sha256:ab12")
    rel = rec["release"]
    assert all(rel[k] for k in ("adjudicator", "at", "reason", "evidence_digest"))
    assert len(rec["release_sha256"]) == 64
    assert "不是豁免" in rec["not_exemption"]
    with pytest.raises(ValueError):
        build_release_record("", "2026-12-17T09:00:00+08:00", "理由", "sha256:ab12")


def test_trigger_points_two_static():
    """第二十四条：触发点两处皆挂（静态两处），值照在册追加件。"""
    assert TRIGGER_POINTS == ("制度件/工程件发布前", "协作发起前")


def test_cli_check_rejects_unknown_trigger(tmp_path):
    """CLI：触发点非两处之一 ⟹ REJECTED 退出码 1。"""
    r = subprocess.run(
        [sys.executable, str(REPO / "tools/cchk/cli.py"), "check",
         "--pack", "protocols/cchk/compliance-core",
         "--case", "protocols/cchk/neg-samples/neg-table-pass.yaml",
         "--trigger", "随便一处"],
        encoding="utf-8", errors="replace",
        capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 1
    assert "REJECTED" in r.stderr
