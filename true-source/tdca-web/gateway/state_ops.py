# -*- coding: utf-8 -*-
"""
SITESTATE-002 D 段·站点状态面三态只读端点 —— GET /api/v1/state/{asset|event|anchor}（匿名只读）。

登记凭据（⭐ 在册端点登记 ⭐）：TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002 §二之三
  ——在册不另建仓内端点表，三端点登记以该件为凭；实现处引件号如上。⛔ 未登记上线（照
  DESIGN-L1SI237-STATEFACE-001 §二之三硬约 4）。

口径（照 TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002 §二，照此实现 ⛔ 再推）：
  §二之一 space 推导（自上而下优先级）：
    1) data_provenance='simulated'        → space='sandbox'
    2) 负空间留痕（被拒/被拦审计记录）    → space='negative'（⭐ 现无专表 ⟹ 空集，
       端点级标 negative_source='absent'，⛔ 造数）
    3) 真实产生且已生效/在役              → space='positive'
    4) 皆不符或源表无 provenance 列       → space='NA' 且 space_source='unresolved'
       （⭐ ⛔ 计入 positive、⛔ 前端补算）
  §二之二 三态映射：
    asset  ← ownership_records：asset_id←record_id；state_raw←status 透传；
             state 归一 registered/amended→owned、cancelled→dormant、其余→NA；
             anchor_tier 源表无列 ⟹ 显式 'NA'＋anchor_tier_source='not_present'；
             as_of←updated_at。licensed/in_use 现无源 ⟹ 显式 NA，⛔ 以 owned 代。
    event  ← copyright_events／tax_events／governance_events 三源并出（逐条带 event_source）；
             stage←event_type／type／op 透传；as_of←created_at／ts。
    anchor ← user_anchors：anchor_id←username；tier←anchor_tier 五值全收（未定档→tier_norm='NA'，
             原值入 tier_raw）；bound_subject_kind←anchor_kind（notifier→通知机、
             realname-phone→实名手机、NULL→NA）；valid_from←verified_at（空则 created_at，
             标 valid_from_source）；supersedes 源表无列 ⟹ null＋supersedes_source='not_present'；
             as_of←updated_at。

硬约（DESIGN §二之三）：
  1) 只读：⛔ 任何写方法；OPTIONS 如实 405＋Allow: GET（Starlette 路由自动）。
  2) 逐条带 space／as_of／source，⛔ 聚合后丢字段。
  3) 仿真与受控试验读数 ⛔ 混入正空间：space 推导如实标 sandbox（§二之一序 1 之裁定），
     ⛔ 标 positive。
  4) fail-closed：源表不可用 ⟹ 503＋code=TDCA-E-STATE-{ASSET|EVENT|ANCHOR}-UNAVAILABLE，
     ⛔ 返空数组充「无异常」。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select

try:  # fail-closed：db 包或模型不可载 ⟹ 端点级 503，⛔ 放行后补
    from db import get_session
    from db import models as M
    _LOAD_ERROR = None
except Exception as exc:  # pragma: no cover
    get_session = None
    M = None
    _LOAD_ERROR = repr(exc)

router = APIRouter(prefix="/api/v1/state", tags=["state"])

REGISTRY_REF = "TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002"  # §二之三：登记以本件为凭


def _unavailable(kind: str) -> JSONResponse:
    return JSONResponse(
        {"error": f"state source unavailable: {kind}", "detail": f"数据层载入失败：{_LOAD_ERROR}",
         "code": f"TDCA-E-STATE-{kind.upper()}-UNAVAILABLE", "registry": REGISTRY_REF},
        status_code=503,
    )


def _db_error(kind: str, exc: Exception) -> JSONResponse:
    return JSONResponse(
        {"error": f"state source unavailable: {kind}", "detail": f"{type(exc).__name__}: {exc}",
         "code": f"TDCA-E-STATE-{kind.upper()}-UNAVAILABLE", "registry": REGISTRY_REF},
        status_code=503,
    )


def _space_of(provenance: str | None, has_provenance_col: bool = True) -> tuple[str, str]:
    """§二之一 space 推导（优先级 1/3/4；优先级 2 之 negative 无源表，见端点级 negative_source）。"""
    if not has_provenance_col:
        return "NA", "unresolved"
    if provenance == "simulated":
        return "sandbox", "data_provenance"
    if provenance == "real":
        return "positive", "effective"
    return "NA", "unresolved"


_ASSET_STATE_NORM = {"registered": "owned", "amended": "owned", "cancelled": "dormant"}


def _asset_row(r) -> dict:
    space, space_source = _space_of(getattr(r, "data_provenance", None))
    return {
        "asset_id": r.record_id,
        "state": _ASSET_STATE_NORM.get(r.status, "NA"),
        "state_raw": r.status,
        "space": space,
        "space_source": space_source,
        "anchor_tier": "NA",
        "anchor_tier_source": "not_present",  # §二之二：源表无列，⛔ 以 owned 代
        "as_of": r.updated_at,
        "source": "ownership_records",
    }


def _event_row(event_id: str, stage: str, provenance: str | None, as_of: str, source: str) -> dict:
    space, space_source = _space_of(provenance)
    return {
        "event_id": event_id,
        "stage": stage,
        "space": space,
        "space_source": space_source,
        "as_of": as_of,
        "source": source,
        "event_source": source,  # §二之二：三源并出，逐条带 event_source
    }


_ANCHOR_KIND_NORM = {"notifier": "通知机", "realname-phone": "实名手机"}


def _anchor_row(a) -> dict:
    space, space_source = _space_of(getattr(a, "data_provenance", None))
    tier_raw = a.anchor_tier
    tier_norm = {"固锚级": "固锚", "移锚级": "移锚", "记名级": "记名",
                 "未达门槛": "未达门槛"}.get(tier_raw, "NA")  # 未定档→NA（⛔ 计入「有锚」）
    if a.verified_at:
        valid_from, valid_from_source = a.verified_at, "verified_at"
    else:
        valid_from, valid_from_source = a.created_at, "created_at"
    return {
        "anchor_id": a.username,
        "tier": tier_raw,
        "tier_norm": tier_norm,
        "tier_raw": tier_raw,
        "bound_subject_kind": _ANCHOR_KIND_NORM.get(a.anchor_kind or "", "NA"),
        "valid_from": valid_from,
        "valid_from_source": valid_from_source,
        "supersedes": None,
        "supersedes_source": "not_present",  # §二之二：源表无顶替关系列
        "space": space,
        "space_source": space_source,
        "as_of": a.updated_at,
        "source": "user_anchors",
    }


def _summary(items: list[dict]) -> dict:
    by_space: dict[str, int] = {}
    for it in items:
        by_space[it["space"]] = by_space.get(it["space"], 0) + 1
    return {"total": len(items), "by_space": by_space}


@router.get("/asset")
def state_asset(asset_id: str | None = Query(default=None)):
    """资产态（⭐ 只读 ⭐）：ownership_records 逐条映射；?asset_id= 取单；源表不可用 503 fail-closed。"""
    if get_session is None:
        return _unavailable("asset")
    try:
        with get_session() as s:
            q = select(M.OwnershipRecord)
            if asset_id:
                q = q.where(M.OwnershipRecord.record_id == asset_id)
            rows = [_asset_row(r) for r in s.execute(q).scalars().all()]
    except Exception as exc:
        return _db_error("asset", exc)
    if asset_id:
        if not rows:
            return JSONResponse({"error": "asset not found", "asset_id": asset_id,
                                 "code": "TDCA-E-STATE-ASSET-NOTFOUND", "registry": REGISTRY_REF},
                                status_code=404)
        return {**rows[0], "registry": REGISTRY_REF}
    return {"items": rows, "summary": _summary(rows), "registry": REGISTRY_REF,
            "negative_source": "absent"}  # §二之二：负空间留痕现无专表，如实标空集 ⛔造数


@router.get("/event")
def state_event(event_id: str | None = Query(default=None)):
    """事件态（⭐ 只读 ⭐）：copyright_events／tax_events／governance_events 三源并出；?event_id= 取单。"""
    if get_session is None:
        return _unavailable("event")
    try:
        with get_session() as s:
            rows = [
                _event_row(c.event_id, c.event_type, c.data_provenance, c.created_at, "copyright_events")
                for c in s.execute(select(M.CopyrightEvent)).scalars().all()
            ] + [
                _event_row(t.event_id, t.type, t.data_provenance, t.ts, "tax_events")
                for t in s.execute(select(M.TaxEvent)).scalars().all()
            ] + [
                _event_row(f"GOV-{g.id}", g.op, g.data_provenance, g.ts, "governance_events")
                for g in s.execute(select(M.GovernanceEvent)).scalars().all()
            ]
    except Exception as exc:
        return _db_error("event", exc)
    if event_id:
        hit = [r for r in rows if r["event_id"] == event_id]
        if not hit:
            return JSONResponse({"error": "event not found", "event_id": event_id,
                                 "code": "TDCA-E-STATE-EVENT-NOTFOUND", "registry": REGISTRY_REF},
                                status_code=404)
        return {**hit[0], "registry": REGISTRY_REF}
    return {"items": rows, "summary": _summary(rows), "registry": REGISTRY_REF,
            "negative_source": "absent"}


@router.get("/anchor")
def state_anchor(anchor_id: str | None = Query(default=None)):
    """锚态（⭐ 只读 ⭐）：user_anchors 逐条映射（五值全收，未定档→tier_norm=NA）；?anchor_id= 取单。"""
    if get_session is None:
        return _unavailable("anchor")
    try:
        with get_session() as s:
            q = select(M.UserAnchor)
            if anchor_id:
                q = q.where(M.UserAnchor.username == anchor_id)
            rows = [_anchor_row(a) for a in s.execute(q).scalars().all()]
    except Exception as exc:
        return _db_error("anchor", exc)
    if anchor_id:
        if not rows:
            return JSONResponse({"error": "anchor not found", "anchor_id": anchor_id,
                                 "code": "TDCA-E-STATE-ANCHOR-NOTFOUND", "registry": REGISTRY_REF},
                                status_code=404)
        return {**rows[0], "registry": REGISTRY_REF}
    return {"items": rows, "summary": _summary(rows), "registry": REGISTRY_REF,
            "negative_source": "absent"}
