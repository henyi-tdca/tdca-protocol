# -*- coding: utf-8 -*-
"""VERIFYFACE-001 两项机验（TDCA-HANDOFF-EXEC-L1SI250-VERIFYFACE-001）。

项1 NCA 公开查询/复算入口：
  - GET /api/v1/audit/nca/{nca_id} 匿名可读（ riding audit 白名单面）
  - 十三字段之外至少返 ① 件体 sha256（可导得时）② prev_nca ③ ts ④ data_nature
  - 复算方法一句：rec_hash 公开口径（rec_hash_of），第三方独立重算 == 端点 rec_hash
  - 未知序号 404（⛔ 臆造）；S-1 自查：无实名/凭据列入响应
项2 目录过滤：
  - record_id 精确过滤后 count==1 且 record_id 相符
  - state 三值过滤；未知参数 400（⛔ 静默返全量）；无参仍返全量
"""
import hashlib

import pytest
from fastapi.testclient import TestClient

import api_v1
from app import app
from db import get_session
from db import models as M

client = TestClient(app)

_PW = "VerifyFace-pass-2026"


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


def _reg(uname, **over):
    body = {"work_title": "VERIFYFACE 样例《登记》", "owner_ref": f"did:tdca:{uname}",
            "source_lineage": "verifyface 测试谱系",
            "evidence": "SELFLIC-自许可件-测试依据"}
    body.update(over)
    return client.post("/api/v1/ownership/register", json=body, headers=_auth(uname))


# ---------------------------------------------------------------- 项1

def test_nca_view_anonymous_ok_and_fields():
    """项1：匿名 GET /audit/nca/{id} 200；prev_nca/ts/data_nature/rec_hash 齐。"""
    r = _reg("vface01")
    assert r.status_code == 201, r.text[:200]
    nca = r.json()["data"]["nca_ref"]
    v = client.get(f"/api/v1/audit/nca/{nca}")   # 匿名（无 Authorization 头）
    assert v.status_code == 200, v.text[:300]
    d = v.json()["data"]
    # B1NARROW-001-AMEND-2 字段终表：data 层只留件号/链字段/逐件哈希＋recalc_method
    assert d["nca_id"] == nca
    assert d["prev_nca"] in ("GENESIS",) or d["prev_nca"].startswith("NCA-")
    assert d["rec_hash"] and len(d["rec_hash"]) == 16
    assert d["prev_hash"] is not None
    assert "sha256(" in d["recalc_method"]
    for removed in ("actor", "action", "artifact_path", "handshake_id", "ts",
                    "data_nature", "subject_ref", "authz_ref", "compare_result",
                    "permission", "note"):
        assert removed not in d, f"收窄后仍出 {removed}"
    # 信封层：保留 nca_watermark，移除 ts/data_nature
    assert v.json()["nca_watermark"].startswith("sha256:")
    assert "ts" not in v.json() and "data_nature" not in v.json()


def test_nca_view_recalc_matches():
    """项1 复算判据：第三方按公开口径独立重算 rec_hash == 端点返回值。"""
    r = _reg("vface02")
    nca = r.json()["data"]["nca_ref"]
    d = client.get(f"/api/v1/audit/nca/{nca}").json()["data"]
    # AMEND-2 后响应不含复算口径九字段（actor 等已移出公开面）——判据改为：
    # 按公开口径（api_v1.rec_hash_of 逐字公开）对库行独立重算 == 端点 rec_hash。
    with get_session() as s:
        row = s.get(M.NcaChain, nca)
        recomputed = api_v1.rec_hash_of(
            row.nca_id, row.prev_nca, row.action, row.actor,
            row.artifact_path, row.sha256_8, row.handshake_id,
            row.data_provenance, row.ts)
    assert recomputed == d["rec_hash"], "独立复算 != 端点 rec_hash（行被改写或口径漂移）"


def test_nca_view_artifact_sha256_from_upload():
    """项1：artifact_path 内嵌 sha256:<16> 时回填件体全哈希（uploads 账本）。"""
    r = _reg("vface03")
    nca = r.json()["data"]["nca_ref"]
    # 造一条带 sha256: 内嵌径的链行（直接落库，模拟 upload 类存证径）
    sha_body = hashlib.sha256(b"verifyface-artifact").hexdigest()
    sha16 = sha_body[:16].upper()
    with get_session() as s:
        row = M.NcaChain(
            nca_id="NCA-WEB-vf" + "0" * 9, prev_nca=nca, action="U1Upload",
            actor="vface03", artifact_path=f"/data/uploads/{sha16}.json#sha256:{sha16}",
            sha256_8=sha_body[:8], data_provenance="real", ts="2026-12-12T00:00:00Z",
            rec_hash="VF" + "0" * 14, prev_hash="X", anchor_ok=0, detached=0)
        s.add(row)
        s.commit()
        up = M.UploadRecord(
            upload_id="UPL-VFTEST0001", username="vface03", sha256=sha_body,
            sha256_16=sha16, size_bytes=24, original_filename="vf.json",
            accept_category="结构化数据", stored_path=f"/data/uploads/{sha16}.json",
            nca_ref=row.nca_id, created_at="2026-12-12T00:00:00Z")
        s.add(up)
        s.commit()
        vf_nca_id = row.nca_id
    d = client.get(f"/api/v1/audit/nca/{vf_nca_id}").json()["data"]
    assert d["artifact_sha256_16"] == sha16
    assert d["artifact_sha256"] == sha_body


def test_nca_view_unknown_404():
    """项1：未知序号 404（⛔ 臆造返回）。"""
    v = client.get("/api/v1/audit/nca/NCA-WEB-deadbeefcafe")
    assert v.status_code == 404


def test_nca_view_no_sensitive_fields():
    """S-1 自查：响应键集无实名/凭据形态字段（password/token/secret/id_card/phone）。"""
    r = _reg("vface04")
    nca = r.json()["data"]["nca_ref"]
    d = client.get(f"/api/v1/audit/nca/{nca}").json()["data"]
    banned = ("password", "token", "secret", "id_card", "phone", "credential", "key")
    leaks = [k for k in d if any(b in k.lower() for b in banned)]
    assert leaks == [], f"S-1：响应含敏感形态键：{leaks}"


# ---------------------------------------------------------------- 项2

def test_catalog_filter_record_id():
    """项2：record_id 精确过滤——count==1 且相符。"""
    r = _reg("vface05")
    rid = r.json()["data"]["record_id"]
    v = client.get("/api/v1/ownership/catalog", params={"record_id": rid})
    assert v.status_code == 200, v.text[:300]
    d = v.json()["data"]
    assert d["count"] == 1
    assert d["items"][0]["record_id"] == rid


def test_catalog_filter_state():
    """项2：state 过滤——所返件登记态全等于所滤值。"""
    _reg("vface06", registration_state="REG-INTERNAL")
    v = client.get("/api/v1/ownership/catalog", params={"state": "REG-INTERNAL"})
    assert v.status_code == 200
    d = v.json()["data"]
    assert d["count"] >= 1
    assert all(i["登记态"] == "内部登记（未接通国家登记）" for i in d["items"])


def test_catalog_unknown_param_400():
    """项2：未知参数 400 明示（⛔ 静默返全量）。"""
    v = client.get("/api/v1/ownership/catalog", params={"owner": "x"})
    assert v.status_code == 400 and "未知参数" in v.text


def test_catalog_bad_state_400():
    """项2：state 值域外 400（fail-closed）。"""
    v = client.get("/api/v1/ownership/catalog", params={"state": "REG-SPACE"})
    assert v.status_code == 400


def test_catalog_no_param_full_list():
    """项2 兼容：无参仍返全量（不破坏旧行为）。"""
    _reg("vface07")
    v = client.get("/api/v1/ownership/catalog")
    assert v.status_code == 200
    assert v.json()["data"]["count"] >= 1
