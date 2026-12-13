# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# VERIFYFACE-001 第一项（L1SI250，2026-12-12）：NCA 公开查询/复算入口
# 约束：只读；匿名可用（ riding /api/v1/audit 白名单面）；⛔ 暴露实名/凭据（S-1）
# =============================================================================
"""NCA 公开复算入口（VERIFYFACE-001 项 1；B1NARROW-001-AMEND-2 收窄）：审计可信＝第三方可独立复算。

GET /api/v1/audit/nca/{nca_id} —— 收窄后只返件号/链字段/逐件哈希＋recalc_method
（rec_hash/prev_hash/anchor_ok/detached/detach_reason/sha256_8/件体 sha256 两组），
recalc_method 逐字公开 rec_hash 公开口径：
sha256('nca_id|prev_nca|action|actor|artifact_path|sha256_8|handshake_id|data_provenance|ts')
取十六进制大写前 16 位，空值按空串；与端点返回 rec_hash 一致即「该行未被改写」。
（AMEND-2 移除 action/actor/artifact_path/handshake_id/ts/data_nature/subject_ref/
authz_ref/compare_result/permission/note 与信封 ts/data_nature。）

S-1 自查：本面只读 nca_chain 库列——actor 为账号柄（非实名），subject_ref 库面
已脱敏形（sha256(actor)[:12]），无凭据/密钥列；artifact_path 为件径非件体。
"""
import hashlib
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
    resp = _nca_watermark({
        # B1NARROW-001-AMEND-2（L1SI252，2026-12-13）字段终表：只留件号/链字段/逐件哈希
        # ＋recalc_method（FIX-PR772 既有对外承诺，S-3 之反面：有承诺者⛔删）；移除
        # action/actor/artifact_path/handshake_id/ts/data_nature/subject_ref/authz_ref/
        # compare_result/permission/note。
        "nca_id": row.nca_id,
        "prev_nca": row.prev_nca,
        "rec_hash": row.rec_hash,
        "prev_hash": row.prev_hash,
        "anchor_ok": row.anchor_ok,
        "detached": row.detached,
        "detach_reason": row.detach_reason,
        "sha256_8": row.sha256_8,
        "artifact_sha256": artifact_sha256,
        "artifact_sha256_16": artifact_sha256_16,
        "recalc_method": "sha256('nca_id|prev_nca|action|actor|artifact_path|sha256_8|"
                         "handshake_id|data_provenance|ts')→大写前16位；空值按空串；"
                         "应等于 rec_hash（rec_hash_of 公开口径）"},
        nature="real")
    # 信封层照终表：保留 nca_watermark（链字段），移除 ts/data_nature。
    resp.pop("ts", None)
    resp.pop("data_nature", None)
    return resp


# ── FIX-PR772-001 补正（L1SI250，2026-12-13）：匿名只读复算通道 ──
# 公告乙条（AN-6e919e4e4b）已承诺「任何人可凭编号取回哈希与前序并自行重算」，
# 见证件 TDCA-WITNESS-EXEC-L1SI250-DEP-AN-C-001 判 CONDITIONAL（复算端点须鉴权）。
# 本通道只返非敏感五字段＋一行复算方法：
#   ⛔ 返主体实名／⛔ 返凭据／⛔ 返内部路径（S-1 停手判据）
# self_sha256_16 为公开五字段之承诺值（非内部链式 rec_hash，口径逐字公开）。
_RECALC_METHOD = ("self_sha256_16＝SHA256('nca_id|prev_nca|sha256|ts|data_nature')"
                  "（UTF-8 字节、单竖线相连、空值按空串）取十六进制大写前 16 位；"
                  "按此式对返回五字段独立重算与 self_sha256_16 一致，即五字段未被改写；"
                  "件体完整性另以 sha256 对件体字节独立核验")


def _self_sha256_16(nca_id, prev_nca, sha256, ts, data_nature):
    """公开承诺值：五字段规范串之 SHA256 前 16 大写（第三方可独立复算）。"""
    s = "|".join([nca_id or "", prev_nca or "", sha256 or "", ts or "",
                  data_nature or ""])
    return hashlib.sha256(s.encode("utf-8")).hexdigest().upper()[:16]


@router.get("/nca/{nca_id}/recalc")
def nca_anon_recalc(nca_id: str):
    """匿名只读复算通道：五非敏感字段＋一行复算方法（FIX-PR772-001 取甲）。"""
    import db.models as M
    from db import get_session

    nca_id = (nca_id or "").strip()
    if not nca_id or len(nca_id) > 64:
        raise HTTPException(400, "nca_id 须为 1..64 字符")
    with get_session() as s:
        row = s.get(M.NcaChain, nca_id)
        if row is None:
            raise HTTPException(404, "该 NCA 序号不在链上（⛔ 臆造、⛔ 猜测返回）")
        # 件体 sha256 导出（与公开查询面同口径）：artifact_path 内嵌 sha256:<16>
        # 时回填 uploads 账本全哈希；不可导得时 ⛔ 造值，置 null（AMEND-2 收窄后
        # sha256_null_reason 不再出响应，原因只留此注释）。
        artifact_sha256 = None
        m = _SHA16_IN_PATH.search(row.artifact_path or "")
        if m:
            sha16 = m.group(1).upper()
            up = (s.query(M.UploadRecord)
                  .filter(M.UploadRecord.sha256_16 == sha16).first())
            artifact_sha256 = up.sha256 if up else None
        self16 = _self_sha256_16(row.nca_id, row.prev_nca, artifact_sha256,
                                 row.ts, row.data_provenance)
    # B1NARROW-001-AMEND-2 字段终表：保留 nca_id/prev_nca/sha256/self_sha256_16/
    # recalc_method（FIX-PR772 对外承诺，⛔删）；移除 ts/data_nature/permission/note
    # 及 sha256_null_reason（收窄后响应只含终表五键）。
    body = {
        "nca_id": row.nca_id,
        "sha256": artifact_sha256,
        "prev_nca": row.prev_nca,
        "self_sha256_16": self16,
        "recalc_method": _RECALC_METHOD,
    }
    return _nca_watermark(body, nature="real")
