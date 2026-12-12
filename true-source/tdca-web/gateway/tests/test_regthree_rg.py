# -*- coding: utf-8 -*-
"""MINPATH-001 登记三态 RG-1~RG-5 机验（TDCA-STD-L1SI250-REGINTERNAL-001）。

断言（皆带否定情形·可机验）：
  RG-1  任一登记记录 state ∈ {REG-NATIONAL, REG-INTERNAL, REG-NONE}（值域封闭）
  RG-2  state == REG-INTERNAL ⟹ third_party_effect == false
  RG-3  state == REG-NATIONAL ⟹ 必携 certificate_no（建设期端内守卫：国家登记不受理）
  RG-4  对外交易端点拒绝 state != REG-NATIONAL 之标的（建设期无对外交易端点，
        本件以「守卫存在＋登记态不可经 amend 变更」留机验位）
  RG-5  页面/匿名面文案：REG-INTERNAL 显全称「内部登记（未接通国家登记）」，
        ⛔ 简写「已登记」（前端件 page-ownership 级；本件验匿名目录面与 /rules 口径）
另验：每态必带 as_of＋evidence（as_of 缺省＝登记日）；存量记录全量扫三态值域。
"""
import pytest
from fastapi.testclient import TestClient

import api_v1
from app import app
from db import get_session
from db import models as M

client = TestClient(app)

_PW = "RGthree-pass-2026"
THREE = {"REG-NATIONAL", "REG-INTERNAL", "REG-NONE"}


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    api_v1._register_hits.clear()
    yield
    api_v1._register_hits.clear()


def _auth(uname="rgtester01"):
    client.post("/api/v1/auth/register", json={
        "username": uname, "password": _PW,
        "agree_contract": True, "contract_version": "V1.0"})
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": _PW})
    assert r.status_code == 200, r.text[:200]
    return {"Authorization": r.json()["data"]["token"]}


def _reg(uname, **over):
    body = {"work_title": "三态样例《登记》", "owner_ref": f"did:tdca:{uname}",
            "source_lineage": "regthree 测试谱系", "evidence": "SELFLIC-自许可件-测试依据"}
    body.update(over)
    return client.post("/api/v1/ownership/register", json=body, headers=_auth(uname))


# ---------------------------------------------------------------- RG-1

def test_rg1_state_domain_positive():
    """RG-1 正：三态值域内登记成功，登记面回显三态字段。"""
    r = _reg("rgtester10", registration_state="REG-INTERNAL")
    assert r.status_code == 201, r.text[:200]
    reg = r.json()["data"]["registration"]
    assert reg["state"] == "REG-INTERNAL"
    assert reg["state_display"] == "内部登记（未接通国家登记）"
    assert reg["third_party_effect"] is False
    assert reg["as_of"] and reg["evidence"] == "SELFLIC-自许可件-测试依据"


def test_rg1_state_domain_negative_400():
    """RG-1 否：值域外 state → 400 fail-closed。"""
    r = _reg("rgtester11", registration_state="REG-SPACE")
    assert r.status_code == 400 and "RG-1" in r.text


def test_rg1_all_records_sweep():
    """RG-1 存量全扫：库内任一登记记录 state 均在三态值域（迁移默认值兜底）。"""
    _reg("rgtester12")
    with get_session() as s:
        rows = s.query(M.OwnershipRecord).all()
    assert rows, "库内应至少有一条登记记录"
    bad = [r.record_id for r in rows if r.registration_state not in THREE]
    assert bad == [], f"RG-1 违例记录：{bad}"


# ---------------------------------------------------------------- RG-2

def test_rg2_internal_must_not_bind_third_party():
    """RG-2 否：REG-INTERNAL 携 third_party_effect=true → 400。"""
    r = _reg("rgtester13", registration_state="REG-INTERNAL",
             third_party_effect=True)
    assert r.status_code == 400 and "RG-2" in r.text


def test_rg2_internal_default_false_persisted():
    """RG-2 正：REG-INTERNAL 缺省 third_party_effect=false 且落库为 false。"""
    r = _reg("rgtester14")
    assert r.status_code == 201
    rid = r.json()["data"]["record_id"]
    with get_session() as s:
        row = s.get(M.OwnershipRecord, rid)
    assert row.registration_state == "REG-INTERNAL"
    assert row.third_party_effect is False


# ---------------------------------------------------------------- RG-3

def test_rg3_national_blocked_in_construction():
    """RG-3＋效力边界5：建设期不受理 REG-NATIONAL（国家登记机构＝外部依赖，
    开通后同一路径追加并须携 certificate_no）。"""
    r = _reg("rgtester15", registration_state="REG-NATIONAL",
             certificate_no="CERT-TEST-001")
    assert r.status_code == 400 and "RG-3" in r.text


def test_rg3_national_without_cert_also_blocked():
    """RG-3 否情形补：REG-NATIONAL 无 certificate_no 同样 400（不缺漏）。"""
    r = _reg("rgtester16", registration_state="REG-NATIONAL")
    assert r.status_code == 400


# ------------------------------------------------------- 效力边界附项

def test_reg_none_must_not_claim_third_party_effect():
    """REG-NONE 不得声明对抗第三人效力。"""
    r = _reg("rgtester17", registration_state="REG-NONE", third_party_effect=True)
    assert r.status_code == 400


def test_evidence_required_fail_closed():
    """每态必带 evidence：空缺 → 400。"""
    h = _auth("rgtester18")
    r = client.post("/api/v1/ownership/register", json={
        "work_title": "无依据样例", "owner_ref": "did:tdca:rgtester18",
        "source_lineage": "regthree 测试谱系"}, headers=h)
    assert r.status_code == 400 and "evidence" in r.text


def test_as_of_defaults_to_registration_date():
    """as_of 缺省＝登记日（YYYY-MM-DD）。"""
    r = _reg("rgtester19")
    assert r.status_code == 201
    as_of = r.json()["data"]["registration"]["as_of"]
    assert len(as_of) == 10 and as_of[4] == "-"


# ---------------------------------------------------------------- RG-5

def test_rg5_catalog_shows_full_display_name():
    """RG-5 匿名目录面：REG-INTERNAL 显全称，无简写「已登记」裸字样。"""
    _reg("rgtester20")
    r = client.get("/api/v1/ownership/catalog")
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    assert "登记态" in d["public_fields"]
    internal = [i for i in d["items"] if i["登记态"] == "内部登记（未接通国家登记）"]
    assert internal, "目录面应至少一条内部登记全称"
    assert all(i["登记态"] != "已登记" for i in d["items"])


def test_rg5_rules_lists_three_states():
    """/rules 口径面列三态与 RG 条目（机读可核）。"""
    h = _auth("rgtester21")
    r = client.get("/api/v1/ownership/rules", headers=h)
    assert r.status_code == 200
    d = r.json()["data"]
    states = {x["state"] for x in d["registration_states"]}
    assert states == THREE
    for k in ("rg1", "rg2", "rg3", "rg4", "rg5"):
        assert k in d["registration_rules"]
