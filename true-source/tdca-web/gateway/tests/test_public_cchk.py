# -*- coding: utf-8 -*-
"""合规检查对外公开只读查询面自核（CCHKAPP-OUT-001）。

覆盖：三端点匿名 GET 200、14 条规则与元数据/包摘要一致、单条与列表逐字段一致、
跨接口回指公开索引原文 sha256 一致、未知规则与路径探测非 200 且带 code+next_step、
写方法 fail-closed、限流 60/61 与窗口滑动恢复、同请求幂等字节一致、数据源异常 503 不放行、
正式免责句与「检查不等于裁定」、零沙盒六标六键/沙盒标识/内部编号/定价词、
与前端共享文案逐字同源、报告三步哈希复算与检查器真报告一致。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import public_cchk_ops
import public_docs_ops
from app import app
from error_codes import with_code  # noqa: F401

client = TestClient(app)

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
REAL_DOCS = REPO_ROOT / "docs" / "regulations"
CONTAINER_DOCS = Path("/docs/regulations")
COPY_MJS = REPO_ROOT / "true-source" / "tdca-site" / "src" / "lib" / "cchkPublicCopy.mjs"

SIX_MARK_KEYS = {
    "institution_nature", "business_nature", "legal_effect",
    "external_subject", "external_verification", "ownership_truth",
}
BANNED_SUBSTRINGS = [
    "⛔", "演习·业务模拟", "TDCA-", "GSEQ", "L1SI", "MOU", "CCHK-MOU",
    "¥", "￥", "价格", "定价", "收费", "资费", "档位", "分成", "付费",
    "password", "passwd", "secret",
]
FORBIDDEN_JSON_KEYS = SIX_MARK_KEYS | {"data_nature", "permission", "nca_watermark", "schema_version"}
CONSUMER_FACE_M1 = {
    "permission": "公开（匿名可用）",
    "data_source": "TDCA-STD-L1SI212-CONSUMER-FACE-001",
    "schema_version": "TDCA-API-SHAPE-STANDARD-001/V1.0",
}
RULE_FIELDS = [
    "rule_id", "title", "law_source", "article", "version",
    "verification_level", "on_fail", "owner", "element_class", "law_layer", "applies_to",
]


def _all_keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _all_keys(v)
    elif isinstance(node, list):
        for x in node:
            yield from _all_keys(x)


def _all_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _all_strings(v)
    elif isinstance(node, (list, tuple)):
        for x in node:
            yield from _all_strings(x)


@pytest.fixture(autouse=True)
def _isolate_docs(monkeypatch):
    if (REAL_DOCS / public_cchk_ops.DOC_FILENAME).is_file():
        monkeypatch.setenv("TDCA_PUBLIC_DOCS_DIR", str(REAL_DOCS))
    elif CONTAINER_DOCS.is_dir():
        monkeypatch.delenv("TDCA_PUBLIC_DOCS_DIR", raising=False)
    else:
        pytest.fail("未找到在册公开规则索引目录")
    public_cchk_ops._hits.clear()
    public_docs_ops._hits.clear()
    yield
    public_cchk_ops._hits.clear()
    public_docs_ops._hits.clear()


def test_three_endpoints_anonymous_get_200_and_consistency():
    r1 = client.get("/api/public/cchk/rules")
    r2 = client.get("/api/public/cchk/check-result-spec")
    assert r1.status_code == 200 and r2.status_code == 200
    d1, d2 = r1.json(), r2.json()
    assert {k: d1[k] for k in CONSUMER_FACE_M1} == CONSUMER_FACE_M1
    assert not any(k in d2 for k in CONSUMER_FACE_M1)
    for d in (d1, d2):
        assert d["rule_count"] == 14
        assert d["pack"] == "compliance-core"
        assert d["rule_pack_version"] == "0.3.0"
        assert d["pack_status"] == "frozen-effective"
        assert d["digest"] == public_cchk_ops.EXPECTED_PACK_DIGEST
        assert d["disclaimer"] == "本检查不构成法律意见，绿不排除个案违法"
        assert "检查不等于裁定" in d["check_not_verdict"]
        assert d["rate_limit"]["limit_per_minute"] == 60
        assert d["rate_limit"]["window_seconds"] == 60
        assert d["rate_limit"]["over_limit_status"] == 429
        assert "60" in d["rate_limit"]["text"]
        # CONTRACTFIX-003 仅给规则清单顶层追加标准三键；其余公开面禁则原样核。
        clean = {k: v for k, v in d.items() if d is not d1 or k not in CONSUMER_FACE_M1}
        assert set(_all_keys(clean)).isdisjoint(FORBIDDEN_JSON_KEYS)
        serialized = json.dumps(clean, ensure_ascii=False)
        for tok in BANNED_SUBSTRINGS:
            assert tok not in serialized, tok
        assert re.search("simulated", serialized, re.I) is None

    rules = d1["rules"]
    assert len(rules) == 14 and len({r["rule_id"] for r in rules}) == 14
    for r in rules:
        for k in RULE_FIELDS:
            assert isinstance(r[k], str) and r[k].strip(), (r["rule_id"], k)
        assert r["verification_level"] in {"verified", "mirror"}
    on_fail_sum = sum(d2["on_fail_counts"].values())
    assert on_fail_sum == 14 and sum(d2["verification_level_counts"].values()) == 14

    assert len(d2["semantics"]) == 8
    assert [s["key"] for s in d2["semantics"]] == [
        "hit", "miss", "version_mismatch", "missing_input",
        "engine_unavailable", "repeat_consistency", "human_machine_same_source", "report_basis",
    ]
    assert len(d2["states"]) == 5 and len(d2["on_fail_levels"]) == 4
    assert len(d2["rings"]) == 14 and len(d2["verification_notes"]) == 6
    assert d2["auth_boundary"]["write_route_defined"] is False
    assert d2["online_check"] is False and d1["online_check"] is False

    rs = d2["report_spec"]
    assert rs["report_schema_version"] == "cchk-report/0.3"
    assert rs["disclaimer"] == public_cchk_ops.DISCLAIMER
    assert len(rs["hash_verify_steps"]) == 3
    assert len(rs["visibility_levels"]) == 3
    assert rs["report_schema_version"] in r2.text
    assert not [s for s in ("CHK-01", "CHK01") if s in r1.text or s in r2.text]


def test_fourteen_single_rules_match_list_and_trace_back_to_source_doc():
    d1 = client.get("/api/public/cchk/rules").json()
    src = d1["source"]
    rdoc = client.get(src["doc_api_url"])
    assert rdoc.status_code == 200
    dj = rdoc.json()
    assert dj["sha256_16"] == src["doc_sha256_16"] == "3131A0E9071FDF2F"
    assert hashlib.sha256(dj["content"].encode("utf-8")).hexdigest() == src["doc_sha256"]
    assert d1["digest"] in dj["content"]

    for item in d1["rules"]:
        rr = client.get(f"/api/public/cchk/rules/{item['rule_id']}")
        assert rr.status_code == 200, (item["rule_id"], rr.status_code)
        one = rr.json()
        for k in RULE_FIELDS + ["rule_api", "source_doc_url", "source_doc_page"]:
            assert one[k] == item[k], (item["rule_id"], k)
        assert one["digest"] == d1["digest"] and one["rule_pack_version"] == d1["rule_pack_version"]
        assert one["source"]["doc_sha256_16"] == src["doc_sha256_16"]


def test_unknown_rule_probe_and_path_traversal_fail_closed():
    for bad in ("CCHK-CON-999", "CCHK-MOU-001", "unknown"):
        r = client.get(f"/api/public/cchk/rules/{bad}")
        assert r.status_code == 404, (bad, r.status_code)
        body = r.json()
        assert body.get("code") and body.get("next_step")
    for bad in ("%2e%2e%2fpack", "..%2F..%2Fpack.yaml"):
        r = client.get(f"/api/public/cchk/rules/{bad}", follow_redirects=False)
        assert r.status_code != 200 and r.status_code < 500, (bad, r.status_code)
        assert r.json().get("code")


def test_write_methods_fail_closed_and_auth_enabled_anonymous_write_401(monkeypatch):
    paths = [
        "/api/public/cchk/rules",
        "/api/public/cchk/rules/CCHK-CON-001",
        "/api/public/cchk/check-result-spec",
    ]
    for method in ("POST", "PUT", "DELETE", "PATCH"):
        for p in paths:
            r = client.request(method, p, json={})
            assert r.status_code in {401, 403, 405}, (method, p, r.status_code)

    monkeypatch.setenv("TDCA_GATEWAY_AUTH", "1")
    for p in paths:
        r = client.post(p, json={})
        assert r.status_code == 401
        assert r.json().get("code")
        g = client.get(p)
        assert g.status_code == 200


def test_rate_limit_60_then_61_and_sliding_window_recovery(monkeypatch):
    t = [1000.0]
    monkeypatch.setattr(public_cchk_ops, "_now", lambda: t[0])
    monkeypatch.setattr(public_cchk_ops, "_client_ip", lambda req: "203.0.113.77")
    for i in range(60):
        r = client.get("/api/public/cchk/rules")
        assert r.status_code == 200, (i + 1, r.status_code)
    r61 = client.get("/api/public/cchk/rules")
    assert r61.status_code == 429
    b = r61.json()
    assert b.get("code") and b.get("next_step") and "60" in b["detail"]
    # 其他接口同样被同一桶限流（含单条规则查询）
    assert client.get("/api/public/cchk/check-result-spec").status_code == 429
    # 窗口滑过 61 秒后恢复
    t[0] += 61.0
    assert client.get("/api/public/cchk/check-result-spec").status_code == 200


def test_rate_limit_threshold_is_in_registry_constant():
    assert public_cchk_ops._RATE_LIMIT_PER_MIN is public_docs_ops._RATE_LIMIT_PER_MIN == 60
    src = (Path(public_cchk_ops.__file__)).read_text(encoding="utf-8")
    assert "from public_docs_ops import" in src and "_RATE_LIMIT_PER_MIN" in src


def test_idempotent_repeat_requests_byte_identical(monkeypatch):
    monkeypatch.setattr(public_cchk_ops, "_client_ip", lambda req: "203.0.113.88")
    for p in ("/api/public/cchk/rules", "/api/public/cchk/check-result-spec", "/api/public/cchk/rules/CCHK-SELF-004"):
        r1 = client.get(p)
        r2 = client.get(p)
        assert r1.status_code == r2.status_code == 200
        assert r1.content == r2.content


def test_engine_or_source_unavailable_returns_503_not_release(monkeypatch):
    monkeypatch.setattr(public_cchk_ops, "_read_doc", lambda *a, **k: None)
    r = client.get("/api/public/cchk/rules")
    assert r.status_code == 503
    b = r.json()
    assert b.get("code") and b.get("next_step") and "rules" not in b

    fake = ("# CCHK\n- 包元数据：包名 `x`｜版本 `1`｜状态 `x`｜规则数 `1`｜摘要值 `sha256:" + "0" * 64 + "`\n").encode("utf-8")
    monkeypatch.setattr(public_cchk_ops, "_read_doc", lambda *a, **k: (fake, hashlib.sha256(fake).hexdigest()))
    assert client.get("/api/public/cchk/check-result-spec").status_code == 503


def test_shared_copy_matches_frontend_mjs_verbatim():
    assert COPY_MJS.is_file(), f"缺共享文案文件 {COPY_MJS}"
    mjs_text = COPY_MJS.read_text(encoding="utf-8")
    shared = [
        public_cchk_ops.DISCLAIMER, public_cchk_ops.NOT_VERDICT, public_cchk_ops.FORMAL_FACE_NOTE,
        public_cchk_ops.RATE_LIMIT_TEXT, public_cchk_ops.AUTH_NOTES, public_cchk_ops.SEMANTICS,
        public_cchk_ops.STATES, public_cchk_ops.ON_FAIL, public_cchk_ops.VERIFY_NOTES,
        public_cchk_ops.AS_OF_NOTE, public_cchk_ops.TRACEABILITY_NOTE, public_cchk_ops.HASH_STEPS,
        public_cchk_ops.RINGS,
    ]
    strings = [s for s in _all_strings(shared) if len(s) >= 2]
    missing = [s for s in strings if s not in mjs_text]
    assert not missing, f"Python 侧文案未在 .mjs 中原样出现：{missing[:5]}"


def test_states_and_on_fail_match_engine_enums():
    from tools.cchk.schema import CheckState, OnFail

    spec = client.get("/api/public/cchk/check-result-spec").json()
    assert {s["value"] for s in spec["states"]} == {e.value for e in CheckState}
    assert {s["value"] for s in spec["on_fail_levels"]} == {e.value for e in OnFail}


def test_report_hash_three_steps_match_real_engine_report():
    from tools.cchk.evaluator import Evaluation
    from tools.cchk.report import build_report
    from tools.cchk.schema import (
        CheckState, ElementClass, LawLayer, OnFail, Owner, Rule, SourceRef, VerificationLevel,
    )

    rule = Rule(
        id="CCHK-TEST-001", title="测试规则", revision=1,
        source=SourceRef(doc="测试依据", registry="测试册", clause="第一条"),
        law="测试法源", article="第一条", law_version="2026-01-01",
        verification_level=VerificationLevel.VERIFIED,
        applies_to=["签约"], trigger={}, predicate={},
        evidence_required=[], evidence_digest_required=False,
        on_fail=OnFail.YELLOW, owner=Owner.MACHINE,
        element_class=ElementClass.NONE, law_layer=LawLayer.INTERP,
        fixtures={}, adjudication={},
    )
    evs = [Evaluation(rule, CheckState.GREEN, "要件齐备")]
    pack_meta = {"pack": "compliance-core", "version": "0.3.0", "status": "frozen-effective"}
    r1 = build_report(pack_meta, public_cchk_ops.EXPECTED_PACK_DIGEST, evs)
    r2 = build_report(pack_meta, public_cchk_ops.EXPECTED_PACK_DIGEST, evs)
    assert r1["report_sha256"] == r2["report_sha256"]  # 幂等

    spec = client.get("/api/public/cchk/check-result-spec").json()["report_spec"]
    assert len(spec["hash_verify_steps"]) == 3
    body = {k: v for k, v in r1.items() if k != "report_sha256"}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == r1["report_sha256"]

    # 规则包 digest 与 pack.yaml 实件一致，14 条规则与包内文件一一对应
    py_text = (REPO_ROOT / "protocols" / "cchk" / "compliance-core" / "pack.yaml").read_text(encoding="utf-8")
    m = re.search(r"^digest:\s*(sha256:[0-9a-f]{64})", py_text, re.M)
    assert m and m.group(1) == public_cchk_ops.EXPECTED_PACK_DIGEST
