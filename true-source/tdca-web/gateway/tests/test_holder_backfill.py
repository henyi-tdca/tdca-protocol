# -*- coding: utf-8 -*-
"""RIGHTHOLDER-002 权利人全称补记通道测试（POST /api/v1/ownership/holder-backfill）。

验收映射（TDCA-HANDOFF-EXEC-L1SI251-RIGHTHOLDER-002 回报项 3/5/6）：
  ① 鉴权：匿名 401（须登录写权限）
  ② 空→有：补记成功＋NCA 链留痕（action=OWNERSHIP_HOLDER_BACKFILL·
    artifact_path=ownership:{record_id}·空→有分支 handshake_id 为 None）
  ③ 旧→新：changed=True＋previous_present=True＋旧值经 handshake_id 入链
  ④ 幂等：同值再补 changed=False 且不重复写链
  ⑤ cancelled 409；域外值/简写 400 fail-closed
  ⑥ 正向：登录态 /query/{id} 可读 rights_holder_full；
     负向：匿名登记公开面（/api/public/registrations*）响应不含该字段
"""
import json

import pytest
from fastapi.testclient import TestClient

import api_v1
from app import app
from db import get_session, get_sessionmaker
from db import models as M

client = TestClient(app)

_PW = "RH2-pass-2026"
H1 = "恒益场景（厦门）数字经济研究院"
H2 = "思为函数智能科技有限公司"


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    api_v1._register_hits.clear()
    yield
    api_v1._register_hits.clear()


def _auth(uname):
    client.post("/api/v1/auth/register", json={
        "username": uname, "password": _PW,
        "agree_contract": True, "contract_version": "V1.0"})
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": _PW})
    assert r.status_code == 200, r.text[:200]
    return {"Authorization": r.json()["data"]["token"]}


def _register(h, uname):
    r = client.post("/api/v1/ownership/register", json={
        "work_title": f"补记样例《{uname}》", "owner_ref": f"did:tdca:{uname}",
        "source_lineage": "agent-001 × 场景写生 × 2026-12", "evidence": "测试依据-RH2",
        "jurisdiction_branch": "unspecified", "scene": ""}, headers=h)
    assert r.status_code == 201, r.text[:200]
    return r.json()["data"]["record_id"]


def _chain_rows(record_id):
    with get_session() as s:
        return (s.query(M.NcaChain)
                .filter(M.NcaChain.artifact_path == f"ownership:{record_id}")
                .order_by(M.NcaChain.ts).all())


def test_anonymous_401():
    r = client.post("/api/v1/ownership/holder-backfill",
                    json={"record_id": "OR-x", "rights_holder_full": H1})
    assert r.status_code == 401, r.text[:200]


def test_empty_to_set_and_chain():
    h = _auth("rh2backfill01")
    rid = _register(h, "rh2backfill01")
    r = client.post("/api/v1/ownership/holder-backfill",
                    json={"record_id": rid, "rights_holder_full": H1}, headers=h)
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    assert d["changed"] is True and d["previous_present"] is False
    assert d["rights_holder_full"] == H1 and d["nca_ref"].startswith("NCA-")
    rows = _chain_rows(rid)
    bf = [e for e in rows if e.action == "OWNERSHIP_HOLDER_BACKFILL"]
    assert len(bf) == 1, [(e.action, e.handshake_id) for e in rows]
    assert bf[0].artifact_path == f"ownership:{rid}"
    assert bf[0].handshake_id is None  # basis: 空→有无旧值，⛔ 造值（C-2 无源 null）
    # 库内落值复核
    with get_session() as s:
        row = s.get(M.OwnershipRecord, rid)
    assert row.rights_holder_full == H1
    assert row.owner_ref == f"did:tdca:rh2backfill01"  # basis: 硬约束 1 ⛔ 动 owner_ref


def test_old_to_new_keeps_old_in_chain():
    h = _auth("rh2backfill02")
    rid = _register(h, "rh2backfill02")
    client.post("/api/v1/ownership/holder-backfill",
                json={"record_id": rid, "rights_holder_full": H1}, headers=h)
    r = client.post("/api/v1/ownership/holder-backfill",
                    json={"record_id": rid, "rights_holder_full": H2}, headers=h)
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    assert d["changed"] is True and d["previous_present"] is True
    rows = _chain_rows(rid)
    bf = [e for e in rows if e.action == "OWNERSHIP_HOLDER_BACKFILL"]
    assert len(bf) == 2, [(e.action, e.handshake_id) for e in rows]
    assert bf[-1].handshake_id == f"prev_holder={H1}"  # basis: 令 B 段旧值入链
    with get_session() as s:
        row = s.get(M.OwnershipRecord, rid)
    assert row.rights_holder_full == H2


def test_idempotent_same_value_no_extra_chain():
    h = _auth("rh2backfill03")
    rid = _register(h, "rh2backfill03")
    client.post("/api/v1/ownership/holder-backfill",
                json={"record_id": rid, "rights_holder_full": H1}, headers=h)
    n_before = len([e for e in _chain_rows(rid)
                    if e.action == "OWNERSHIP_HOLDER_BACKFILL"])
    r = client.post("/api/v1/ownership/holder-backfill",
                    json={"record_id": rid, "rights_holder_full": H1}, headers=h)
    assert r.status_code == 200, r.text[:200]
    assert r.json()["data"]["changed"] is False
    n_after = len([e for e in _chain_rows(rid)
                   if e.action == "OWNERSHIP_HOLDER_BACKFILL"])
    assert n_after == n_before  # basis: 幂等，⛔ 同值重复写链


def test_cancelled_409_and_unknown_404():
    h = _auth("rh2backfill04")
    rid = _register(h, "rh2backfill04")
    r = client.post("/api/v1/ownership/cancel",
                    json={"record_id": rid, "note": "协作终结"}, headers=h)
    assert r.status_code == 200, r.text[:200]
    r = client.post("/api/v1/ownership/holder-backfill",
                    json={"record_id": rid, "rights_holder_full": H1}, headers=h)
    assert r.status_code == 409, r.text[:200]
    r = client.post("/api/v1/ownership/holder-backfill",
                    json={"record_id": "OR-none99999", "rights_holder_full": H1},
                    headers=h)
    assert r.status_code == 404, r.text[:200]


def test_value_domain_400():
    h = _auth("rh2backfill05")
    rid = _register(h, "rh2backfill05")
    for bad in ("恒益研究院", "张三", "思为函数", "", "已登记",
                "思为函数智能科技有限公司（筹）"):
        r = client.post("/api/v1/ownership/holder-backfill",
                        json={"record_id": rid, "rights_holder_full": bad},
                        headers=h)
        assert r.status_code == 400, (bad, r.text[:200])
    with get_session() as s:
        row = s.get(M.OwnershipRecord, rid)
    assert row.rights_holder_full is None  # basis: 全部 fail-closed，⛔ 半成品落库


def test_login_detail_readable_anonymous_absent(tmp_path, monkeypatch):
    """正向：登录态 /query/{id} 可读 rights_holder_full；负向：匿名公开面无该字段。"""
    h = _auth("rh2backfill06")
    rid = _register(h, "rh2backfill06")
    client.post("/api/v1/ownership/holder-backfill",
                json={"record_id": rid, "rights_holder_full": H1}, headers=h)
    r = client.get(f"/api/v1/ownership/query/{rid}", headers=h)
    assert r.status_code == 200, r.text[:200]
    rec = r.json()["data"]["record"]
    assert rec["rights_holder_full"] == H1  # basis: 令段C 正向回读
    r = client.get("/api/v1/ownership/query", headers=h)
    assert r.status_code == 200
    assert any(x.get("rights_holder_full") == H1
               for x in r.json()["data"]["records"])
    # 负向：匿名登记公开面——临时库建带 rights_holder_full 列且已补记之行，
    # 实读列表/详页/证据面响应体仍须不含该字段（显式列清单天然不带出）。
    import sqlite3
    import registrations_public_ops
    db = tmp_path / "tdca.db"
    conn = sqlite3.connect(db)
    conn.execute("""CREATE TABLE ownership_records (
        record_id TEXT PRIMARY KEY, work_title TEXT, owner_ref TEXT,
        expression_form TEXT, jurisdiction_branch TEXT, source_lineage TEXT,
        scene TEXT, status TEXT, note TEXT, nca_ref TEXT,
        created_at TEXT, updated_at TEXT, rights_holder_full TEXT)""")
    conn.execute("""CREATE TABLE nca_chain (
        nca_id TEXT PRIMARY KEY, prev_nca TEXT, ts TEXT,
        rec_hash TEXT, prev_hash TEXT)""")
    conn.execute(
        "INSERT INTO ownership_records (record_id, work_title, owner_ref,"
        " expression_form, jurisdiction_branch, source_lineage, scene, status,"
        " note, nca_ref, created_at, updated_at, rights_holder_full)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("OR-G7-00CC00DD", "公开面负向样例", "owner-y", "md", "cn",
         "tdca-protocol/docs/cop-library/y.md", "", "registered",
         "样例备注", "NCA-WEB-ccdd0011",
         "2026-12-13T00:00:00+08:00", "2026-12-13T00:00:00+08:00", H1))
    conn.commit()
    conn.close()
    monkeypatch.setattr(registrations_public_ops, "_DB", str(db))
    for url in ("/api/public/registrations",
                "/api/public/registrations/OR-G7-00CC00DD"):
        resp = client.get(url)
        assert resp.status_code == 200, (url, resp.text[:200])
        assert "rights_holder_full" not in resp.text  # basis: 硬约束 3 匿名面⛔返回
    # 证据面（登录态）同样不得带出该字段
    resp = client.get("/api/public/registrations/OR-G7-00CC00DD/evidence", headers=h)
    assert resp.status_code == 200, resp.text[:200]
    assert "rights_holder_full" not in resp.text
