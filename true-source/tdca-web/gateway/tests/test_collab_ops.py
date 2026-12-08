# -*- coding: utf-8 -*-
"""STATUSPANE-001：/api/v1/collab/deliveries 端点形状核验（台账件缺如→registry_pending）。"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import collab_ops  # noqa: E402


def _client():
    from fastapi.testclient import TestClient
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(collab_ops.router)
    return TestClient(app)


def test_deliveries_pending_when_no_ledger(monkeypatch, tmp_path):
    # 台账件缺如：200 ＋ registry_pending ＋ 三件骨架，状态位一律「待登记器生成」（⛔ 伪造值）
    monkeypatch.setattr(collab_ops, "_LEDGER", str(tmp_path / "absent.json"))
    r = _client().get("/api/v1/collab/deliveries")
    assert r.status_code == 200
    body = r.json()
    assert body["data_nature"] == "registry_pending"
    items = body["data"]["items"]
    assert len(items) == 3
    assert all(it["status"] == "待登记器生成" for it in items)
    assert all(it["name"] and it["landing"] for it in items)
    for k in ("nca_watermark", "ts"):
        assert k in body


def test_deliveries_from_ledger(monkeypatch, tmp_path):
    # 台账件在：照读登记器生成件，⛔ 改写
    ledger = {
        "generated_at": "2026-12-08T08:00:00+08:00",
        "generated_by": "registry-mock",
        "items": [
            {"id": "X-1", "name": "件一", "status": "完成", "landing": "/x"},
            {"id": "X-2", "name": "件二", "status": "在役", "landing": "/y"},
        ],
    }
    p = tmp_path / "collab_deliveries.json"
    p.write_text(json.dumps(ledger, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(collab_ops, "_LEDGER", str(p))
    r = _client().get("/api/v1/collab/deliveries")
    assert r.status_code == 200
    body = r.json()
    assert body["data_nature"] == "registry"
    assert body["data"]["items"] == ledger["items"]
    assert body["data"]["generated_at"] == ledger["generated_at"]


def test_deliveries_bad_ledger_fails_closed(monkeypatch, tmp_path):
    # 坏 JSON：同缺如处理（fail-closed 到 pending，⛔ 抛 500）
    p = tmp_path / "collab_deliveries.json"
    p.write_text("{not-json", encoding="utf-8")
    monkeypatch.setattr(collab_ops, "_LEDGER", str(p))
    r = _client().get("/api/v1/collab/deliveries")
    assert r.status_code == 200
    assert r.json()["data_nature"] == "registry_pending"
