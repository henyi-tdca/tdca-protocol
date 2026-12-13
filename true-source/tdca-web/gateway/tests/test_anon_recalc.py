# -*- coding: utf-8 -*-
"""FIX-PR772-001 补正机验（TDCA-HANDOFF-EXEC-L1SI250-FIX-PR772-001）。

匿名只读复算通道（B1NARROW-001-AMEND-2 收窄后）：
  - GET /api/v1/audit/nca/{nca_id}/recalc 无 Cookie 无 token 可读
  - 只返 nca_id/sha256/prev_nca/self_sha256_16＋一行复算方法（ts/data_nature/permission/
    note/sha256_null_reason 已移出公开面）
  - 按公开承诺式对库行五值独立重算 == self_sha256_16（响应不再含 ts/data_nature，
    取值走库行，判据不变）
  - ⛔ 主体实名／⛔ 凭据／⛔ 内部路径：键值双重扫描零命中（S-1）
  - 未知序号 404（⛔ 臆造）；畸形输入 400
"""
import hashlib

from fastapi.testclient import TestClient

import api_v1
from app import app
from db import get_session
from db import models as M

client = TestClient(app)

_PW = "AnonRecalc-pass-2026"


def _auth(uname):
    client.post("/api/v1/auth/register", json={
        "username": uname, "password": _PW,
        "agree_contract": True, "contract_version": "V1.0"})
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": _PW})
    assert r.status_code == 200, r.text[:200]
    return {"Authorization": r.json()["data"]["token"]}


def _reg(uname):
    return client.post("/api/v1/ownership/register", json={
        "work_title": "ANONRECALC 样例《登记》", "owner_ref": f"did:tdca:{uname}",
        "source_lineage": "anon-recalc 测试谱系",
        "evidence": "SELFLIC-自许可件-测试依据"}, headers=_auth(uname))


def _recompute(nca_id, prev_nca, sha256, ts, data_nature):
    # AMEND-2 后响应不含 ts/data_nature——承诺式五值中的 ts/data_nature 取库行，
    # sha256 取响应回填值（不可导得时为空串，同服务端口径）。
    s = "|".join([nca_id or "", prev_nca or "", sha256 or "",
                  ts or "", data_nature or ""])
    return hashlib.sha256(s.encode("utf-8")).hexdigest().upper()[:16]


def _row5(nca_id):
    """库行取承诺式所需的 ts/data_provenance（响应已不出此二字段）。"""
    with get_session() as s:
        row = s.get(M.NcaChain, nca_id)
        return row.ts, row.data_provenance


def test_anon_recalc_anonymous_ok_five_fields():
    """匿名（无 Authorization 头）200；五非敏感字段＋方法行齐。"""
    r = _reg("arec01")
    assert r.status_code == 201, r.text[:200]
    nca = r.json()["data"]["nca_ref"]
    v = client.get(f"/api/v1/audit/nca/{nca}/recalc")
    assert v.status_code == 200, v.text[:300]
    d = v.json()["data"]
    # AMEND-2 终表五键；收窄字段零残留
    assert set(d.keys()) == {"nca_id", "sha256", "prev_nca",
                             "self_sha256_16", "recalc_method"}, d.keys()
    assert d["nca_id"] == nca
    assert len(d["self_sha256_16"]) == 16
    assert "SHA256" in d["recalc_method"]


def test_anon_recalc_independent_recompute_matches():
    """判据：按方法对返回值独立重算 == self_sha256_16。"""
    r = _reg("arec02")
    nca = r.json()["data"]["nca_ref"]
    d = client.get(f"/api/v1/audit/nca/{nca}/recalc").json()["data"]
    ts, prov = _row5(nca)
    assert _recompute(d["nca_id"], d["prev_nca"], d["sha256"], ts,
                      prov) == d["self_sha256_16"], "独立复算 != self_sha256_16"


def test_anon_recalc_artifact_sha256_participates():
    """件体 sha256 可导得时：回填值参与承诺式；改一字节承诺值即变。"""
    r = _reg("arec03")
    nca = r.json()["data"]["nca_ref"]
    sha_body = hashlib.sha256(b"anon-recalc-artifact").hexdigest()
    sha16 = sha_body[:16].upper()
    with get_session() as s:
        row = M.NcaChain(
            nca_id="NCA-WEB-ar" + "0" * 10, prev_nca=nca, action="U1Upload",
            actor="arec03", artifact_path=f"/data/uploads/{sha16}.json#sha256:{sha16}",
            sha256_8=sha_body[:8], data_provenance="real", ts="2026-12-13T00:00:00Z",
            rec_hash="AR" + "0" * 14, prev_hash="X", anchor_ok=0, detached=0)
        s.add(row)
        s.commit()
        s.add(M.UploadRecord(
            upload_id="UPL-AREC000001", username="arec03", sha256=sha_body,
            sha256_16=sha16, size_bytes=24, original_filename="ar.json",
            accept_category="结构化数据", stored_path=f"/data/uploads/{sha16}.json",
            nca_ref=row.nca_id, created_at="2026-12-13T00:00:00Z"))
        s.commit()
        ar_nca_id = row.nca_id
    d = client.get(f"/api/v1/audit/nca/{ar_nca_id}/recalc").json()["data"]
    assert d["sha256"] == sha_body
    ts, prov = _row5(ar_nca_id)
    assert _recompute(d["nca_id"], d["prev_nca"], d["sha256"], ts,
                      prov) == d["self_sha256_16"]
    tampered = hashlib.sha256(b"tampered").hexdigest()
    assert _recompute(d["nca_id"], d["prev_nca"], tampered, ts,
                      prov) != d["self_sha256_16"], "件体哈希改后承诺值应漂移"


def test_anon_recalc_s1_zero_sensitive():
    """S-1：响应键值双重扫描——实名/凭据/内部路径零命中。"""
    r = _reg("arec04")
    nca = r.json()["data"]["nca_ref"]
    d = client.get(f"/api/v1/audit/nca/{nca}/recalc").json()["data"]
    banned_keys = ("password", "token", "secret", "id_card", "phone",
                   "credential", "actor", "subject", "authz", "handshake",
                   "artifact_path", "action", "sha256_8", "path")
    leaks = [k for k in d if any(b in k.lower() for b in banned_keys)]
    assert leaks == [], f"S-1：响应含敏感形态键：{leaks}"
    banned_vals = ("/root/", "/data/", "tdca-site", "TDCA-SES", "Bearer")
    blob = str(d)
    hits = [b for b in banned_vals if b in blob]
    assert hits == [], f"S-1：响应含内部路径/凭据形态值：{hits}"


def test_anon_recalc_unknown_404():
    """未知序号 404（⛔ 臆造、⛔ 猜测返回）。"""
    v = client.get("/api/v1/audit/nca/NCA-WEB-deadbeefcafe/recalc")
    assert v.status_code == 404


def test_anon_recalc_bad_input_400():
    """畸形输入 400（fail-closed）。"""
    v = client.get("/api/v1/audit/nca/%20/recalc")
    assert v.status_code == 400
