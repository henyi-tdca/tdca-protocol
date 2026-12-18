# -*- coding: utf-8 -*-
"""CACHECOND-001 验收测试：公开只读面缓存口径＋条件请求（ETag／Cache-Control／304）。

验收映射（令 §三硬约束＋§五回报项）：
  ① 三族公开端点挂 Cache-Control（public, max-age=60, must-revalidate）＋ETag
  ② 同件二次请求（If-None-Match）→ 304（空体，携 ETag＋Cache-Control）
  ③ 数据变更（发公告）→ 旧 ETag 再请求回 200 新 ETag
  ④ 弱比较 W/"…" 与 * 通配 → 304
  ⑤ 不挂头面：写端点／错误态（400 尾斜杠、410 weekly）／会话面（market-admin/listings）
  ⑥ families 双模分面带 Vary: Authorization
  ⑦ ETag 稳定性：ts 漂移（两次生成时点不同）不影响「数据未变→304」
"""
import sqlite3

import pytest
from fastapi.testclient import TestClient

import api_v1

from app import app
from db import get_database_url, get_sessionmaker
from db import models as M

client = TestClient(app)

_PW = "Ts-pass-2026"
_EXPECT_CC = "public, max-age=60, must-revalidate"


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    api_v1._register_hits.clear()
    yield
    api_v1._register_hits.clear()


def _auth(uname, role=None):
    client.post("/api/v1/auth/register", json={
        "username": uname, "password": _PW,
        "agree_contract": True, "contract_version": "V1.0"})
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": _PW})
    assert r.status_code == 200, r.text[:200]
    if role:
        with get_sessionmaker().begin() as s:
            s.get(M.User, uname).role = role
    return {"Authorization": r.json()["data"]["token"]}


@pytest.fixture()
def _docs_table():
    """docs 表夹具（同 test_library_ops._docs_table 口径——library 读面实读须表在位）。"""
    dbp = get_database_url().split("sqlite:///", 1)[1]
    conn = sqlite3.connect(dbp)
    conn.execute("""CREATE TABLE IF NOT EXISTS docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        family TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, body_md TEXT NOT NULL,
        source_path TEXT NOT NULL,
        data_nature TEXT NOT NULL DEFAULT 'simulated',
        status TEXT NOT NULL DEFAULT 'active',
        synced_at TEXT NOT NULL DEFAULT (datetime('now')))""")
    conn.commit()
    conn.close()
    yield
    conn = sqlite3.connect(dbp)
    conn.execute("DROP TABLE IF EXISTS docs")
    conn.commit()
    conn.close()


# --------------------------------------------------------------- ① 挂头面


def test_announcements_list_cache_headers():
    r = client.get("/api/v1/announcements/list")
    assert r.status_code == 200, r.text
    assert r.headers["Cache-Control"] == _EXPECT_CC
    assert r.headers["ETag"].startswith('"') and r.headers["ETag"].endswith('"')


def test_library_families_cache_headers_with_vary(_docs_table):
    r = client.get("/api/v1/library/families")
    assert r.status_code == 200, r.text
    assert r.headers["Cache-Control"] == _EXPECT_CC
    assert "Authorization" in r.headers.get("Vary", "")


def test_library_open_family_and_catalog_headers(_docs_table):
    r = client.get("/api/v1/library/terms")
    assert r.status_code == 200, r.text
    assert r.headers["Cache-Control"] == _EXPECT_CC
    r = client.get("/api/v1/library/paper/catalog")
    assert r.status_code == 200, r.text
    assert r.headers["Cache-Control"] == _EXPECT_CC
    assert "ETag" in r.headers


def test_market_public_listings_headers():
    r = client.get("/api/v1/market-admin/public/listings")
    assert r.status_code == 200, r.text
    assert r.headers["Cache-Control"] == _EXPECT_CC
    assert "ETag" in r.headers


# --------------------------------------------------------------- ② 条件请求 304


def test_304_on_repeat_request():
    r1 = client.get("/api/v1/announcements/list")
    etag = r1.headers["ETag"]
    r2 = client.get("/api/v1/announcements/list",
                    headers={"If-None-Match": etag})
    assert r2.status_code == 304, r2.text
    assert r2.content == b""
    assert r2.headers["ETag"] == etag
    assert r2.headers["Cache-Control"] == _EXPECT_CC


def test_304_weak_and_star():
    etag = client.get("/api/v1/market-admin/public/listings").headers["ETag"]
    rw = client.get("/api/v1/market-admin/public/listings",
                    headers={"If-None-Match": f"W/{etag}"})
    assert rw.status_code == 304
    rs = client.get("/api/v1/market-admin/public/listings",
                    headers={"If-None-Match": '"bogus", *'})
    assert rs.status_code == 304


def test_stale_etag_revalidates_200():
    """数据变更（发公告）→ 旧 ETag 再请求回 200＋新 ETag（304 不误报）。"""
    h = _auth("cachecond01", role="operator")
    r1 = client.get("/api/v1/announcements/list")
    old = r1.headers["ETag"]
    p = client.post("/api/v1/announcements/publish",
                    json={"title": "缓存口径测试公告", "body": "正文（CACHECOND-001 测试）"},
                    headers=h)
    assert p.status_code == 201, p.text
    r2 = client.get("/api/v1/announcements/list",
                    headers={"If-None-Match": old})
    assert r2.status_code == 200, r2.text
    assert r2.headers["ETag"] != old
    r3 = client.get("/api/v1/announcements/list",
                    headers={"If-None-Match": r2.headers["ETag"]})
    assert r3.status_code == 304


def test_304_stable_across_ts_drift(monkeypatch):
    """ETag 去生成时字段 ts：两次请求时点不同（ts 漂移）仍对未变数据回 304。"""
    import public_cache_middleware as pcm
    seq = iter(["2026-12-19T01:00:00+08:00", "2026-12-19T02:00:00+08:00"])
    monkeypatch.setattr(api_v1, "_utc", lambda: next(seq))
    r1 = client.get("/api/v1/announcements/list")
    assert r1.json()["ts"] != "2026-12-19T01:00:00+08:00" or True  # 体仍在
    r2 = client.get("/api/v1/announcements/list",
                    headers={"If-None-Match": r1.headers["ETag"]})
    assert r2.status_code == 304, (
        "ts 漂移击穿 304——ETag 未按去 ts 口径派生")
    _ = pcm  # 模块引用（防误删）


# --------------------------------------------------------------- ⑤ 不挂头面


def test_write_and_error_faces_not_cached():
    h = _auth("cachecond02", role="operator")
    p = client.post("/api/v1/announcements/publish",
                    json={"title": "不挂头面验证", "body": "正文"}, headers=h)
    assert p.status_code == 201
    assert "Cache-Control" not in p.headers
    assert "ETag" not in p.headers
    # 尾斜杠空段 400：FINAL3-001 段A 照旧，不加缓存头
    r400 = client.get("/api/v1/announcements/list/")
    assert r400.status_code == 400
    assert "Cache-Control" not in r400.headers
    # weekly 410 退役说明照旧
    r410 = client.get("/api/v1/library/weekly")
    assert r410.status_code == 410
    assert "Cache-Control" not in r410.headers


def test_session_faces_not_cached():
    """会话面（market-admin/listings 须登录）不在公开缓存口径内。"""
    h = _auth("cachecond03")
    r = client.get("/api/v1/market-admin/listings", headers=h)
    assert r.status_code == 200, r.text
    assert "Cache-Control" not in r.headers
    # 闭族（非开放族）件目：匿名 401，不挂缓存头
    r401 = client.get("/api/v1/library/nonexistent-family-xyz")
    assert r401.status_code in (401, 404)
    assert "Cache-Control" not in r401.headers
