# -*- coding: utf-8 -*-
"""CONTRACTFIX-003：鉴权声明、智能体入口与公开面三键的静态回归。"""
from __future__ import annotations

import json
from pathlib import Path

GW_ROOT = Path(__file__).resolve().parents[1]
SITE = GW_ROOT.parents[1] / "tdca-site"
CONTRACTS = json.loads((SITE / "docs/site/openapi-contracts.json").read_text(encoding="utf-8"))
OPENAPI = json.loads((SITE / "public/openapi.json").read_text(encoding="utf-8"))
AGENT = json.loads((SITE / "public/.well-known/agent.json").read_text(encoding="utf-8"))

FACE = {
    "permission": "公开（匿名可用）",
    "data_source": "TDCA-STD-L1SI212-CONSUMER-FACE-001",
    "schema_version": "TDCA-API-SHAPE-STANDARD-001/V1.0",
}
AUTH10 = {
    "get /api/public/registrations/{record_id}/evidence",
    "get /api/v1/delegation/entry",
    "get /api/v1/delegation/owner-cards",
    "get /api/v1/delegation/owner-cards/{card_id}",
    "get /api/v1/delegation/state",
    "post /api/v1/delegation/owner-cards",
    "post /api/v1/delegation/owner-cards/{card_id}/amend",
    "post /api/v1/delegation/grant",
    "post /api/v1/delegation/revoke",
    "post /api/v1/delegation/verdict",
}
NEED23 = {
    "get /api/public/cchk/rules",
    "get /api/public/docs/regulation/%E4%B8%9A%E5%8A%A1%E7%AB%AF%E8%8A%82%E7%82%B9%E6%8E%A5%E5%85%A5%E4%B8%8E%E5%90%8C%E6%9E%84%E5%A5%91%E7%BA%A6%E6%9D%A1%E4%BE%8B%EF%BC%88%E6%9C%BA%E8%AF%BB%E7%89%88%C2%B7%E5%AF%B9%E5%A4%96%E5%85%AC%E5%BC%80%E7%89%88%C2%B7V1.0%EF%BC%89",
    "get /api/site/error-reports/count",
    "get /api/v1/acceptance/verdicts",
    "get /api/v1/assets/five-orders",
    "get /api/v1/attestation/history",
    "get /api/v1/attestation/queue",
    "get /api/v1/audit/chain-public",
    "get /api/v1/audit/ledger-public",
    "get /api/v1/clue-pool/count",
    "get /api/v1/formal/conclusion/catalog",
    "get /api/v1/governance/baseline",
    "get /api/v1/health",
    "get /api/v1/knowledge/terms",
    "get /api/v1/library/{family}",
    "get /api/v1/library/{family}/{slug}",
    "get /api/v1/market-admin/public/listings",
    "get /api/v1/market-sim/chains",
    "get /api/v1/notifier/mrcr-status",
    "get /api/v1/regulations/index",
    "get /api/v1/sandbox/sea-status",
    "get /api/v1/three-state/negative-space",
    "get /api/v1/three-state/sandbox",
}
ALREADY4 = {
    "get /api/public/docs/{family}",
    "get /api/public/registrations",
    "get /api/v1/announcements/list",
    "get /api/v1/library/families",
}
ORIGINAL11 = [
    "https://tdca.com.cn/api/v1/health",
    "https://tdca.com.cn/api/v1/announcements/list",
    "https://tdca.com.cn/api/v1/attestation/queue",
    "https://tdca.com.cn/api/v1/attestation/history",
    "https://tdca.com.cn/api/v1/knowledge/terms",
    "https://tdca.com.cn/api/v1/audit/ledger-public",
    "https://tdca.com.cn/api/v1/sandbox/sea-status",
    "https://tdca.com.cn/api/v1/assets/five-orders",
    "https://tdca.com.cn/api/v1/notifier/mrcr-status",
    "https://tdca.com.cn/api/v1/library/families",
    "https://tdca.com.cn/api/v1/governance/baseline",
]
ADDED17 = [
    "https://tdca.com.cn/api/public/cchk/rules",
    "https://tdca.com.cn/api/public/docs/regulation",
    "https://tdca.com.cn/api/public/docs/regulation/%E4%B8%9A%E5%8A%A1%E7%AB%AF%E8%8A%82%E7%82%B9%E6%8E%A5%E5%85%A5%E4%B8%8E%E5%90%8C%E6%9E%84%E5%A5%91%E7%BA%A6%E6%9D%A1%E4%BE%8B%EF%BC%88%E6%9C%BA%E8%AF%BB%E7%89%88%C2%B7%E5%AF%B9%E5%A4%96%E5%85%AC%E5%BC%80%E7%89%88%C2%B7V1.0%EF%BC%89",
    "https://tdca.com.cn/api/public/registrations",
    "https://tdca.com.cn/api/site/error-reports/count",
    "https://tdca.com.cn/api/v1/acceptance/verdicts",
    "https://tdca.com.cn/api/v1/audit/chain-public",
    "https://tdca.com.cn/api/v1/clue-pool/count",
    "https://tdca.com.cn/api/v1/dual-channel",
    "https://tdca.com.cn/api/v1/formal/conclusion/catalog",
    "https://tdca.com.cn/api/v1/library/cop-library",
    "https://tdca.com.cn/api/v1/library/cop-library/01",
    "https://tdca.com.cn/api/v1/market-admin/public/listings",
    "https://tdca.com.cn/api/v1/market-sim/chains",
    "https://tdca.com.cn/api/v1/regulations/index",
    "https://tdca.com.cn/api/v1/three-state/negative-space",
    "https://tdca.com.cn/api/v1/three-state/sandbox",
]


def _operations(doc: dict) -> dict:
    return {
        f"{method} {path}": operation
        for path, path_item in doc["paths"].items()
        for method, operation in path_item.items()
        if method in {"get", "post", "put", "patch", "delete"}
    }


def test_login_session_scheme_and_exactly_ten_secured_operations():
    assert OPENAPI["components"]["securitySchemes"] == {
        "LoginSession": {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": "登录后取得的 TDCA-SES- 会话值，原样置于 Authorization 请求头；不加 Bearer 前缀。匿名请求返回 401。",
        }
    }
    operations = _operations(OPENAPI)
    secured = {key for key, operation in operations.items() if "security" in operation}
    assert secured == AUTH10
    for key in AUTH10:
        assert operations[key]["security"] == [{"LoginSession": []}]
        assert "匿名只读" not in operations[key]["responses"]["200"]["description"]


def test_agent_public_read_preserves_eleven_and_appends_seventeen():
    actual = AGENT["endpoints"]["public_read"]
    assert actual[:11] == ORIGINAL11
    assert actual[11:] == ADDED17
    assert len(actual) == len(set(actual)) == 28
    assert "https://tdca.com.cn/api/v1/clue-pool" not in actual
    assert not any(url.endswith("/error-reports") for url in actual)


def test_twenty_three_contracts_and_existing_four_have_exact_face():
    assert len(NEED23) == 23
    for key in NEED23 | ALREADY4:
        operation = CONTRACTS["operations"][key]
        assert {k: operation["example"].get(k) for k in FACE} == FACE
        schema_name = operation["responseRef"].rsplit("/", 1)[-1]
        schema = CONTRACTS["components"]["schemas"][schema_name]
        assert schema["type"] == "object"
        assert all(schema["properties"][k] == {"type": "string"} for k in FACE)
        assert not any(k in schema.get("required", []) for k in FACE)


def test_dual_channel_remains_array_without_face_keys():
    key = "get /api/v1/dual-channel"
    operation = CONTRACTS["operations"][key]
    assert isinstance(operation["example"], list)
    schema_name = operation["responseRef"].rsplit("/", 1)[-1]
    schema = CONTRACTS["components"]["schemas"][schema_name]
    assert schema["type"] == "array"
    assert "properties" not in schema
