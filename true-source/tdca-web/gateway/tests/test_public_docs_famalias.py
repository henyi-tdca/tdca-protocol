# -*- coding: utf-8 -*-
"""FAMALIAS-001-AMEND-1（L1SI245，2026-12-08）：S-0 回滚后现状固化核验。

边界（依 TDCA-HANDOFF-EXEC-L1SI245-FAMALIAS-001-AMEND-1 V1.2）：
- 前令「regulations/weekly 候选族」作废——库中无此两族（智库自造变体，⛔ 实现）；
- 乙类授权仅 whitepaper/paper 两写之路由层别名归一（⛔ 动件内族名字段、⛔ 改返回字段）；
- laws/law-notes 属丙类只报事实待判，本面维持 404；
- 分页属「报方案不实施」，query 参数一律不产生分页字段（默认形态一字不动）。

说明：regulation/cop-library 白名单键为站上净名（仓内存原名，经 V2 产线桥接），
本地检出不可全读；故别名逻辑以 monkeypatch _read_doc 直测路由层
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


def test_alias_map_scope_amend1():
    # AMEND-1 S-0：别名表仅乙类授权两写；regulations 变体随回滚撤除
    assert public_docs_ops._FAMILY_ROUTE_ALIASES == {"whitepaper": "whitepapers",
                                                     "paper": "papers"}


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


def test_regulations_variant_404_rolled_back():
    # AMEND-1 S-0：regulations 别名已撤——库中无此族，维持 fail-closed 404
    r = _client().get("/api/public/docs/regulations")
    assert r.status_code == 404


def test_laws_family_404_rolled_back():
    # 丙类只报事实待判：laws 未立族，404
    r = _client().get("/api/public/docs/laws")
    assert r.status_code == 404


def test_law_notes_family_404_rolled_back():
    # 丙类只报事实待判：law-notes 未立族，404
    r = _client().get("/api/public/docs/law-notes")
    assert r.status_code == 404


def test_alias_applies_to_slug_route():
    r = _client().get("/api/public/docs/whitepaper/TDCA-COG-WP-001")
    assert r.status_code == 200
    assert "content" in r.json()


def test_terms_still_404_pending_ingest():
    # terms 未随本批立族：库报 active 件在仓未入站，停手报（本测试固化该现状）
    r = _client().get("/api/public/docs/terms")
    assert r.status_code == 404


def test_weekly_404_no_counterpart():
    # AMEND-1：weekly 库中无对应族，维持 404
    r = _client().get("/api/public/docs/weekly")
    assert r.status_code == 404


def test_no_pagination_fields_default_or_query(monkeypatch):
    # AMEND-1 S-0：分页实现已撤——query 参数不产生任何分页字段，默认形态一字不动
    _patch_reader(monkeypatch)
    c = _client()
    r_all = c.get("/api/public/docs/cop-library")
    assert r_all.status_code == 200
    assert "limit" not in r_all.json()
    assert "offset" not in r_all.json()
    assert "total" not in r_all.json()
    r_q = c.get("/api/public/docs/cop-library?limit=2&offset=1")
    assert r_q.status_code == 200
    body = r_q.json()
    assert "limit" not in body
    assert "offset" not in body
    assert "total" not in body
    assert body["count"] == r_all.json()["count"]  # 整单照列，零行为变化
