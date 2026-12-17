# -*- coding: utf-8 -*-
"""OWNERNAME-001（L1SI257）权属目录公开面返回 rights_holder_full 测试。

覆盖回报面：
  ① 匿名目录每行须含 rights_holder_full（OWNERNAME-001 更正 RIGHTHOLDER-002
     「匿名面 ⛔ 返回」；创始人明示对外可查）
  ② 该字段仍受四条不公开负空间 fail-closed（命中禁项整行不列）
  ③ 记录级过滤（record_id）返回中该字段与明细面 /query 同值
  ④ 其余行字段（四字段面）零变动
"""
import pytest
from fastapi.testclient import TestClient

from app import app
from db import get_session
from db import models as M

client = TestClient(app)

_PW = "OWNchan-2026"
_SEQ = {"n": 0}


def _auth(uname: str | None = None) -> dict:
    if uname is None:
        _SEQ["n"] += 1
        uname = f"ownu{_SEQ['n']:03d}"
    r = client.post("/api/v1/auth/register",
                    json={"username": uname, "password": _PW,
                          "agree_contract": True, "contract_version": "V1.0"})
    assert r.status_code == 200, r.text[:200]
    r = client.post("/api/v1/auth/login",
                    json={"username": uname, "password": _PW})
    assert r.status_code == 200, r.text[:200]
    return {"Authorization": r.json()["data"]["token"]}


def _register(tag: str, holder: str | None, hdr: dict) -> str:
    body = {"work_title": f"作品-{tag}", "owner_ref": f"ref-{tag}",
            "source_lineage": f"谱系-{tag}", "evidence": f"依据-{tag}"}
    r = client.post("/api/v1/ownership/register", json=body, headers=hdr)
    assert r.status_code == 201, r.text[:200]
    rid = r.json()["data"]["record_id"]
    if holder is not None:
        r = client.post("/api/v1/ownership/holder-backfill",
                        json={"record_id": rid, "rights_holder_full": holder},
                        headers=hdr)
        assert r.status_code == 200, r.text[:200]
    return rid


_HOLDERS = ("恒益场景（厦门）数字经济研究院", "思为函数智能科技有限公司")


def test_catalog_returns_rights_holder_full_anonymous():
    """① 匿名目录每行带 rights_holder_full（已补记记录显全称）。"""
    hdr = _auth()
    rid = _register("catA", _HOLDERS[0], hdr)
    r = client.get("/api/v1/ownership/catalog",
                   params={"record_id": rid})
    assert r.status_code == 200, r.text[:200]
    items = r.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["rights_holder_full"] == _HOLDERS[0]
    # 四字段面零变动
    for k in ("权属信息", "授权信息", "授权状态", "登记态", "获取方式"):
        assert k in items[0]


def test_catalog_null_holder_shows_null_not_leak():
    """未补记记录该字段显 null（⛔ 造默认值）。"""
    hdr = _auth()
    rid = _register("catB", None, hdr)
    r = client.get("/api/v1/ownership/catalog",
                   params={"record_id": rid})
    items = r.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["rights_holder_full"] is None


def test_catalog_field_fail_closed_row_dropped():
    """② 命中四条不公开负空间之 holder 整行不列（fail-closed）。"""
    hdr = _auth()
    # 直接种一行 holder 带禁词（内部编号词面）——绕过 allowlist 走 DB 直写仅测试态可行
    with get_session() as s:
        now = "2026-12-17T00:00:00Z"
        s.add(M.OwnershipRecord(
            record_id="OR-ownname-neg1", work_title="负空间探针",
            owner_ref="ref-neg", source_lineage="谱系-neg",
            status="registered", rights_holder_full=" holder GSEQ-9999",
            data_provenance="simulated", created_at=now, updated_at=now))
        s.commit()
    r = client.get("/api/v1/ownership/catalog",
                   params={"record_id": "OR-ownname-neg1"})
    items = r.json()["data"]["items"]
    assert all(i["record_id"] != "OR-ownname-neg1" for i in items)


def test_catalog_value_matches_query_detail():
    """③ 目录面与登录态明细面同值。"""
    hdr = _auth()
    rid = _register("catC", _HOLDERS[1], hdr)
    c = client.get("/api/v1/ownership/catalog",
                   params={"record_id": rid}).json()["data"]["items"][0]
    q = client.get("/api/v1/ownership/query", headers=hdr).json()["data"]
    items = q["records"]
    row = [i for i in items if i["record_id"] == rid][0]
    assert c["rights_holder_full"] == row["rights_holder_full"] == _HOLDERS[1]
