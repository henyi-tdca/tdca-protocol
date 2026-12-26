# -*- coding: utf-8 -*-
"""HUMANWRITE-001：A 档人类签署六件本地测试（临时私库＋真实会话，不触线上）。"""
from __future__ import annotations

import base64
import hashlib
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import api_v1
import human_sign_ops as hs
from app import app

client = TestClient(app)
ALL_CONFIRMS = {k: True for k in hs.CONFIRM_KEYS}


@pytest.fixture(autouse=True)
def nca_calls(monkeypatch, tmp_path):
    monkeypatch.setenv("TDCA_HUMAN_SIGN_DB", str(tmp_path / "human-sign-private.sqlite3"))
    monkeypatch.setenv("TDCA_GATEWAY_AUTH", "1")
    api_v1._register_hits.clear()
    calls = []

    def fake_nca(action, actor, artifact_path="", **kwargs):
        calls.append({"action": action, "actor": actor, "artifact_path": artifact_path})
        return f"NCA-FIXTURE-{len(calls):04d}"

    monkeypatch.setattr(hs, "_nca_append", fake_nca)
    yield calls
    api_v1._register_hits.clear()


def _auth(prefix: str) -> dict:
    uname = f"{prefix}{os.urandom(4).hex()}"
    password = "HumanWrite-Test-2026!"
    r = client.post("/api/v1/auth/register", json={
        "username": uname, "password": password, "agree_contract": True, "contract_version": "V1.0",
    })
    assert r.status_code in (200, 201), r.text[:300]
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": password})
    assert r.status_code == 200, r.text[:300]
    return {"Authorization": r.json()["data"]["token"]}


def _form(**kw):
    base = {
        "kind": "human_sign", "title": "场景接入确认", "object_text": "场景接入方案 V1.2",
        "opinion": "conditional", "note": "限首次试运行一个月", "deadline": "2027-01-31T17:00:00+08:00",
        "attachment_ids": [],
    }
    base.update(kw)
    return base


def _create(h, **kw):
    r = client.post("/api/v1/human-sign/receipts", headers=h, json=_form(**kw))
    assert r.status_code == 201, r.text[:300]
    return r.json()


def _confirm(h, rid, checks=None):
    r = client.post(f"/api/v1/human-sign/receipts/{rid}/confirm", headers=h, json={"confirmations": checks or ALL_CONFIRMS})
    assert r.status_code == 200, r.text[:300]
    return r.json()


def test_01_all_endpoints_anonymous_401():
    checks = [
        ("GET", "/api/v1/human-sign/templates", None),
        ("GET", "/api/v1/human-sign/todos", None),
        ("GET", "/api/v1/human-sign/receipts", None),
        ("GET", "/api/v1/human-sign/receipts/HW-NOT-MINE", None),
        ("GET", "/api/v1/human-sign/attachments/AT-NOT-MINE", None),
        ("POST", "/api/v1/human-sign/receipts", _form()),
        ("POST", "/api/v1/human-sign/attachments", {"filename": "a.txt", "content_base64": "aGk="}),
        ("POST", "/api/v1/human-sign/receipts/HW-X/confirm", {"confirmations": ALL_CONFIRMS}),
        ("POST", "/api/v1/human-sign/receipts/HW-X/amend", _form()),
        ("POST", "/api/v1/human-sign/receipts/HW-X/withdraw", {"reason": "x"}),
    ]
    for method, path, body in checks:
        r = client.request(method, path, headers={"Content-Type": "application/json"},
                           **({"json": body} if method == "POST" else {}))
        assert r.status_code == 401, (method, path, r.status_code, r.text)


def test_02_two_templates_shared_skeleton_and_validation():
    h = _auth("hwtpl")
    t = client.get("/api/v1/human-sign/templates", headers=h)
    assert t.status_code == 200
    rows = t.json()["templates"]
    assert [x["kind"] for x in rows] == ["human_sign", "ruling_confirm"]
    assert [x["label"] for x in rows] == ["人类签署", "裁决与本人确认"]
    assert rows[0]["fields"] == rows[1]["fields"]
    for f in rows[0]["fields"]:
        assert f["description"] and f["example"] and isinstance(f["required"], bool)
    keys = {x["key"] for x in rows[0]["fields"] if x["required"]}
    assert keys == {"title", "object_text", "opinion"}
    for bad, word in [
        (_form(title="  "), "题名"),
        (_form(opinion="maybe"), "意见"),
        (_form(opinion="conditional", note=""), "条件"),
        (_form(deadline="2027-01-31"), "时区"),
        (_form(kind="unknown"), "类型"),
    ]:
        r = client.post("/api/v1/human-sign/receipts", headers=h, json=bad)
        assert r.status_code == 422 and word in r.text, r.text
    r = client.post("/api/v1/human-sign/receipts", headers=h, json=_form(kind="ruling_confirm"))
    assert r.status_code == 201
    body = r.json()
    assert body["receipt_id"].startswith("HW-") and body["status"] == "已收"
    assert body["kind_label"] == "裁决与本人确认" and body["summary"] and len(body["summary"]) == 6


def test_03_attachment_limits_private_hash_and_ownership():
    h1, h2 = _auth("hwfa"), _auth("hwfb")
    data = b"private evidence bytes"
    encoded = base64.b64encode(data).decode()
    r = client.post("/api/v1/human-sign/attachments", headers=h1, json={"filename": "证据.md", "content_base64": encoded})
    assert r.status_code == 201, r.text
    a = r.json()
    assert (a["bytes"], a["size_bytes"], a["sha256"], a["storage"]) == (len(data), len(data), hashlib.sha256(data).hexdigest(), "private")
    assert "content_base64" not in r.text and data.decode() not in r.text
    url = f"/api/v1/human-sign/attachments/{a['attachment_id']}"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=h2).status_code == 404
    got = client.get(url, headers=h1)
    assert got.status_code == 200 and got.content == data and "private" in got.headers["cache-control"]
    # 他人不可引用私域附件
    other = client.post("/api/v1/human-sign/receipts", headers=h2, json=_form(attachment_ids=[a["attachment_id"]]))
    assert other.status_code == 422 and "附件" in other.text

    for body, status, word in [
        ({"filename": "bad.exe", "content_base64": encoded}, 422, "类型不支持"),
        ({"filename": "../escape.txt", "content_base64": encoded}, 422, "路径"),
        ({"filename": "empty.txt", "content_base64": ""}, 422, "空文件"),
        ({"filename": "bad.txt", "content_base64": "%%%not-base64"}, 422, "编码无效"),
    ]:
        bad = client.post("/api/v1/human-sign/attachments", headers=h1, json=body)
        assert bad.status_code == status and word in bad.text, bad.text
    too_big = base64.b64encode(b"x" * (hs.MAX_ATTACHMENT_BYTES + 1)).decode()
    big = client.post("/api/v1/human-sign/attachments", headers=h1, json={"filename": "big.pdf", "content_base64": too_big})
    assert big.status_code == 413 and "2MB" in big.text
    receipt = _create(h1, attachment_ids=[a["attachment_id"]])
    assert receipt["attachments"][0]["sha256"] == a["sha256"] and "data" not in receipt["attachments"][0]


def test_04_confirm_receipt_four_states_owner_isolation_and_nca(nca_calls):
    h1, h2 = _auth("hwca"), _auth("hwcb")
    made = _create(h1)
    rid = made["receipt_id"]
    assert made["status"] == "已收" and made["version"] == 1 and made["append_only"]
    assert made["status_options"] == ["已收", "待签", "已生效", "已撤"]
    partial = {k: True for k in list(ALL_CONFIRMS)[:5]}
    r = client.post(f"/api/v1/human-sign/receipts/{rid}/confirm", headers=h1, json={"confirmations": partial})
    assert r.status_code == 422 and "逐项全部勾选" in r.text
    done = _confirm(h1, rid)
    assert done["status"] == "已生效" and done["state"] == "effective" and done["version"] == 2
    assert done["nca_ref"].startswith("NCA-FIXTURE") and len(done["history"]) == 2
    assert done["history"][0]["status"] == "已收" and done["history"][1]["status"] == "已生效"
    assert len(nca_calls) == 2
    r = client.get(f"/api/v1/human-sign/receipts/{rid}", headers=h2)
    assert r.status_code == 404
    r = client.post(f"/api/v1/human-sign/receipts/{rid}/confirm", headers=h2, json={"confirmations": ALL_CONFIRMS})
    assert r.status_code == 404
    assert client.post(f"/api/v1/human-sign/receipts/{rid}/confirm", headers=h1, json={"confirmations": ALL_CONFIRMS}).status_code == 409
    listed = client.get("/api/v1/human-sign/receipts", headers=h2).json()["receipts"]
    assert listed == []


def test_05_amend_is_new_version_and_old_rows_unchanged():
    h = _auth("hwam")
    r1 = _create(h, title="原始题名")
    r2 = _confirm(h, r1["receipt_id"])
    amend_body = _form(title="更正后题名", note="新条件已写明")
    r = client.post(f"/api/v1/human-sign/receipts/{r1['receipt_id']}/amend", headers=h, json=amend_body)
    assert r.status_code == 200, r.text
    r3 = r.json()
    assert r3["version"] == 3 and r3["status"] == "待签" and r3["fields"]["title"] == "更正后题名"
    assert [x["title"] for x in r3["history"]] == ["原始题名", "原始题名", "更正后题名"]
    assert [x["status"] for x in r3["history"]] == ["已收", "已生效", "待签"]
    db = Path(os.environ["TDCA_HUMAN_SIGN_DB"])
    with sqlite3.connect(db) as conn:
        stored = conn.execute("SELECT version,fields_json,content_sha256 FROM human_sign_versions ORDER BY version").fetchall()
    assert len(stored) == 3
    assert "原始题名" in stored[0][1] and stored[0][1] == stored[1][1] and stored[0][2] != stored[2][2]
    r4 = _confirm(h, r1["receipt_id"])
    assert r4["version"] == 4 and r4["status"] == "已生效" and r2["nca_ref"] != r4["nca_ref"]


def test_06_withdraw_24h_append_only_and_expired_amend(monkeypatch, nca_calls):
    h = _auth("hwwd")
    t0 = datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)
    box = {"now": t0}
    monkeypatch.setattr(hs, "_now", lambda: box["now"])
    r1 = _create(h, title="可撕回件")
    _confirm(h, r1["receipt_id"])
    box["now"] = t0 + timedelta(hours=23, minutes=59)
    assert client.get(f"/api/v1/human-sign/receipts/{r1['receipt_id']}", headers=h).json()["can_withdraw"] is True
    r = client.post(f"/api/v1/human-sign/receipts/{r1['receipt_id']}/withdraw", headers=h, json={"reason": "本人撤回"})
    assert r.status_code == 200, r.text
    w = r.json()
    assert w["status"] == "已撤" and w["version"] == 3 and len(w["history"]) == 3
    assert w["history"][0]["status"] == "已收" and w["history"][1]["status"] == "已生效"
    assert client.post(f"/api/v1/human-sign/receipts/{r1['receipt_id']}/withdraw", headers=h, json={}).status_code == 409

    # 第二个回执超过 24h：拒绝撕回，不增行；随后可追加更正
    box["now"] = t0
    r2 = _create(h, title="过期追加件")
    _confirm(h, r2["receipt_id"])
    box["now"] = t0 + timedelta(hours=25)
    r = client.post(f"/api/v1/human-sign/receipts/{r2['receipt_id']}/withdraw", headers=h, json={})
    assert r.status_code == 410 and "24 小时" in r.text and "追加更正" in r.text
    detail = client.get(f"/api/v1/human-sign/receipts/{r2['receipt_id']}", headers=h).json()
    assert detail["version"] == 2 and detail["status"] == "已生效" and not detail["can_withdraw"]
    amended = client.post(f"/api/v1/human-sign/receipts/{r2['receipt_id']}/amend", headers=h, json=_form(title="过期后更正题名"))
    assert amended.status_code == 200 and amended.json()["status"] == "待签"
    final = _confirm(h, r2["receipt_id"])
    assert final["status"] == "已生效" and final["fields"]["title"] == "过期后更正题名"
    assert len(nca_calls) == 7


def test_07_todos_deadline_status_filter_and_private_nca_paths():
    h = _auth("hwtd")
    a = _create(h, title="待办一", deadline="2027-02-01T09:00:00+08:00")
    b = _create(h, kind="ruling_confirm", title="待办二")
    todos = client.get("/api/v1/human-sign/todos", headers=h).json()["todos"]
    by_id = {x["receipt_id"]: x for x in todos}
    assert a["receipt_id"] in by_id and b["receipt_id"] in by_id
    row = by_id[a["receipt_id"]]
    assert (row["title"], row["object_text"], row["deadline"], row["status"]) == ("待办一", "场景接入方案 V1.2", "2027-02-01T09:00:00+08:00", "已收")
    _confirm(h, a["receipt_id"])
    after = {x["receipt_id"] for x in client.get("/api/v1/human-sign/todos", headers=h).json()["todos"]}
    assert a["receipt_id"] not in after and b["receipt_id"] in after


def test_08_nca_paths_never_contain_signature_or_attachment_content(nca_calls):
    h = _auth("hwnc")
    secret_text = "私密条件全文不应入链路径"
    secret_bytes = b"ATTACHMENT-SECRET-BYTES"
    a = client.post("/api/v1/human-sign/attachments", headers=h, json={
        "filename": "secret.txt", "content_base64": base64.b64encode(secret_bytes).decode(),
    }).json()
    r = _create(h, note=secret_text, attachment_ids=[a["attachment_id"]])
    _confirm(h, r["receipt_id"])
    assert len(nca_calls) == 2
    for call in nca_calls:
        assert secret_text not in call["artifact_path"]
        assert "ATTACHMENT" not in call["artifact_path"]
        assert secret_text not in call["action"]
