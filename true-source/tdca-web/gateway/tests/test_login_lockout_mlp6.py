# -*- coding: utf-8 -*-
"""MLPSIMPL-001 项6（L1SI243，2026-12-06，等保 8.1.4.1 b）：
登录失败锁定（5 次锁 30 分钟）＋ nca_chain 审计＋日志级告警——本地实测。"""
import hashlib
import json
import time as _t
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import api_v1
from app import app
from auth import hash_password
from db import get_sessionmaker
from db import models as M

client = TestClient(app)
_NOW = datetime.now(timezone.utc).isoformat()


def _mkuser(username: str) -> None:
    ph, salt, iters = hash_password(f"pw-{username}")
    with get_sessionmaker().begin() as s:
        if s.get(M.User, username) is None:
            s.add(M.User(username=username, password_hash=ph, salt=salt,
                         iterations=iters, role="viewer", created_at=_NOW))


@pytest.fixture()
def lock_env(tmp_path, monkeypatch):
    """隔离锁定态／失败窗／告警档／审计捕获（同进程多测试互不染）。"""
    alert = tmp_path / "login_lock_alerts.jsonl"
    monkeypatch.setattr(api_v1, "_login_locks", {})
    monkeypatch.setattr(api_v1, "_login_hits", {})
    monkeypatch.setattr(api_v1, "_LOGIN_LOCK_ALERT_LOG", str(alert))
    audit = []
    monkeypatch.setattr(api_v1, "_nca_append",
                        lambda action, actor, **kw: audit.append((action, actor, kw))
                        or f"nca-{len(audit)}")
    return alert, audit


def _login(u: str, pw: str):
    return client.post("/api/v1/auth/login", json={"username": u, "password": pw})


def test_mlp6_lock_after_5_fails(lock_env):
    """判据：5 次错登 ⟹ 锁定（423）；锁定期内再登仍 423；审计＋告警各一条。"""
    alert, audit = lock_env
    _mkuser("mlp6-a")
    for i in range(4):
        r = _login("mlp6-a", "wrong-pw")
        # basis: D2 MLPSIMPL-001项6·L0
        assert r.status_code == 401, f"第 {i+1} 次失败应 401，实得 {r.status_code}"
    r5 = _login("mlp6-a", "wrong-pw")
    # basis: D2 MLPSIMPL-001项6·L0
    assert r5.status_code == 423, f"第 5 次失败应触发锁定 423，实得 {r5.status_code}: {r5.text[:200]}"
    r6 = _login("mlp6-a", "pw-mlp6-a")  # 锁内即正确口令也拒
    # basis: D2 MLPSIMPL-001项6·L0
    assert r6.status_code == 423, f"锁期内应 423，实得 {r6.status_code}"
    # 审计：恰好一条 user_login_locked，键脱敏（sha256[:12]，无明文用户名/IP）
    # basis: D2 MLPSIMPL-001项6·L0
    assert len(audit) == 1, f"审计应恰 1 条，实得 {len(audit)}"
    action, actor, kw = audit[0]
    # basis: D2 MLPSIMPL-001项6·L1
    assert action == "user_login_locked" and actor == "auth://login"
    key_masked = hashlib.sha256(f"testclient|mlp6-a".encode("utf-8")).hexdigest()[:12]
    # basis: D2 MLPSIMPL-001项6·L0
    assert kw["subject_ref"] == key_masked
    # basis: D2 MLPSIMPL-001项6·L1
    assert key_masked in kw["artifact_path"] and "testclient" not in kw["artifact_path"]
    # 告警：恰一行 JSONL
    lines = [json.loads(x) for x in alert.read_text(encoding="utf-8").splitlines() if x.strip()]
    # basis: D2 MLPSIMPL-001项6·L0
    assert len(lines) == 1, f"告警应恰 1 行，实得 {len(lines)}"
    # basis: D2 MLPSIMPL-001项6·L1
    assert lines[0]["event"] == "login_lock" and lines[0]["key_masked"] == key_masked
    # basis: D2 MLPSIMPL-001项6·L1
    assert lines[0]["fails"] == 5 and "locked_until" in lines[0]


def test_mlp6_lock_expiry_releases(lock_env):
    """锁过期（解锁时刻已过）⟹ 锁定闸自动裁剪，正确口令可登；
    注：滑动窗失败计数不清，锁内继续错登会重新触发锁定（持续攻击口径）。"""
    alert, _audit = lock_env
    _mkuser("mlp6-b")
    for _ in range(5):
        _login("mlp6-b", "wrong-pw")
    key = "testclient|mlp6-b"
    # basis: D2 MLPSIMPL-001项6·L0
    assert key in api_v1._login_locks
    api_v1._login_locks[key] = _t.time() - 1          # 模拟 30 分钟已过
    r2 = _login("mlp6-b", "pw-mlp6-b")
    # basis: D2 MLPSIMPL-001项6·L0
    assert r2.status_code == 200, f"锁过期后正确口令应 200，实得 {r2.status_code}: {r2.text[:200]}"
    # basis: D2 MLPSIMPL-001项6·L0
    assert key not in api_v1._login_locks              # 读取即裁剪
    r3 = _login("mlp6-b", "wrong-pw")                  # 窗内计数仍在，错登即重锁
    # basis: D2 MLPSIMPL-001项6·L0
    assert r3.status_code == 423, f"窗内继续错登应重锁 423，实得 {r3.status_code}"


def test_mlp6_lock_scoped_per_account(lock_env):
    """同一 IP 下别账号不受连坐（键＝IP|用户名）。"""
    alert, _audit = lock_env
    _mkuser("mlp6-c")
    _mkuser("mlp6-d")
    for _ in range(5):
        _login("mlp6-c", "wrong-pw")
    # basis: D2 MLPSIMPL-001项6·L0
    assert _login("mlp6-c", "pw-mlp6-c").status_code == 423
    r = _login("mlp6-d", "wrong-pw")
    # basis: D2 MLPSIMPL-001项6·L0
    assert r.status_code == 401, "别账号应不受锁定连坐"
    # basis: D2 MLPSIMPL-001项6·L0
    assert _login("mlp6-d", "pw-mlp6-d").status_code == 200
