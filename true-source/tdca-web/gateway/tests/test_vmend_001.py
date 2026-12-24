# -*- coding: utf-8 -*-
"""VMEND-001：三族既有 documents 条目追加真实仓端提交号。"""
import re

from fastapi.testclient import TestClient

from app import app
import public_docs_ops


client = TestClient(app)
_LEGACY_KEYS = ["family", "slug", "filename", "display_name", "version",
                "bytes", "sha256", "sha256_16"]


def test_three_family_entries_carry_repo_commit(tmp_path, monkeypatch):
    """只加一键：旧键序不动，三族 3＋35＋101＝139 件全部带号。"""
    d = tmp_path / "public-docs"
    d.mkdir()
    for family in ("whitepapers", "papers", "regulation"):
        for name in public_docs_ops._PUBLIC_DOCS[family]:
            p = d / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(f"版本: **V1.0-TEST**\n{family}/{name}\n".encode("utf-8"))
    monkeypatch.setenv("TDCA_PUBLIC_DOCS_DIR", str(d))
    expected_counts = {"whitepapers": 3, "papers": 35, "regulation": 101}
    v_numerator = 0
    v_denominator = 0
    try:
        for family, expected_count in expected_counts.items():
            public_docs_ops._hits.clear()
            r = client.get(f"/api/public/docs/{family}")
            assert r.status_code == 200, r.text[:300]
            docs = r.json()["documents"]
            assert len(docs) == expected_count
            assert r.json()["count"] == expected_count
            for e in docs:
                tail = (["effective_status", "effective_source"]
                        if family == "regulation" else [])
                assert list(e.keys()) == _LEGACY_KEYS + tail + ["repo_commit"]
                expected = public_docs_ops._DOC_REPO_COMMITS[(family, e["filename"])]
                assert e["repo_commit"] == expected
                assert re.fullmatch(r"[0-9a-f]{40}", e["repo_commit"])
                v_numerator += bool(e["repo_commit"])
                v_denominator += 1
    finally:
        public_docs_ops._hits.clear()
    assert (v_numerator, v_denominator) == (139, 139)


def test_vmend_does_not_add_public_mapping_route():
    """甲案只改既有条目：不得借本批新增公开对照表端点。"""
    paths = app.openapi()["paths"]
    assert "/api/public/docs/{family}" in paths
    assert not any("commit" in p.lower() and "docs" in p.lower() for p in paths)
