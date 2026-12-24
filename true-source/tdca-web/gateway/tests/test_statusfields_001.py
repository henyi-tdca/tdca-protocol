# -*- coding: utf-8 -*-
"""STATUSFIELDS-001（L1SI265）机读生效态字段施工验收。

验收映射（施工令回报六项之回归面）：
  ① /api/public/docs（regulation 族）每件带 effective_status/effective_source 两键，
    取值限七档枚举，依据非空；
  ② 只加不改：既有键 family/slug/filename/display_name/version/bytes/sha256/sha256_16
    键名与键序逐字不变（新两键仅追加于尾部）；
  ③ /api/v1/regulations/index 生效态覆盖面 3 件→全量：effective_coverage
    total＝len(REGULATION_DOCS)＝documented＋missing；documents 内无 UNMARKED；
    missing_basis 逐件列名（无据者⛔ 补登、只报缺）；
  ④ 两键取值与唯一源 REG_DOC_STATUS 逐位一致（⛔ 端点层自写）。
"""
from fastapi.testclient import TestClient

from app import app
from reg_docs_manifest import REG_DOC_STATUS, REGULATION_DOCS

client = TestClient(app)

_ENUM = {"V1.0-FROZEN", "GUIDANCE", "EXTERNAL-CANDIDATE", "DRAFT",
         "NON-INSTITUTION", "SIGNOFF-BASIS", "UNMARKED"}
_LEGACY_KEYS = ["family", "slug", "filename", "display_name", "version",
                "bytes", "sha256", "sha256_16"]


def test_public_docs_regulation_entries_carry_status(tmp_path, monkeypatch):
    import public_docs_ops
    d = tmp_path / "docs" / "regulations"
    d.mkdir(parents=True)
    for name in public_docs_ops._PUBLIC_DOCS["regulation"]:
        (d / name).write_bytes(f"版本: **V1.0-TEST**\n占位 {name}\n".encode("utf-8"))
    monkeypatch.setenv("TDCA_PUBLIC_DOCS_DIR", str(d))
    public_docs_ops._hits.clear()
    try:
        r = client.get("/api/public/docs")
        assert r.status_code == 200, r.text[:200]
        docs = r.json()["documents"]
        assert len(docs) == len(REGULATION_DOCS)
        by_src = {f: (s, src) for f, s, src in REG_DOC_STATUS}
        for e in docs:
            # ② 只加不改：既有八键键名/键序不变；生效态两键保持原位，
            # VMEND-001 的 repo_commit 只追加在条目尾部。
            assert list(e.keys())[:8] == _LEGACY_KEYS
            assert list(e.keys())[8:] == ["effective_status", "effective_source", "repo_commit"]
            # ① 七档枚举＋依据非空
            assert e["effective_status"] in _ENUM
            assert e["effective_source"]
            # ④ 与唯一源逐位一致
            assert (e["effective_status"], e["effective_source"]) == \
                by_src[e["filename"]]
    finally:
        public_docs_ops._hits.clear()


def test_regulations_index_effective_coverage_full():
    r = client.get("/api/v1/regulations/index")
    assert r.status_code == 200, r.text[:200]
    cov = r.json()["data"]["effective_coverage"]
    total = len(REGULATION_DOCS)
    assert cov["total"] == total                      # 覆盖面 3 件→全量
    assert cov["documented"] + cov["missing"] == total
    assert len(cov["documents"]) == cov["documented"]
    assert len(cov["missing_basis"]) == cov["missing"]
    # ③ documents 内无 UNMARKED；每件三键齐备
    for e in cov["documents"]:
        assert set(e.keys()) == {"filename", "effective_status", "effective_source"}
        assert e["effective_status"] != "UNMARKED"
        assert e["effective_status"] in _ENUM
    # 名目三件节未被触碰（既有 consumers 兼容）
    assert {x["key"] for x in r.json()["data"]["regulations"]} == \
        {"template_auth", "registration_registry", "config_market"}
