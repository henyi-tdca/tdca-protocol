# -*- coding: utf-8 -*-
"""GATEOPEN2-001（L1SI261）空段同根型（蔓延三族）全局中间件测试。

覆盖回报面（令 §三 自测八条 ＋ §四-3）：
  ① 三族正常段匿名与修前同义：/execute→400（GATE400-001 钉）、/acceptance→200 ghost、
    /delivery→200 ghost（后两者为在册公开查刻意语义，⛔ 缺陷本身，本件不动）；
  ② 三族空段（尾斜杠形）⛔ 静默改写落公开查：/execute/、/acceptance/、/delivery/ → 400
    （GATEOPEN2-001 明示拒绝；验收非 307、体无 ghost）；
  ③ 双斜杠形同断：/execute//、/acceptance//、/delivery// → 400；
  ④ 动态登记号尾斜杠在册语义保留：/SAR-…/ → 307（redirect_slashes 既有行为，DFACE-001 A-3 判据 2）；
  ⑤ 正常段不存在号 404（表 B 同形）：/{族}/NOT-EXIST-TEST → 404；
  ⑥ gate／execute 复核未回归：/gate→400、/gate/→400、/gate//→400、/gate/NOT-EXIST-TEST→401（匿名）；
  ⑦ gate 鉴权语义四码可区分（合法号本人 200／他主体 403／不在档 404／段非法 400／匿名 401）——
    登记真号实走（⛔ 只断路径行为，不动鉴权面）。
"""
import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

_PW = "GO2chan-2026"
_SEQ = {"n": 0}
_UNREG = "SAR-AAAAAAAAAAAA"  # 格式合法·未登记（ghost 公开查语义判据用）


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    import api_v1
    api_v1._register_hits.clear()
    yield
    api_v1._register_hits.clear()


# ---------------------------------------------------------------- ①②③ 三族路径行为
@pytest.mark.parametrize("seg", ["execute", "acceptance", "delivery"])
def test_empty_segment_trailing_slash_400(seg):
    """GATEOPEN2-001：/<seg>/ 尾斜杠空段 → 400 明示（原 307 静默改写落公开查）。"""
    r = client.get(f"/api/v1/agent-channel/{seg}/", follow_redirects=False)
    assert r.status_code == 400, f"/{seg}/ -> {r.status_code} {r.text[:200]}"
    assert "GATEOPEN2-001" in r.text
    assert "ghost" not in r.text          # ⛔ 落回公开查（幽灵态体）


@pytest.mark.parametrize("seg", ["execute", "acceptance", "delivery"])
def test_empty_segment_double_slash_400(seg):
    """GATEOPEN2-001：// 双斜杠空段同断（原同为静默改写面）。"""
    r = client.get(f"/api/v1/agent-channel/{seg}//", follow_redirects=False)
    assert r.status_code == 400, f"/{seg}// -> {r.status_code} {r.text[:200]}"


def test_bare_words_unchanged_in_register_semantics():
    """① 三族裸词匿名与修前同义（acceptance/delivery 幽灵 200 为在册刻意语义，⛔ 本件不改）。"""
    r = client.get("/api/v1/agent-channel/execute", follow_redirects=False)
    assert r.status_code == 400, r.text[:200]          # GATE400-001 钉（修前同）
    for seg in ("acceptance", "delivery"):
        r = client.get(f"/api/v1/agent-channel/{seg}", follow_redirects=False)
        assert r.status_code == 200, f"/{seg} -> {r.status_code} {r.text[:200]}"
        assert r.json()["data"]["ghost"] is True       # 在册公开查语义保留（信封 data 面）


def test_dynamic_reg_no_trailing_slash_preserved():
    """④ 动态登记号尾斜杠在册语义保留：/SAR-…/ → 307（⛔ 全域 400 误伤，DFACE-001 A-3 判据 2）。"""
    r = client.get(f"/api/v1/agent-channel/{_UNREG}/", follow_redirects=False)
    assert r.status_code == 307, f"-> {r.status_code} {dict(r.headers)}"
    assert r.headers["location"].endswith(f"/api/v1/agent-channel/{_UNREG}")
    r2 = client.get(f"/api/v1/agent-channel/{_UNREG}", follow_redirects=False)
    assert r2.status_code == 200 and r2.json()["data"]["ghost"] is True


def test_normal_segment_not_exist_404():
    """⑤ 表 B 同形：三族正常段不存在号 404（与修前同义，非 400 误伤）。"""
    for seg in ("execute", "acceptance", "delivery"):
        r = client.get(f"/api/v1/agent-channel/{seg}/NOT-EXIST-TEST",
                       follow_redirects=False)
        assert r.status_code == 404, f"/{seg}/NOT-EXIST-TEST -> {r.status_code}"


# ---------------------------------------------------------------- ⑥ gate／execute 复核
def test_gate_three_forms_still_not_200_and_probe_401():
    """⑥ gate 未回归：/gate、/gate/、/gate// 非 200（400 直接，⛔ 307 静默）；探针段匿名 401。"""
    for p in ("/api/v1/agent-channel/gate",
              "/api/v1/agent-channel/gate/",
              "/api/v1/agent-channel/gate//"):
        r = client.get(p, follow_redirects=False)
        assert r.status_code == 400, f"{p} -> {r.status_code} {r.text[:200]}"
    r = client.get("/api/v1/agent-channel/gate/NOT-EXIST-TEST",
                   follow_redirects=False)
    assert r.status_code == 401, f"-> {r.status_code} {r.text[:200]}"


# ---------------------------------------------------------------- ⑦ gate 鉴权四码可区分（真号实走）
def _auth_user(tag: str) -> dict:
    body = {"username": tag, "password": _PW,
            "agree_contract": True, "contract_version": "V1.0",
            "anchor_kind": "notifier", "anchor_evidence_ref": "test-anchor-go2"}
    r = client.post("/api/v1/auth/register", json=body)
    assert r.status_code == 200, r.text[:300]
    r = client.post("/api/v1/auth/login",
                    json={"username": tag, "password": _PW})
    assert r.status_code == 200, r.text[:300]
    from db import get_session
    from db import models as M
    with get_session() as s:
        a = s.get(M.UserAnchor, tag)
        a.tier_state = "已补"
        a.verified_at = "2026-12-19T00:00:00Z"
        a.verifier = "test-fixture-go2"
        s.commit()
    return {"Authorization": r.json()["data"]["token"]}


def test_gate_auth_codes_distinguishable():
    """⑦ 合法号本人 200／他主体 403／不在档 404／段非法 400／匿名 401——鉴权面本件零改动。"""
    from db import get_session
    from db import models as M
    hdr = _auth_user("go2owner001")
    r = client.post("/api/v1/agent-channel/register",
                    json={"channel_type": "ANCHOR", "device": "测试设备-go2",
                          "compute": "测试算力-x", "protocol": "测试协议-x",
                          "role": "测试角色-x", "knowledge": "测试知识-x",
                          "permission_ttl": "测试权限时效-x",
                          "root_token_ref": "root-token://test/go2"},
                    headers=hdr)
    assert r.status_code == 201, r.text[:300]
    reg_no = r.json()["data"]["reg_no"]
    # 本人 → 200（无授权件亦可查实况：gate 字段如实，HTTP 语义不变）
    r = client.get(f"/api/v1/agent-channel/gate/{reg_no}", headers=hdr)
    assert r.status_code == 200, f"owner -> {r.status_code} {r.text[:300]}"
    # 他主体 → 403（与不存在号可区分）
    hdr2 = _auth_user("go2other001")
    r = client.get(f"/api/v1/agent-channel/gate/{reg_no}", headers=hdr2)
    assert r.status_code == 403, f"other -> {r.status_code} {r.text[:300]}"
    # 不在档（格式合法）→ 404；段非法 → 400；匿名 → 401
    r = client.get(f"/api/v1/agent-channel/gate/{_UNREG}", headers=hdr)
    assert r.status_code == 404, f"unregistered -> {r.status_code} {r.text[:300]}"
    r = client.get("/api/v1/agent-channel/gate/NOT-A-REG-NO", headers=hdr)
    assert r.status_code == 400, f"bad format -> {r.status_code} {r.text[:300]}"
    r = client.get(f"/api/v1/agent-channel/gate/{reg_no}")
    assert r.status_code == 401, f"anon -> {r.status_code} {r.text[:300]}"
