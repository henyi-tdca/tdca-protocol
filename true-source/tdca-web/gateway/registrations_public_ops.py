# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# FC-ID: TDCA-FC-PUBLIC-REG-001 | 目标函数: 首批三族内部权属登记·公域只读面
# 约束矩阵: HANDOFF-EXEC-L1SI204-RIGHTS-GENESIS-007（步4）——新建匿名只读面，
#           ⛔ 放开既有 401 登录面充数；⛔ 任何写操作；四项可查字段；
#           三组字与双向两行（TDCA-STD-PROOF-BOUNDARY-001 应用点3）逐字必带；
#           不公开四条零命中（内部编号／凭据密钥／自然人敏感信息／负空间词面）。
# 口径: 只读（GET）；仅列登记记录号 OR-G7-* 之首批记录（⛔ 带出表内其他记录）；
#       定名「内部权属登记（建设期）」（TDCA-AMEND-L1SI204-RIGHTS-STAGING-001），
#       ⛔ 「确权登记」。
# =============================================================================
from __future__ import annotations

import re
import sqlite3
from fastapi import APIRouter, HTTPException, Request

from api_v1 import _consumer_face_m1, _require_session_user  # noqa: E402  EVIDGATE-015 加门（会话鉴权复用既有权限模型）

router = APIRouter(prefix="/api/public/registrations", tags=["public-registrations"])

_DB = "/data/tdca.db"

_LABELS = {
    "stamp1": "建设期内部登记",
    "stamp2": "法定确权另行申请，正式实行时由国家可信版权链办理",
    "stamp3a": "获取方式 ≠ 已获授权",
    "stamp3b": "未登记者视为不存在",
    "provable": "本登记可证：内容于登记时点之字节与哈希、时间戳、提交主体标识、链上序号与前序衔接（第三方可复算）。",
    "not_provable": "本登记不可证：权利是否成立、作品是否独创、是否不侵害第三人权利、能否对抗第三人。",
}


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(_DB, timeout=15)
    c.row_factory = sqlite3.Row
    return c


def _fam_of(source_lineage: str) -> str:
    s = source_lineage or ""
    if "/regulations/" in s:
        return "regulation"
    if "cop-library" in s:
        return "cop-library"
    if "whitepaper" in s:
        return "whitepaper"
    return "other"


def _parse_note(note: str) -> dict:
    short = re.search(r"短值 ([0-9A-F]{16})", note or "")
    size = re.search(r"字节 (\d+)", note or "")
    return {"short": short.group(1) if short else None,
            "bytes": int(size.group(1)) if size else None}


# 内部编号式隐去（令 -007 §三「不公开四条」之内部编号式零命中）：
# 仅面侧遮蔽来源路径中的 TDCA-编号段（⛔ 动库动件；题名经核 645 条全净）。
_ID_PAT = re.compile(r"TDCA-[A-Z0-9-]*\d{3,}-?")

# SITE-003 T-1 第一步脱敏（2026-11-23）：展示层遮蔽链上 NCA 号本体
# （NCA-WEB-*）→「已存证」字样；⛔ 动库、⛔ 动 record_id（OR-G7-* 保留公开）、
# ⛔ 动 content_sha256_16（指纹锚保留公开）；判据＝公域响应体零 NCA-WEB- 命中。
_MASKED_NCA = "已存证"

# 备注节之链序遮蔽（T-1 补漏·站面直核实证）：库内备注原文含
# 「链序：NCA-WEB-*（前序 NCA-WEB-*）」，详页 note_section 直出即漏——
# 仅面侧换字，短值／字节等指纹锚原样保留。
_NCA_PAT = re.compile(r"NCA-WEB-[0-9a-f]+")


def _mask_note(note: str) -> str:
    return _NCA_PAT.sub(_MASKED_NCA, note or "")


def _mask_lineage(lineage: str) -> str:
    return _ID_PAT.sub("〔内部编号已隐去〕", lineage or "")


def _face() -> dict:
    """三组字＋双向两行（逐字常量，令 -007 §三）。"""
    return {
        "labels": [_LABELS["stamp1"], _LABELS["stamp2"],
                   _LABELS["stamp3a"], _LABELS["stamp3b"]],
        "proof_boundary": {
            "provable": _LABELS["provable"],
            "not_provable": _LABELS["not_provable"],
        },
    }


def _four_fields(rec: sqlite3.Row, meta: dict) -> dict:
    """四项可查字段（令 -002 §四 / -007 §三）。"""
    return {
        "ownership_info": {
            "登记题名": rec["work_title"],
            "登记记录号": rec["record_id"],
            "内容哈希短值": meta["short"],
            "字节数": meta["bytes"],
            "登记时间戳": rec["created_at"],
            "链上序号": _MASKED_NCA,
            "来源路径": _mask_lineage(rec["source_lineage"]),
        },
        "authorization_info": "本登记不含对外授权信息；授权凭据只记存在（备注位丙栏）。",
        "authorization_status": "无对外授权记录（未登记者视为不存在）。",
        "access_method": "站内公开阅读（制度栏／文库对应族面）；" + _LABELS["stamp3a"],
    }


@router.get("")
def registrations_list():
    """首批三族内部权属登记·匿名只读面（列表）。⛔ 开放写操作；⛔ 登录要求。"""
    with _conn() as c:
        rows = c.execute(
            "SELECT record_id,work_title,source_lineage,created_at,nca_ref,status,note"
            " FROM ownership_records WHERE record_id LIKE 'OR-G7-%' ORDER BY record_id").fetchall()
    items = []
    for r in rows:
        meta = _parse_note(r["note"])
        items.append({
            "record_id": r["record_id"],
            "title": r["work_title"],
            "family": _fam_of(r["source_lineage"]),
            "content_sha256_16": meta["short"],
            "registered_at": r["created_at"],
            "nca_ref": _MASKED_NCA,
            "status": r["status"],
        })
    out = {"face": "内部权属登记（建设期）", "count": len(items), "items": items}
    out.update(_face())
    out.update(_consumer_face_m1())  # M1FIX-001：M-1 三键顶层附加
    return out


@router.get("/{record_id}")
def registration_detail(record_id: str):
    """单条登记详页：四字段＋备注节＋三组字＋双向两行。"""
    if not re.fullmatch(r"OR-G7-[0-9A-F]{8}", record_id):
        raise HTTPException(404, "RECORD_NOT_FOUND: 登记记录不存在")
    with _conn() as c:
        r = c.execute(
            "SELECT record_id,work_title,owner_ref,expression_form,jurisdiction_branch,"
            " source_lineage,scene,status,note,nca_ref,created_at,updated_at"
            " FROM ownership_records WHERE record_id=? AND record_id LIKE 'OR-G7-%'",
            (record_id,)).fetchone()
    if r is None:
        raise HTTPException(404, "RECORD_NOT_FOUND: 登记记录不存在")
    meta = _parse_note(r["note"])
    out = {
        "face": "内部权属登记（建设期）",
        "family": _fam_of(r["source_lineage"]),
        "fields": _four_fields(r, meta),
        "note_section": _mask_note(r["note"]),
        "record_meta": {
            "提交主体标识": r["owner_ref"],
            "表达形式": r["expression_form"],
            "法域归口": r["jurisdiction_branch"],
            "登记状态": r["status"],
            "updated_at": r["updated_at"],
        },
    }
    out.update(_face())
    return out


@router.get("/{record_id}/evidence")
def registration_evidence(record_id: str, request: Request):
    """证据包导出（四栏一式·只读；令 -004 §三）。

    仅供向法定机构提交与内部留档；⛔ 公开发布。
    EVIDGATE-015（2026-11-23，创始人取甲续令）：步 2 加门——本会话鉴权
    （复用既有权限模型，⛔ 新建门系）；匿名 401 fail-closed，授权后 8 项
    复算必需字段全量可取、复算功能不废（⛔ 遮蔽链号·⛔ 改输出结构·S-2 停手线）。"""

    _require_session_user(request)
    if not re.fullmatch(r"OR-G7-[0-9A-F]{8}", record_id):
        raise HTTPException(404, "RECORD_NOT_FOUND: 登记记录不存在")
    with _conn() as c:
        r = c.execute(
            "SELECT record_id,work_title,source_lineage,note,nca_ref,created_at"
            " FROM ownership_records WHERE record_id=? AND record_id LIKE 'OR-G7-%'",
            (record_id,)).fetchone()
        ch = c.execute(
            "SELECT nca_id,prev_nca,ts,rec_hash,prev_hash FROM nca_chain WHERE nca_id=?",
            (r["nca_ref"],)).fetchone() if r else None
    if r is None:
        raise HTTPException(404, "RECORD_NOT_FOUND: 登记记录不存在")
    note = r["note"] or ""
    full = re.search(r"内容哈希（sha256）：([0-9A-F]{64})", note)
    short = re.search(r"短值 ([0-9A-F]{16})", note)
    size = re.search(r"字节 (\d+)", note)
    # SITE-003 T-1 边界（2026-11-23）：本端点为证据包导出（自声明仅供法定机构
    # 提交与内部留档、⛔ 公开发布），链段字段（当条链号／前序衔接）为其复算功能
    # 正本，第一步遮蔽 ⛔ 覆盖此端点；是否升公域门或改自声明，另案候裁。
    return {
        "用途声明": "本导出仅供向法定机构提交与内部留档，⛔ 公开发布；不含签名值与姓名。",
        "栏一_件名与路径": {"件名（净名）": r["work_title"], "路径": _mask_lineage(r["source_lineage"])},
        "栏二_内容哈希与字节": {
            "sha256 全值": full.group(1) if full else None,
            "sha256 短值": short.group(1) if short else None,
            "字节数": int(size.group(1)) if size else None,
        },
        "栏三_登记时间戳与记录号": {
            "登记时间戳": r["created_at"], "登记记录号": r["record_id"],
        },
        "栏四_链段": {
            "当条链号": ch["nca_id"] if ch else None,
            "前序衔接": ch["prev_nca"] if ch else None,
            "链记录时间": ch["ts"] if ch else None,
            "当条自哈希": ch["rec_hash"] if ch else None,
            "前序哈希": ch["prev_hash"] if ch else None,
        },
    }

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/")
def empty_segment_registrations_f3a():
    """FINAL3-001 段A：/（前缀根）/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/（前缀根）/ ⛔为空（FINAL3-001 段A）")


