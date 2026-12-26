# -*- coding: utf-8 -*-
"""制度基线运行态观测端点与投影生成器测试。

覆盖：状态由数据算得（ACTIVE/DUE/EXPIRED/UNESTABLISHED）、过期即红、柱不一致即红、
缺数据 fail-closed 不以 0 代未建立、匿名只读豁免、缓存头 no-store、
openapi / .well-known / public_read / 对照表登记、公开面禁则零命中、builder 非写死解析。
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from app import app
from governance_baseline_ops import build_response
from public_cache_middleware import _policy

client = TestClient(app)

GW_ROOT = Path(__file__).resolve().parents[1]
SITE_PUBLIC = GW_ROOT.parents[1] / "tdca-site" / "public"
sys.path.insert(0, str(GW_ROOT / "scripts"))
sys.path.insert(0, str(GW_ROOT.parents[2] / "tools" / "ops"))
import endpoint_map_export as em  # noqa: E402
import build_governance_baseline_projection as bp  # noqa: E402

URL = "/api/v1/governance/baseline"
FORBIDDEN = re.compile(
    r"(GSEQ-\d+|L1SI\d+(?:-[A-Z0-9]+)*|L1-SI-|TDCA-E-[A-Z0-9-]+|TDCA-SES-[A-Za-z0-9]|"
    r"TDCA-CRT-[A-Za-z0-9]|Bearer\s|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|/home/|/root/|"
    r"127\.0\.0\.1|localhost|Traceback|password|secret|token)"
)


def _today() -> dt.date:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()


def base_doc(next_review: str | None = None, *, b_ver: str = "V9.9", p_ver: str = "V9.9",
             last_at: str = "2026-12-19") -> dict:
    if next_review is None:
        next_review = (_today() + dt.timedelta(days=20)).isoformat()
    return {
        "schema": "governance-baseline-projection/1",
        "projection_built_at": "2026-12-19T22:00:00+08:00",
        "nca_registry_as_of": "2026-12-19T21:58:35+08:00",
        "data_complete": True,
        "missing_reasons": [],
        "baseline": {
            "id": "TDCA-BASELINE", "name": "制度新基线", "version": b_ver,
            "effective_at": last_at, "next_review": next_review, "signed": True,
            "digest": "sha256:ABCDEF0123456789", "as_of": last_at,
        },
        "pillar": {
            "id": "TDCA-STD-INSTITUTION-GOVERNANCE-001", "version": p_ver,
            "effective_at": "2026-12-05", "signed": True,
            "baseline_pillar_version": b_ver, "current": None,
        },
        "members": [
            {"id": "TDCA-STD-INSTITUTION-GOVERNANCE-001", "name": "制度治理规范", "role": "柱",
             "version": p_ver, "file_version": p_ver, "effective": "2026-12-05",
             "status": "现行", "public": False},
            {"id": "TDCA-LIST-PROJECT-INSTITUTION-001", "name": "工程—制度配对", "role": "成员",
             "version": "COMPILED", "file_version": "V1.0-COMPILED", "effective": "2026-09-19",
             "status": "维持", "public": False},
        ],
        "counts": {"current": 35, "retired": None, "pending": 1, "name_conflicts": None},
        "counts_meta": {"ledger_version": "V1.0", "ledger_as_of": "2026-11-22", "ledger_rows": 36},
        "last_check_base": {"at": last_at, "ledger_as_of": "2026-11-22"},
        "cycle_rule": {"mode": "月度＋三触发", "as_of": "2026-12-03"},
        "extra_interp_unlisted": 4,
        "sources": [{"label": "现行性登记台账（在登行口径）", "sha256_16": "6C6ACCAC79AD3AA0",
                     "as_of": "2026-11-22", "nca_registered": None}],
    }


def _no_runtime():
    return {"deliveries": 10, "tax_settled": "20.00", "fused": 1, "fail_closed": 2,
            "theta": 0.5, "data_nature": "real"}


def _write_doc(tmp_path: Path, monkeypatch, doc: dict | None, raw: bytes | None = None) -> Path:
    p = tmp_path / "baseline-projection.json"
    if raw is not None:
        p.write_bytes(raw)
    elif doc is not None:
        p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("TDCA_BASELINE_PROJECTION", str(p))
    return p


# --------------------------------------------------------- 状态机（数据算得）

def test_active_when_future_next_review_and_pillar_match():
    nr = (_today() + dt.timedelta(days=5)).isoformat()
    d = build_response(base_doc(nr), runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    assert d["baseline"]["status"] == "ACTIVE"
    assert d["baseline"]["fail_closed"] is False
    assert d["pillar"]["current"] is True
    assert d["last_check"]["overdue_days"] == 0
    assert d["counts"]["retired"] is None and d["counts"]["name_conflicts"] is None
    assert d["readings"]["inflation"] is None and d["readings"]["failure"] is None
    assert d["readings"]["ossification"] == d["last_check"]["days_since_last_check"]


def test_expired_red_when_today_past_next_review():
    past = (_today() - dt.timedelta(days=7)).isoformat()
    d = build_response(base_doc(past), runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    assert d["baseline"]["status"] == "EXPIRED"
    assert d["baseline"]["status_label"] == "失效／红"
    assert d["last_check"]["overdue_days"] == 7


def test_due_today_is_due_not_green_active():
    d = build_response(base_doc(_today().isoformat()), runtime_loader=_no_runtime,
                       announcement_checker=lambda _: 0)
    assert d["baseline"]["status"] == "DUE"
    assert d["last_check"]["overdue_days"] == 0


def test_expired_red_when_next_review_missing_or_invalid():
    for bad in ("", "not-a-date"):
        doc = base_doc()
        doc["baseline"]["next_review"] = bad
        d = build_response(doc, runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
        assert d["baseline"]["status"] == "EXPIRED"
        assert d["last_check"]["overdue_days"] is None


def test_expired_red_when_pillar_mismatch_even_with_future_review():
    doc = base_doc((_today() + dt.timedelta(days=30)).isoformat(), b_ver="V2.0", p_ver="V2.1")
    d = build_response(doc, runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    assert d["baseline"]["status"] == "EXPIRED"
    assert d["pillar"]["current"] is False
    assert any("不一致" in r for r in d["baseline"]["status_reasons"])


def test_unsigned_baseline_never_active():
    doc = base_doc()
    doc["baseline"]["signed"] = False
    d = build_response(doc, runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    assert d["baseline"]["status"] == "EXPIRED"


@pytest.mark.parametrize("mutate", [
    lambda d: d.update({"data_complete": False}),
    lambda d: d.update({"last_check_base": {"at": None}}),
    lambda d: d["pillar"].update({"version": None}),
    lambda d: (d["pillar"].update({"baseline_pillar_version": None}), d["baseline"].update({"version": None})),
])
def test_fail_closed_when_core_missing(mutate):
    doc = base_doc()
    mutate(doc)
    d = build_response(doc, runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    assert d["baseline"]["status"] == "UNESTABLISHED"
    assert d["baseline"]["status_label"] == "未建立／未对表"
    assert d["baseline"]["fail_closed"] is True
    assert d["pillar"]["current"] is None
    assert d["last_check"]["at"] is None or d["baseline"]["status"] == "UNESTABLISHED"


# --------------------------------------------------------- HTTP 端点行为

def test_http_active_shape_cache_auth_and_clean_surface(tmp_path, monkeypatch):
    monkeypatch.setenv("TDCA_GATEWAY_AUTH", "1")
    _write_doc(tmp_path, monkeypatch, base_doc())
    r = client.get(URL)
    assert r.status_code == 200, r.text[:300]
    assert r.headers.get("Cache-Control") == "no-store"
    body = r.json()
    assert body["data_nature"] == "real"
    assert isinstance(body["nca_watermark"], str) and body["nca_watermark"].startswith("sha256:")
    data = body["data"]
    assert data["data_nature"] == "real"
    assert data["as_of"] and data["generated_at"] and data["as_of"] != data["generated_at"]
    assert data["runtime"]["data_nature"] == "simulated"  # 测试库种子自载口径透传，不冒充 real
    assert data["runtime"]["deliveries"] == 128
    # 规格字段齐
    for k in ("id", "version", "effective_at", "status", "next_review", "digest"):
        assert k in data["baseline"]
    for k in ("id", "version", "effective_at", "current"):
        assert k in data["pillar"]
    for m in data["members"]:
        for k in ("id", "role", "version", "effective", "status", "public"):
            assert k in m
    for k in ("current", "retired", "pending", "name_conflicts"):
        assert k in data["counts"]
    for k in ("at", "result", "overdue_days"):
        assert k in data["last_check"]
    assert isinstance(data["triggers_hit"], list)
    for k in ("inflation", "ossification", "failure"):
        assert k in data["readings"]
    for k in ("deliveries", "tax_settled", "fused", "fail_closed", "theta"):
        assert k in data["runtime"]
    assert isinstance(data["can_prove"], list) and isinstance(data["cannot_prove"], list)
    # 公开面禁则（含 test_public_discover 禁词与本表 E-5 正则）
    # CONTRACTFIX-003 标准三键为例外明列；其余公开面禁则仍对完整响应原样核。
    consumer_face = {k: body.pop(k) for k in ("permission", "data_source", "schema_version")}
    assert consumer_face == {
        "permission": "公开（匿名可用）",
        "data_source": "TDCA-STD-L1SI212-CONSUMER-FACE-001",
        "schema_version": "TDCA-API-SHAPE-STANDARD-001/V1.0",
    }
    hits = FORBIDDEN.findall(json.dumps(body, ensure_ascii=False))
    assert not hits, f"公开面禁词命中: {set(hits)}"
    assert "100%" not in r.text
    # 只读方法面：写方法 405（中间件对非 _AUTH_EXEMPT？——路径在 _AUTH_EXEMPT 内直放至路由，FastAPI 返 405）
    assert client.post(URL, json={}).status_code == 405


def test_http_missing_or_broken_projection_fail_closed_not_zero(tmp_path, monkeypatch):
    monkeypatch.setenv("TDCA_GATEWAY_AUTH", "1")
    # 1) 文件不存在
    monkeypatch.setenv("TDCA_BASELINE_PROJECTION", str(tmp_path / "absent.json"))
    r1 = client.get(URL)
    assert r1.status_code == 200
    d1 = r1.json()["data"]
    assert d1["baseline"]["status"] == "UNESTABLISHED"
    assert d1["baseline"]["fail_closed"] is True
    assert d1["counts"] == {"current": None, "retired": None, "pending": None, "name_conflicts": None}
    assert d1["last_check"]["at"] is None and d1["last_check"]["overdue_days"] is None
    assert d1["members"] == []
    # 2) 坏 JSON
    _write_doc(tmp_path, monkeypatch, None, raw=b"{broken")
    r2 = client.get(URL)
    assert r2.status_code == 200
    d2 = r2.json()["data"]
    assert d2["baseline"]["status"] == "UNESTABLISHED"
    assert d2["counts"]["current"] is None
    # 3) 同一敏感前缀下其他端点仍须鉴权（不被本端点豁免连带）
    assert client.post("/api/v1/governance/huf-sign", json={}).status_code == 401


def test_runtime_and_tr3_loader_failure_yield_none_not_zero():
    def bad_rt():
        raise RuntimeError("db down")

    def bad_ann(_):
        raise RuntimeError("ann down")

    d = build_response(base_doc(), runtime_loader=bad_rt, announcement_checker=bad_ann)
    assert all(d["runtime"][k] is None for k in ("deliveries", "tax_settled", "fused", "fail_closed", "theta"))
    assert d["runtime_complete"] is False
    assert d["triggers"]["TR-3"]["hit"] is None
    assert d["triggers"]["TR-1"]["hit"] is None
    assert "TR-1" not in d["triggers_hit"]


def test_tr2_and_tr3_hit_propagate_to_triggers_hit():
    doc = base_doc(last_at="2026-12-01")
    doc["members"][0]["effective"] = "2026-12-10"
    d = build_response(doc, runtime_loader=_no_runtime, announcement_checker=lambda _: 3)
    assert d["triggers"]["TR-2"]["hit"] is True
    assert d["triggers"]["TR-3"]["hit"] is True
    assert set(d["triggers_hit"]) == {"TR-2", "TR-3"}


def test_registrations_openapi_wellknown_map_cache_policy():
    assert _policy(URL) is None
    spec = app.openapi()
    assert URL in spec["paths"] and "get" in spec["paths"][URL]
    assert spec["paths"][URL]["get"]["summary"].startswith("制度基线运行态观测")
    assert not FORBIDDEN.findall(json.dumps(spec["paths"][URL], ensure_ascii=False))

    pub_op = json.loads((SITE_PUBLIC / "openapi.json").read_text(encoding="utf-8"))
    assert URL in pub_op["paths"]
    assert "匿名只读" in pub_op["paths"][URL]["get"]["summary"]

    agent = json.loads((SITE_PUBLIC / ".well-known/agent.json").read_text(encoding="utf-8"))
    assert f"https://tdca.com.cn{URL}" in agent["endpoints"]["public_read"]

    robots = GW_ROOT.parents[2] / "deploy" / "ops-files" / "public-static" / "robots.txt"
    assert robots.exists()
    assert f"Allow: {URL}" in robots.read_text(encoding="utf-8")

    m = em.load_map()
    entries = [e for e in m["endpoints"] if e["path"] == URL]
    assert len(entries) == 1
    assert entries[0]["鉴权要求"] == "匿名"
    assert entries[0]["methods"] == ["GET"]
    map_text = em.MAP_PATH.read_text(encoding="utf-8")
    e5_pat = re.compile(r"(GSEQ-\d+|L1SI\d+(?:-[A-Z0-9]+)*|TDCA-E-[A-Z0-9-]+|"
                        r"TDCA-SES-[A-Za-z0-9]|TDCA-CRT-[A-Za-z0-9]|Bearer\s|"
                        r"10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|/home/|/root/)")
    assert not e5_pat.findall(map_text)
    assert not em._INTERNAL_PAT.findall(map_text)


# --------------------------------------------------------- builder 非写死合成测试

def test_builder_parses_synthetic_sources_without_hardcoding(tmp_path):
    gov = tmp_path / "governance"
    for sub in ("decisions", "documents", "amendments"):
        (gov / sub).mkdir(parents=True)
    nca_files = []

    def put(sub: str, name: str, text: str, op: str | None = "Baseline"):
        (gov / sub / name).write_text(text, encoding="utf-8")
        if op:
            nca_files.append({
                "nca_id": f"NCA-TEST-{len(nca_files)}",
                "operation_type": op,
                "status": "ok",
                "timestamp": "2030-05-20T10:00:00+08:00",
                "files": [f"tdca-thinktank/governance/{sub}/{name}"],
            })

    put("documents", "TDCA-STD-INSTITUTION-GOVERNANCE-001-V9.9-测试柱.md",
        "# 测试柱 · **测试治理规范**\n> 文档编号: TDCA-STD-INSTITUTION-GOVERNANCE-001 ｜ 版本: V9.9 ｜ 日期: 2030-05-01\n⛔ 非对外\n",
        op="Baseline")
    put("decisions", "TDCA-SIGNOFF-TEST-GOV99-001-测试柱签批.md",
        "# 柱签批\n> 件号: TDCA-SIGNOFF-TEST-GOV99-001 ｜ 版本: V1.0 ｜ 日期: 2030-05-01\n"
        "签批对象 TDCA-STD-INSTITUTION-GOVERNANCE-001 V9.9 唯一现行版 生效 Signed 操作类型: SignOff\n",
        op="SignOff")
    interp_name = "TDCA-REG-INTERP-TEST-001-测试解释文件.md"
    put("decisions", interp_name,
        "# TDCA-REG-INTERP-TEST-001 · **测试解释专名**\n> 件号: TDCA-REG-INTERP-TEST-001 ｜ 版本: **`V3.2`** ｜ 日期: **`2030-04-10`**\n",
        op="Decision")

    base_name = "TDCA-BASELINE-TEST-V9-001-测试基线.md"
    put("decisions", base_name,
        "# 测试基线\n> 件号: `TDCA-BASELINE-TEST-V9` ｜ 版本: V1.0 ｜ 日期: 2030-05-20 ｜ 操作类型: Baseline\n"
        "## 二、基线构成\n| # | 件 | 版本 | 态 |\n|---|---|---|---|\n"
        "| 1 | TDCA-STD-INSTITUTION-GOVERNANCE-001 测试柱名（柱） | V9.9 | 现行 |\n"
        "| 类 | 官方正式规范解释文件（TDCA-REG-INTERP-*） | — | 维持 |\n"
        "## 三、复审\n| 项 | 值 |\n|---|---|\n| as_of | 2030-05-20 |\n| next_review | 2030-06-07 |\n"
        "依据 TDCA-REG-INTERP-TEST-001 官方正式规范解释文件\n",
        op="Baseline")
    put("decisions", "TDCA-SIGNOFF-TEST-BASE-V9-001-测试基线签批.md",
        "# 基线签批\n> 件号: TDCA-SIGNOFF-TEST-BASE-V9 ｜ 日期: 2030-05-20 ｜ 操作类型: SignOff\n"
        "对 TDCA-BASELINE-TEST-V9 签批：状态 Signed，即刻生效。\n",
        op="SignOff")
    put("amendments", "TDCA-AMEND-TEST-BASELINECHK-001-周期.md",
        "> 日期: 2030-05-02 ｜ 操作类型: Amendment\n月度＋三触发：TR-1、TR-2、TR-3，限 3 工作日内。\n",
        op="Amendment")

    ledger = tmp_path / "ledger.md"
    ledger.write_text(
        "# 现行性登记台账\n> 版本: V1.0 ｜ 日期: 2030-05-19\n## 一、明细表\n"
        "| 件（族／件名） | 现行版本号 | 依据 | 有效期起 |\n|---|---|---|---|\n"
        "| 甲件 | V1.0 | x | 2030-01-01 |\n"
        "| 乙件 | V2.0 | x | 2030-01-01 |\n"
        "| 丙件 | V0.1-DRAFT（非现行） | x | — |\n",
        encoding="utf-8")

    nca_path = tmp_path / "NCA-REGISTRY.yaml"
    nca_path.write_text(yaml.safe_dump(
        {"registry_meta": {"generated_at": "2030-05-20T11:00:00+08:00"}, "records": nca_files},
        allow_unicode=True), encoding="utf-8")

    meta, recs = bp._load_nca(nca_path)
    reader = bp.GovernanceReader(gov, meta, recs, tmp_path / "no-public-docs")
    proj = reader.build(ledger)
    bp.assert_public_clean(proj)

    assert proj["data_complete"] is True
    assert proj["baseline"]["next_review"] == "2030-06-07"
    assert proj["baseline"]["as_of"] == "2030-05-20"
    assert proj["baseline"]["version"] == "V9.9"
    assert proj["pillar"]["version"] == "V9.9" and proj["pillar"]["signed"] is True
    assert proj["pillar"]["effective_at"] == "2030-05-01"
    assert proj["last_check_base"] == {"at": "2030-05-20", "ledger_as_of": "2030-05-19"}
    assert proj["counts"]["current"] == 2 and proj["counts"]["pending"] == 1
    assert proj["counts"]["retired"] is None and proj["counts"]["name_conflicts"] is None
    sixth = [m for m in proj["members"] if m["role"] == "第六类"]
    assert len(sixth) == 1 and sixth[0]["id"] == "TDCA-REG-INTERP-TEST-001"
    assert sixth[0]["version"] == "V3.2" and sixth[0]["name"] == "测试解释专名"
    assert sixth[0]["nca_registered"] is True

    # 用该合成投影直接驱动响应状态机：未来日期 next_review 未逾则 ACTIVE，逾后则 EXPIRED
    d_before = build_response(proj, today="2030-06-06", runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    d_after = build_response(proj, today="2030-06-08", runtime_loader=_no_runtime, announcement_checker=lambda _: 0)
    assert d_before["baseline"]["status"] == "ACTIVE"
    assert d_after["baseline"]["status"] == "EXPIRED"
    assert d_after["last_check"]["overdue_days"] == 1
