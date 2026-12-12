# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# VERIFYFACE-001 第一项（L1SI250，2026-12-12）：NCA 公开查询/复算入口
# 约束：只读；匿名可用（ riding /api/v1/audit 白名单面）；⛔ 暴露实名/凭据（S-1）
# =============================================================================
"""NCA 公开复算入口（VERIFYFACE-001 项 1）：审计可信＝第三方可独立复算。

GET /api/v1/audit/nca/{nca_id} —— 按序号返 nca_chain 全字段
（十三字段之外另给 ① 件体 sha256（可导得时）② prev_nca ③ ts ④ data_nature），
并附单件复算方法一句：rec_hash 公开口径（api_v1.rec_hash_of 逐字公开）——
sha256('nca_id|prev_nca|action|actor|artifact_path|sha256_8|handshake_id|data_provenance|ts')
取十六进制大写前 16 位，空值按空串；与端点返回 rec_hash 一致即「该行未被改写」。

S-1 自查：本面只读 nca_chain 库列——actor 为账号柄（非实名），subject_ref 库面
已脱敏形（sha256(actor)[:12]），无凭据/密钥列；artifact_path 为件径非件体。
"""
import re

from fastapi import APIRouter, HTTPException  # noqa: E402

from api_v1 import _nca_watermark  # noqa: E402

router = APIRouter(prefix="/api/v1/audit", tags=["audit-nca"])

_SHA16_IN_PATH = re.compile(r"sha256:([0-9A-Fa-f]{16})")


@router.get("/nca/{nca_id}")
def nca_public_view(nca_id: str):
    """NCA 单件公开视图（只读）：全字段＋件体 sha256（可导得时）＋复算方法一句。"""
    import db.models as M
    from db import get_session

    nca_id = (nca_id or "").strip()
    if not nca_id or len(nca_id) > 64:
        raise HTTPException(400, "nca_id 须为 1..64 字符")
    with get_session() as s:
        row = s.get(M.NcaChain, nca_id)
        if row is None:
            raise HTTPException(404, "该 NCA 序号不在链上（⛔ 臆造、⛔ 猜测返回）")
        # 件体 sha256 导出：artifact_path 内嵌 sha256:<16> 时，回填 uploads 账本全哈希
        artifact_sha256 = None
        m = _SHA16_IN_PATH.search(row.artifact_path or "")
        if m:
            sha16 = m.group(1).upper()
            up = (s.query(M.UploadRecord)
                  .filter(M.UploadRecord.sha256_16 == sha16).first())
            artifact_sha256 = up.sha256 if up else None
            artifact_sha256_16 = sha16
        else:
            artifact_sha256_16 = None
    return _nca_watermark({
        "nca_id": row.nca_id,
        "prev_nca": row.prev_nca,
        "action": row.action,
        "actor": row.actor,
        "artifact_path": row.artifact_path,
        "sha256_8": row.sha256_8,
        "handshake_id": row.handshake_id,
        "data_nature": row.data_provenance,
        "ts": row.ts,
        "rec_hash": row.rec_hash,
        "prev_hash": row.prev_hash,
        "anchor_ok": row.anchor_ok,
        "detached": row.detached,
        "detach_reason": row.detach_reason,
        "subject_ref": row.subject_ref,
        "authz_ref": row.authz_ref,
        "compare_result": row.compare_result,
        "artifact_sha256": artifact_sha256,
        "artifact_sha256_16": artifact_sha256_16,
        "recalc_method": "sha256('nca_id|prev_nca|action|actor|artifact_path|sha256_8|"
                         "handshake_id|data_provenance|ts')→大写前16位；空值按空串；"
                         "应等于 rec_hash（rec_hash_of 公开口径）",
        "permission": "公开（匿名可用）",
        "note": "VERIFYFACE-001 项1：十三字段之外给件体sha256/prev_nca/ts/data_nature；"
                "件体sha256仅在可导得时给出（⛔ 造值）；actor为账号柄非实名"},
        nature="real")
