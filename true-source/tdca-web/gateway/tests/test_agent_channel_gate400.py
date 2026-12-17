# -*- coding: utf-8 -*-
"""GATE400-001（L1SI257）固定段裸词钉 400 测试（穷举 19 段＋/gate 三形态）。

覆盖回报面：
  ① 19 个深度一层固定段裸词（无斜杠）→ 400（原落入 /{reg_no} 匿名幽灵 200）
  ② 「register」裸词仍 405（E-1 先例，不在本次钉列）
  ③ /gate 三形态：/gate→400、/gate/→400（GATEOPEN-001 既有）、/gate//→非 200
  ④ 合法登记号裸查不受影响（公开查幽灵语义保留：未登记号仍 200+ghost:true）
"""
import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

PINNED = (
    "execute", "classifications", "protocol-load", "token", "ns-review",
    "sandbox", "grants", "punishments", "credentials", "remediate",
    "reverify", "restore", "deposits", "deposit-actions",
    "insurance-policies", "promotion", "claims", "promotion-token", "gate",
)


@pytest.mark.parametrize("word", PINNED)
def test_fixed_segment_bare_word_pinned_400(word):
    """GATE400-001：/<word> 裸词钉 400，⛔ 200 幽灵态。"""
    r = client.get(f"/api/v1/agent-channel/{word}", follow_redirects=False)
    assert r.status_code == 400, f"/{word} -> {r.status_code} {r.text[:160]}"
    assert "ghost" not in r.text


def test_register_bare_word_still_405():
    """E-1 先例不受影响：/register 裸词仍 405。"""
    r = client.get("/api/v1/agent-channel/register", follow_redirects=False)
    assert r.status_code == 405


def test_gate_three_forms_none_200():
    """验收三形态：/gate、/gate/、/gate// 终态皆非 200（307 跟跳为 redirect_slashes 既有行为）。"""
    for path in ("/api/v1/agent-channel/gate",
                 "/api/v1/agent-channel/gate/",
                 "/api/v1/agent-channel/gate//"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code in (307, 400, 404), f"{path} -> {r.status_code}"
        # 终态（跟跳后）须钉死非 200
        r2 = client.get(path, follow_redirects=True)
        assert r2.status_code in (400, 404), f"{path} 终态 -> {r2.status_code}"
        assert "ghost" not in r2.text


def test_legal_reg_no_public_query_untouched():
    """⛔ 不动 /{reg_no} 捕获：合法形态（未登记号）公开查仍 200+ghost（语义保留）。"""
    r = client.get("/api/v1/agent-channel/REG-NOT-EXIST-0000")
    assert r.status_code == 200
    d = r.json().get("data", r.json())
    assert d.get("ghost") is True and d.get("registered") is False
