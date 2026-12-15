# FC-ID: DCD-MCP-BRIDGE-001 | TRISPACE3A-001 批 3a 落盘断言集（tmp 空库干跑）
"""断言集：Space 值域正交判定 / 沙盒零发射 / 正空间必发 / meter 采集侧 basis 闭集。

夹具模式与 test_trispace_gate.py 同款（tmp_path 空 evidence_dir 干跑，
⛔ 上沙盒机）。本套件自身即「步二沙盒/空库干跑」的可报读数来源。
"""
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
from mcp_bridge.space_runtime import (  # noqa: E402
    BusinessNCAEmitter, classify_space, collect_usage)
from mcp_bridge.trispace import SPACE_NS, SPACE_PCM, SPACE_SBX  # noqa: E402


# ---- ① D×action 正交判定（值域闭集 NS/SBX/PCM）----

def test_classify_d0_reject_is_ns():
    assert classify_space(0, "reject") == SPACE_NS == "NS"


def test_classify_d0_compute_is_sbx():
    assert classify_space(0, "compute") == SPACE_SBX == "SBX"


def test_classify_d1_compute_is_pcm():
    assert classify_space(1, "compute") == SPACE_PCM == "PCM"


def test_classify_d1_reject_impossible_fail_closed():
    with pytest.raises(ValueError, match="不可能组合"):
        classify_space(1, "reject")


def test_classify_out_of_domain_fail_closed():
    with pytest.raises(ValueError):
        classify_space(2, "compute")
    with pytest.raises(ValueError):
        classify_space(0, "escalate")


# ---- ② 沙盒零发射：SBX/NS 调用发射器 → 盘上业务 NCA 件数 = 0 ----

def test_sbx_emit_zero_emission(tmp_path):
    em = BusinessNCAEmitter(tmp_path / "evidence")
    with pytest.raises(ValueError, match="沙盒零发射"):
        em.emit(space_id=SPACE_SBX, operation="T-PROBE", caller="t-sbx")
    assert len(list((tmp_path / "evidence").glob("NCA-BIZ-*"))) == 0


def test_ns_emit_zero_emission(tmp_path):
    em = BusinessNCAEmitter(tmp_path / "evidence")
    with pytest.raises(ValueError, match="沙盒零发射"):
        em.emit(space_id=SPACE_NS, operation="T-PROBE", caller="t-ns")
    assert len(list((tmp_path / "evidence").glob("NCA-BIZ-*"))) == 0


# ---- ③ 正空间必发：PCM 调用 → 恰一条 NCA-BIZ 且 Space=PCM ----

def test_pcm_emit_exactly_one_with_space_pcm(tmp_path):
    em = BusinessNCAEmitter(tmp_path / "evidence")
    path = em.emit(space_id=SPACE_PCM, operation="T-REAL",
                   caller="t-pcm", detail={"probe": 1})
    files = sorted((tmp_path / "evidence").glob("NCA-BIZ-*.json"))
    assert len(files) == 1
    nca = json.loads(path.read_text(encoding="utf-8"))
    assert nca["Space"] == "PCM"
    assert nca["NCA-ID"].startswith("NCA-BIZ-")


def test_emit_space_id_out_of_set_fail_closed(tmp_path):
    em = BusinessNCAEmitter(tmp_path / "evidence")
    with pytest.raises(ValueError, match="越值域"):
        em.emit(space_id="P", operation="T-BAD", caller="t-bad")
    assert len(list((tmp_path / "evidence").glob("NCA-BIZ-*"))) == 0


# ---- ④ meter.py 采集侧：basis 闭集 / settlement n/a / 无金额字段 ----

def _reading(n_pass=7, n_fail=1):
    tests = [{"name": f"t{i}", "status": "passed"} for i in range(n_pass)]
    tests += [{"name": f"f{i}", "status": "failed"} for i in range(n_fail)]
    return {"run_id": "run-3a-1", "tests": tests}


def test_collect_usage_simulated_basis(tmp_path):
    rec = collect_usage(_reading(), basis="SIMULATED")
    assert rec["basis"] == "SIMULATED"
    assert rec["run_id"] == "run-3a-1"
    assert (rec["total_tests"], rec["passed_tests"], rec["failed_tests"]) == (8, 7, 1)
    assert rec["pass_rate"] == pytest.approx(0.875)
    assert rec["settlement"] == {"status": "n/a"}
    for money in ("metered_value", "schedule_tax", "billing_amount", "unit_price"):
        assert money not in rec


def test_collect_usage_na_basis(tmp_path):
    rec = collect_usage(_reading(), basis="NA")
    assert rec["basis"] == "NA"
    assert rec["settlement"] == {"status": "n/a"}


def test_collect_usage_real_basis_rejected_this_layer(tmp_path):
    # 本令口径：只许 SIMULATED/NA；REAL 走真实计费链（另令），fail-closed
    with pytest.raises(ValueError, match="越值域"):
        collect_usage(_reading(), basis="REAL")
