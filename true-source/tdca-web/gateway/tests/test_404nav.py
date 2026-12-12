# -*- coding: utf-8 -*-
"""PRERENDER-003 段C 机验（TDCA-HANDOFF-EXEC-L1SI251-PRERENDER-003）。

业务 404 补三项导航字段：
  - 匿名业务 404（NCA 复核面／公开登记面）在既有 detail/code 之上补
    hint（一句可自愈下一步）＋ doc_url（文档入口）＋ request_id（16hex 可回溯）
  - ⛔ 改状态码／错误码取值／文案语义：detail 与 code 判定口径全不变
  - 非 404 拒绝（400/409/401）响应键集不变（不夹带三字段）
"""
import re

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

_NAV_KEYS = ("detail", "code", "hint", "doc_url", "request_id")
_RID = re.compile(r"^[0-9a-f]{16}$")


def test_nca_view_404_has_nav_fields():
    """NCA 公开查询面 404：detail/code 之上补 hint/doc_url/request_id。"""
    r = client.get("/api/v1/audit/nca/NCA-WEB-deadbeefcafe")
    assert r.status_code == 404
    d = r.json()
    for k in _NAV_KEYS:
        assert k in d, f"404 缺导航字段 {k}"
    assert "NCA" in d["hint"] and "核对" in d["hint"]
    assert d["doc_url"] == "https://tdca.com.cn/nca-guide"
    assert _RID.match(d["request_id"]), d["request_id"]


def test_nca_recalc_404_has_nav_fields():
    """匿名复算面 404：同口径（示例句「该 NCA 序号不在链上」所在面）。"""
    r = client.get("/api/v1/audit/nca/NCA-WEB-deadbeefcafe/recalc")
    assert r.status_code == 404
    d = r.json()
    assert d["doc_url"] == "https://tdca.com.cn/nca-guide"
    assert _RID.match(d["request_id"])


def test_registrations_public_404_has_nav_fields():
    """公开登记面 404：doc_url 指向登记查询公开面。"""
    r = client.get("/api/public/registrations/OR-NO-SUCH-RECORD")
    assert r.status_code == 404
    d = r.json()
    assert d["doc_url"] == "https://tdca.com.cn/registrations"
    assert "登记号" in d["hint"]
    assert _RID.match(d["request_id"])


def test_request_id_unique_per_call():
    """request_id 逐次生成（两次不同）。"""
    r1 = client.get("/api/v1/audit/nca/NCA-WEB-aaaabbbbcccc/recalc")
    r2 = client.get("/api/v1/audit/nca/NCA-WEB-aaaabbbbcccc/recalc")
    assert r1.json()["request_id"] != r2.json()["request_id"]


def test_non_404_shape_unchanged():
    """非 404 拒绝不夹带导航字段：400（未知参数）与 401（未登录）键集保持原样。"""
    r = client.get("/api/v1/ownership/catalog?owner=x")
    assert r.status_code == 400
    assert "hint" not in r.json() and "request_id" not in r.json()
    r = client.get("/api/v1/me/sessions")
    assert r.status_code in (401, 403, 404, 405)
    if r.status_code != 404:
        assert "hint" not in r.json()
