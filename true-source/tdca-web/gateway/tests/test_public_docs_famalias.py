# -*- coding: utf-8 -*-
"""FAMALIAS-001：/api/public/docs 族名口径修复核验（别名归一／新两族／分页）。

说明：regulation/cop-library 白名单键为站上净名（仓内存原名，经 V2 产线桥接），
本地检出不可全读；故别名/分页逻辑以 monkeypatch _read_doc 直测路由层
（磁盘读取为既有未动行为，本面改动不含之）。"""

import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import public_docs_ops  # noqa: E402


def _client():
    from fastapi.testclient import TestClient
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(public_docs_ops.router)
    return TestClient(app)


def _patch_reader(monkeypatch):
    def _fake(filename, family=None):
        raw = ("# " + filename).encode("utf-8")
        return raw, hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(public_docs_ops, "_read_doc", _fake)


def test_alias_whitepaper_to_whitepapers(monkeypatch):
    _patch_reader(monkeypatch)
    r = _client().get("/api/public/docs/whitepaper")
    assert r.status_code == 200
    body = r.json()
    assert body["family"] == "whitepapers"
    assert body["count"] == 3


def test_alias_paper_to_papers(monkeypatch):
    _patch_reader(monkeypatch)
    r = _client().get("/api/public/docs/paper")
    assert r.status_code == 200
    body = r.json()
    assert body["family"] == "papers"
    assert body["count"] == 35


def test_alias_regulations_variant(monkeypatch):
    _patch_reader(monkeypatch)
    r = _client().get("/api/public/docs/regulations")
    assert r.status_code == 200
    body = r.json()
    assert body["family"] == "regulation"
    assert body["count"] == 86


def test_family_laws_new():
    # laws/law-notes 仓内原名=白名单键，可直读真件
    r = _client().get("/api/public/docs/laws")
    assert r.status_code == 200
    body = r.json()
    assert body["family"] == "laws"
    assert body["count"] == 3
    assert body["source"].startswith("docs/laws")
    slugs = [d["slug"] for d in body["documents"]]
    assert any("TDCA-LAW-CONST-12-18" in s for s in slugs)


def test_family_law_notes_new():
    r = _client().get("/api/public/docs/law-notes")
    assert r.status_code == 200
    body = r.json()
    assert body["family"] == "law-notes"
    assert body["count"] == 5


def test_alias_applies_to_slug_route():
    r = _client().get("/api/public/docs/whitepaper/TDCA-COG-WP-001")
    assert r.status_code == 200
    assert "content" in r.json()


def test_terms_still_404_pending_ingest():
    # terms 未随本批立族：库报 active 件在仓未入站，停手报（本测试固化该现状）
    r = _client().get("/api/public/docs/terms")
    assert r.status_code == 404


def test_weekly_still_404_no_counterpart():
    r = _client().get("/api/public/docs/weekly")
    assert r.status_code == 404


def test_pagination_cop_library(monkeypatch):
    _patch_reader(monkeypatch)
    c = _client()
    r_all = c.get("/api/public/docs/cop-library")
    assert r_all.status_code == 200
    total = r_all.json()["count"]
    assert "limit" not in r_all.json()  # 默认形态零变化
    r_page = c.get("/api/public/docs/cop-library?limit=2&offset=1")
    assert r_page.status_code == 200
    body = r_page.json()
    assert body["total"] == total
    assert body["limit"] == 2
    assert body["offset"] == 1
    assert body["count"] == 2
    assert len(body["documents"]) == 2


def test_pagination_offset_beyond(monkeypatch):
    _patch_reader(monkeypatch)
    r = _client().get("/api/public/docs/regulation?limit=10&offset=500")
    body = r.json()
    assert body["total"] == 86
    assert body["count"] == 0
    assert body["documents"] == []


def test_pagination_bad_params_fall_back_full(monkeypatch):
    _patch_reader(monkeypatch)
    r = _client().get("/api/public/docs/laws?limit=abc")
    assert r.status_code == 200
    body = r.json()
    assert "limit" not in body  # 非法参数回默认整单
    assert body["count"] == 3
