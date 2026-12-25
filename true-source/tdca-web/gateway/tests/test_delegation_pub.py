# -*- coding: utf-8 -*-
"""PRIVDEL-PUB 九端点测试：匿名 401、登录全流程、隔离、append-only、净面与两表独立库。"""
import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import api_v1
from app import app
from delegation_pub_ops import DECLARATIONS

client = TestClient(app)

SIX_MARK_KEYS = {
    "institution_nature", "business_nature", "legal_effect",
    "external_subject", "external_verification", "ownership_truth",
}

NINE = [
    ("GET", "/api/v1/delegation/entry", None),
    ("POST", "/api/v1/delegation/owner-cards", {"have": {"items": []}}),
    ("GET", "/api/v1/delegation/owner-cards", None),
    ("GET", "/api/v1/delegation/owner-cards/OWNERCARD-000001", None),
    ("POST", "/api/v1/delegation/owner-cards/OWNERCARD-000001/amend", {"have": {"items": []}}),
    ("POST", "/api/v1/delegation/grant", {}),
    ("POST", "/api/v1/delegation/revoke", None),
    ("GET", "/api/v1/delegation/state", None),
    ("POST", "/api/v1/delegation/verdict", {"card_id": "OWNERCARD-000001", "intent_text": "场景登记 电子签名"}),
]


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch, tmp_path):
    monkeypatch.setenv("TDCA_PRIV_DEL_DB", str(tmp_path / "privdel_pub_test.sqlite3"))
    monkeypatch.setenv("TDCA_GATEWAY_AUTH", "1")
    api_v1._register_hits.clear()
    yield
    api_v1._register_hits.clear()


def _auth(prefix: str) -> dict:
    uname = f"{prefix}{os.urandom(3).hex()}"
    pw = "Pd-test-2026!"
    r = client.post("/api/v1/auth/register", json={
        "username": uname, "password": pw,
        "agree_contract": True, "contract_version": "V1.0"})
    assert r.status_code in (200, 201), r.text[:200]
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": pw})
    assert r.status_code == 200, r.text[:200]
    return {"Authorization": r.json()["data"]["token"]}


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(obj, list):
        for x in obj:
            yield from _walk_keys(x)


def _assert_clean_200(r):
    assert r.status_code == 200, r.text[:300]
    j = r.json()
    assert j["declarations"] == DECLARATIONS
    keys = set(_walk_keys(j))
    assert not (keys & SIX_MARK_KEYS), keys & SIX_MARK_KEYS
    assert "data_nature" not in keys
    assert "delegation_id" not in keys
    assert "actor_id" not in keys
    assert "labels" not in keys
    assert "footer" not in keys
    assert "next_step" not in keys
    blob = json.dumps(j, ensure_ascii=False)
    assert "SIM-CASE" not in blob
    assert "SIM-SUBJECT" not in blob
    return j


def test_01_nine_endpoints_anonymous_all_401():
    assert len(NINE) == 9
    for method, path, body in NINE:
        r = client.request(method, path, json=body) if method == "POST" else client.get(path)
        assert r.status_code == 401, (method, path, r.status_code, r.text)


def test_02_full_flow_four_classes_and_dry_run():
    h = _auth("pda")
    e = _assert_clean_200(client.get("/api/v1/delegation/entry", headers=h))
    assert e["has_active_delegation"] is False and e["rule_pack"]["rule_count"] == 14

    c = _assert_clean_200(client.post("/api/v1/delegation/owner-cards", headers=h, json={
        "have": {"items": []},
        "bounds": {"amount_cap": 100},
        "wish": {"accepts_mediation": True},
        "subject_id": "someone-else",
    }))
    assert c["card_id"].startswith("OWNERCARD-") and c["version"] == 1
    cid = c["card_id"]

    lst = _assert_clean_200(client.get("/api/v1/delegation/owner-cards", headers=h))
    assert len(lst["cards"]) == 1 and lst["cards"][0]["card_id"] == cid

    g = _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={
        "term_start": "2026-12-23T00:00:00+08:00", "term_end": "2027-12-23T00:00:00+08:00",
        "scopes": ["越范围事项"],
    }))
    assert g["event"] == "grant"
    assert client.post("/api/v1/delegation/grant", headers=h, json={}).status_code == 409

    st = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert st["has_active_delegation"] is True and st["history"][0]["event"] == "grant"

    # REFUSED: 缺要素
    v1 = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": cid, "intent_text": "场景登记 电子签名"}))
    assert v1["class"] == "REFUSED" and "basis" in v1
    rule_id = v1["basis"][0]["rule_id"]
    assert rule_id == "CCHK-CON-001"

    # 找出该规则 present 要素填进条件卡 → ALLOWED
    from delegation_pub_ops import _snapshot_pack
    import privdel_core
    rule = [r for r in _snapshot_pack().rules if r.id == rule_id][0]
    presents = privdel_core._extract_present_keys(rule.predicate)
    c2 = _assert_clean_200(client.post(f"/api/v1/delegation/owner-cards/{cid}/amend", headers=h, json={
        "have": {"items": presents}, "bounds": {"amount_cap": 100}}))
    assert c2["version"] == 2

    v2 = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": cid, "intent_text": "场景登记 电子签名"}))
    assert v2["class"] == "ALLOWED" and v2["card_version"] == 2

    # 非场景 → REFUSED
    v3 = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": cid, "intent_text": "聊一下天气"}))
    assert v3["class"] == "REFUSED"

    # 无对应条文 → NO_RULE
    v4 = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": cid, "intent_text": "场景登记 火星基地入住"}))
    assert v4["class"] == "NO_RULE"

    # 历史版本只增不改
    hist = _assert_clean_200(client.get(f"/api/v1/delegation/owner-cards/{cid}", headers=h))
    assert [x["version"] for x in hist["versions"]] == [1, 2]
    assert hist["versions"][0]["have"]["items"] == []
    assert set(hist["versions"][0].keys()) == {"version", "have", "bounds", "wish", "public_flags", "created_at"}

    # 撤销 → REVOKED
    rv = _assert_clean_200(client.post("/api/v1/delegation/revoke", headers=h, json={}))
    assert rv["event"] == "revoke" and rv["immediate"] is True and rv["no_longer_delegate"] is True
    assert client.post("/api/v1/delegation/revoke", headers=h, json={}).status_code == 409
    v5 = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": cid, "intent_text": "场景登记 电子签名"}))
    assert v5["class"] == "REVOKED" and v5["no_longer_delegate"] is True
    assert set(v5["last_event"].keys()) == {"event", "at"}

    # 独立私域库：恰两张业务表；主库无这两张表
    priv = sqlite3.connect(os.environ["TDCA_PRIV_DEL_DB"])
    tables = {r[0] for r in priv.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    priv.close()
    assert tables == {"owner_cards", "delegation_events"}, tables

    from db import get_engine
    main_conn = get_engine().connect()
    from sqlalchemy import text
    main_tables = {r[0] for r in main_conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
    main_conn.close()
    assert not (main_tables & {"owner_cards", "delegation_events"})


def test_03_cross_user_isolation_and_spoof():
    ha = _auth("pdx")
    hb = _auth("pdy")
    ca = _assert_clean_200(client.post("/api/v1/delegation/owner-cards", headers=ha,
                                      json={"have": {"items": ["a"]}}))
    cid_a = ca["card_id"]
    assert client.get(f"/api/v1/delegation/owner-cards/{cid_a}", headers=hb).status_code == 404
    assert client.post(f"/api/v1/delegation/owner-cards/{cid_a}/amend", headers=hb,
                       json={"have": {"items": ["hack"]}}).status_code == 404
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=ha, json={}))
    vr = client.post("/api/v1/delegation/verdict", headers=hb, json={
        "card_id": cid_a, "intent_text": "场景登记 电子签名"})
    assert vr.status_code in (404, 422)
    # B 撤销自己的代理不影响 A
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=hb, json={}))
    _assert_clean_200(client.post("/api/v1/delegation/revoke", headers=hb, json={}))
    st_a = _assert_clean_200(client.get("/api/v1/delegation/state", headers=ha))
    assert st_a["has_active_delegation"] is True
    # 顶层注入 subject_id/额外域一律被忽略，落在本人名下；域内未知键拒绝且不反射键名
    c_bad = client.post("/api/v1/delegation/owner-cards", headers=ha, json={
        "have": {"items": ["ok"]}, "subject_id": "spoof-target", "extra_top": 1})
    assert c_bad.status_code == 200
    cj = c_bad.json()
    assert "subject_id" not in cj and "spoof-target" not in json.dumps(cj)
    st_after = _assert_clean_200(client.get("/api/v1/delegation/state", headers=ha))
    assert len(st_after["cards"]) == 2


def test_04_error_detail_no_reflection_and_field_boundary():
    h = _auth("pdz")
    marker = "InjectMarker999"
    r = client.post("/api/v1/delegation/owner-cards", headers=h, json={
        "have": {marker: "x"}})
    assert r.status_code == 422
    assert marker not in r.text
    r2 = client.post("/api/v1/delegation/verdict",
                     headers={**h, "Content-Type": "application/json"}, content=b"not-json")
    assert r2.status_code == 400
    assert marker not in r2.text


def _iso_after(**kwargs) -> str:
    return (datetime.now(timezone.utc) + timedelta(**kwargs)).isoformat()


def test_05_term_valid_and_empty_means_unlimited():
    h = _auth("pterm")
    g = _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={
        "term_start": _iso_after(hours=-1), "term_end": _iso_after(hours=1)}))
    assert g["term_text"] == "按起止时间"
    st = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert st["has_active_delegation"] is True and st["delegation"]["term_text"] == "按起止时间"

    unlimited = _auth("ptermopen")
    g2 = _assert_clean_200(client.post("/api/v1/delegation/grant", headers=unlimited, json={}))
    assert g2["term_start"] is None and g2["term_end"] is None and g2["term_text"] == "不限期"
    st2 = _assert_clean_200(client.get("/api/v1/delegation/state", headers=unlimited))
    assert st2["has_active_delegation"] is True and st2["delegation"]["term_text"] == "不限期"


def test_06_term_not_started_is_not_active():
    h = _auth("ptermfuture")
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={
        "term_start": _iso_after(hours=1), "term_end": _iso_after(hours=2)}))
    st = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert st["has_active_delegation"] is False and st["delegation"] is None
    v = client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": "OWNERCARD-000001", "intent_text": "场景登记 电子签名"})
    assert v.status_code == 422


def test_07_term_expired_fail_closed_regrant_append_only_and_revoke_allowed():
    h = _auth("ptermexpired")
    old_start, old_end = _iso_after(hours=-2), _iso_after(hours=-1)
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={
        "term_start": old_start, "term_end": old_end}))
    st = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert st["has_active_delegation"] is False
    v = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": "OWNERCARD-000001", "intent_text": "场景登记 电子签名"}))
    assert v["class"] == "EXPIRED" and v["no_longer_delegate"] is True and "不再代办" in v["verdict"]

    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={
        "term_start": _iso_after(hours=-1), "term_end": _iso_after(hours=1)}))
    st2 = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert st2["has_active_delegation"] is True
    assert [x["event"] for x in st2["history"]] == ["grant", "grant"]
    priv = sqlite3.connect(os.environ["TDCA_PRIV_DEL_DB"])
    rows = priv.execute("SELECT event_type, term_start, term_end FROM delegation_events ORDER BY seq").fetchall()
    priv.close()
    assert len(rows) == 2 and rows[0] == ("grant", old_start, old_end)

    expired_revoke = _auth("ptermexpiredrv")
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=expired_revoke, json={
        "term_start": old_start, "term_end": old_end}))
    rv = _assert_clean_200(client.post("/api/v1/delegation/revoke", headers=expired_revoke, json={}))
    assert rv["event"] == "revoke" and rv["no_longer_delegate"] is True


def test_08_term_invalid_naive_and_reversed_all_rejected():
    h = _auth("pterminvalid")
    cases = [
        {"term_start": "2026-12-25T00:00:00", "term_end": _iso_after(hours=1)},
        {"term_start": "not-a-time", "term_end": _iso_after(hours=1)},
        {"term_start": _iso_after(hours=1), "term_end": _iso_after(hours=-1)},
    ]
    for body in cases:
        r = client.post("/api/v1/delegation/grant", headers=h, json=body)
        assert r.status_code == 422 and "带时区" in r.json()["detail"]
    st = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert st["has_active_delegation"] is False and st["history"] == []


def test_09_term_revoked_result_and_new_grant_appends():
    h = _auth("ptermrevoked")
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={}))
    _assert_clean_200(client.post("/api/v1/delegation/revoke", headers=h, json={}))
    v = _assert_clean_200(client.post("/api/v1/delegation/verdict", headers=h, json={
        "card_id": "OWNERCARD-000001", "intent_text": "场景登记 电子签名"}))
    assert v["class"] == "REVOKED" and v["no_longer_delegate"] is True
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=h, json={}))
    st = _assert_clean_200(client.get("/api/v1/delegation/state", headers=h))
    assert [x["event"] for x in st["history"]] == ["grant", "revoke", "grant"]


def test_10_term_cross_subject_never_shares_active_grant():
    ha = _auth("pterma")
    hb = _auth("ptermb")
    _assert_clean_200(client.post("/api/v1/delegation/grant", headers=ha, json={}))
    st_b = _assert_clean_200(client.get("/api/v1/delegation/state", headers=hb))
    assert st_b["has_active_delegation"] is False and st_b["history"] == []
    v_b = client.post("/api/v1/delegation/verdict", headers=hb, json={
        "card_id": "OWNERCARD-000001", "intent_text": "场景登记 电子签名"})
    assert v_b.status_code == 422
    st_a = _assert_clean_200(client.get("/api/v1/delegation/state", headers=ha))
    assert st_a["has_active_delegation"] is True
