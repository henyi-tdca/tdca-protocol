# -*- coding: utf-8 -*-
"""
B-7 线索池（TDCA-HANDOFF-EXEC-L1SI254-UXWRITE-B7KICK-001，判据照 POOL-001/UXWRITE-008）：

公开面（低门槛可收，含未注册）：
- POST /api/v1/clue-pool：提交线索（201）——每条必带「未认定」；限流每来源每分钟 10 条、
  单日 200 条（可调，调后回报实际值），超额 429 明确错误（挂 TDCA-E-RES-RES-001），
  ⛔ 静默丢弃；只收不回（⛔ 收个人身份信息：载荷只含线索正文＋可选页面路径）。
- GET  /api/v1/clue-pool/count：公开面只出条数（⛔ 正文）。

运维面（/api/v1/ops/clue-pool，会话＋operator/founder；机面 O-1 照 ops_auth_gate）：
- GET  ""：清单（状态过滤；⛔ 此面不外发）。
- POST /{clue_id}/adjudicate：未认定 → 已认定，记谁认定、何时（件 1）；已认定幂等。
- POST /cleanup：软清「未认定」条目（标「作废」，⛔ 物理删除、⛔ 破 append-only；
  ⛔ 清「已认定」、⛔ 清真实业务账 S-4）；清前导出留档＋五要素留痕（件 3）。
- GET  /cleanups：五要素清次清单（日期／条数／ID 清单／依据／执行者＋导出位置）。

界（硬条）：池 ≠ 链（升链须另件，⛔ 以改字段/改文案方式升级）；模拟写（B-5）⛔ 入池，
两套端点不复用同一路径；来源分级留空（待 CHANNEL-MCP-001 乙案①，⛔ 自造）。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from api_v1 import _consumer_face_m1, _nca_watermark  # noqa: E402
from db import models as M  # noqa: E402
from db import get_session, get_sessionmaker  # noqa: E402

try:
    from ops_auth_gate import require_ops_caller as _require_ops_caller  # noqa: E402
    from ops_auth_gate import ops_guard as _ops_guard  # noqa: E402
except ImportError:  # pragma: no cover - 闸未合并前的 fail-closed 兜底（verdicts_ops 同式）
    from api_v1 import _require_session_user as _session_user  # noqa: E402

    def _require_ops_caller(request: Request) -> dict:
        auth_id = request.headers.get("x-tdca-ops-auth", "").strip()
        if auth_id:
            raise HTTPException(403, "机面 O-1 授权闸（丙案）仓内未合并前，机面一律拒（fail-closed）")
        return _session_user(request)

    def _ops_guard(user: dict, request: Request, action: str) -> None:
        if user.get("role") in ("operator", "founder"):
            return
        if user.get("machine"):
            if request.method in ("GET", "HEAD"):
                return
            raise HTTPException(403, "机面 O-1 只读授权：写操作须人类在场或可即时叫停（O-2）／逐次明示（O-3）")
        raise HTTPException(403, f"仅 operator / founder 可{action}")

router = APIRouter(prefix="/api/v1/clue-pool", tags=["clue-pool"])
ops_router = APIRouter(prefix="/api/v1/ops/clue-pool", tags=["ops-clue-pool"])

_CLAIM_PHRASE = "可提交线索；认定须另行动作"


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── 件 2：限流（先做）────────────────────────────────────────────────────────
# 示意默认（UXWRITE-008 件 2）：每来源每分钟 10 条／单日 200 条；可调，调后回报实际值。
# 来源＝客户端 IP 之 sha256 前 16（⛔ 明文 IP 入库）；内存滑动窗（单进程 uvicorn 口径）。
_RATE_PER_MIN = 10
_RATE_PER_DAY = 200
_CLUE_HITS: dict[str, list[float]] = {}


def _source_key(request: Request) -> str:
    ip = (request.client.host if request.client else "") or "unknown"
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:16]


def _rate_check(key: str) -> None:
    now = time.time()
    hits = _CLUE_HITS.setdefault(key, [])
    hits[:] = [t for t in hits if now - t < 86400]          # 单日窗（24h 滚动）
    if len(hits) >= _RATE_PER_DAY:
        raise HTTPException(
            429, f"线索提交过于频繁（限流：每来源单日 ≤{_RATE_PER_DAY} 条，已超额）")
    recent = [t for t in hits if now - t < 60]              # 每分钟窗（60s 滚动）
    if len(recent) >= _RATE_PER_MIN:
        raise HTTPException(
            429, f"线索提交过于频繁（限流：每来源每分钟 ≤{_RATE_PER_MIN} 条，请稍后再试）")
    hits.append(now)


# ── 公开面：提交（低门槛可收，含未注册；每条必带「未认定」）────────────────────
class ClueIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(min_length=10, max_length=2000)
    page: str | None = Field(default=None, max_length=300)


@router.post("", status_code=201)
def submit_clue(body: ClueIn, request: Request):
    """B-7 线索池提交口（公开，auth.py 豁免清单登记）。

    只收真实外部提交；模拟写（/lab）⛔ 入池（端点隔离，UXWRITE-B7KICK-001 §三）。
    每条必带「未认定」；状态位落地前 ⛔ 对外称「已登记／已认定／可核验存证」，
    统一口径：「可提交线索；认定须另行动作」。只收不回：⛔ 收 PII、⛔ 回执承诺。
    """
    _rate_check(_source_key(request))
    clue_id = f"CLU-{uuid.uuid4().hex[:10]}"
    with get_sessionmaker().begin() as s:
        s.add(M.CluePoolEntry(
            clue_id=clue_id, body=body.body.strip(),
            page=body.page.strip() if body.page else None,
            source_key=_source_key(request), source_tier=None,   # 分级留空：待 CHANNEL-MCP-001
            status="未认定", data_provenance="real", created_at=_utc()))
    return _nca_watermark({
        "received": True, "clue_id": clue_id, "status": "未认定",
        "note": _CLAIM_PHRASE + "。线索入池即标「未认定」，不视为任何认定结论。",
    }, nature="real")


@router.get("/count")
def clue_count():
    """公开面只出条数（⛔ 正文、⛔ 单条详情）；对外口径同提交口。"""
    from sqlalchemy import func
    with get_session() as s:
        dist = {k: v for k, v in s.query(M.CluePoolEntry.status, func.count())
                .group_by(M.CluePoolEntry.status).all()}
    return {"by_status": dist, "total": sum(dist.values()),
            "note": _CLAIM_PHRASE + "（本条数不含线索正文，仅状态分布）"} | _consumer_face_m1()


# ── 运维面 ───────────────────────────────────────────────────────────────────
def _ops_user(request: Request, action: str) -> dict:
    user = _require_ops_caller(request)
    _ops_guard(user, request, action)
    return user


def _entry_view(e: M.CluePoolEntry) -> dict:
    return {"clue_id": e.clue_id, "body": e.body, "page": e.page,
            "status": e.status, "source_key": e.source_key,
            "source_tier": e.source_tier,            # 分级留空如实呈现（NULL）
            "adjudicated_by": e.adjudicated_by, "adjudicated_at": e.adjudicated_at,
            "void_reason": e.void_reason, "void_by": e.void_by, "void_at": e.void_at,
            "cleanup_id": e.cleanup_id, "created_at": e.created_at}


@ops_router.get("")
def clue_list(request: Request,
              status: str | None = Query(default=None),
              limit: int = Query(default=100, le=500)):
    """池内清单（运维面；⛔ 此面不外发）。status 过滤：未认定／已认定／作废。"""
    _ops_user(request, "看线索池")
    if status is not None and status not in ("未认定", "已认定", "作废"):
        raise HTTPException(400, "status 须为 未认定／已认定／作废 之一（段不合法 400）")
    with get_session() as s:
        q = s.query(M.CluePoolEntry)
        if status:
            q = q.filter_by(status=status)
        rows = q.order_by(M.CluePoolEntry.created_at.desc()).limit(limit).all()
        return {"count": len(rows), "items": [_entry_view(e) for e in rows],
                "note": "池 ≠ 链：升链须另件（身份锚定／主体签名／复核与执行体二分），"
                        "⛔ 以改字段、改文案方式升级。"}


class AdjudicateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str | None = Field(default=None, max_length=500)


@ops_router.post("/{clue_id}/adjudicate")
def clue_adjudicate(clue_id: str, body: AdjudicateIn, request: Request):
    """件 1：升「已认定」——须记谁认定、何时（adjudicated_by/at）。

    只可由「未认定」升；「作废」不可逆（状态不允许 409）；已认定幂等返回。
    """
    user = _ops_user(request, "认定线索")
    with get_sessionmaker().begin() as s:
        e = s.get(M.CluePoolEntry, clue_id)
        if e is None:
            raise HTTPException(404, "线索不存在（不在档）：id 未命中")
        if e.status == "已认定":
            return _nca_watermark({"clue_id": clue_id, "status": "已认定",
                                   "adjudicated_by": e.adjudicated_by,
                                   "adjudicated_at": e.adjudicated_at,
                                   "note": "已认定（幂等返回，未重复留痕）"}, nature="real")
        if e.status == "作废":
            raise HTTPException(409, "当前状态不允许此操作：已作废条目不可认定（⛔ 复活通道）")
        e.status = "已认定"
        e.adjudicated_by = user.get("username") or user.get("agent_id") or "unknown"
        e.adjudicated_at = _utc()
        by, at = e.adjudicated_by, e.adjudicated_at   # 块内取值（commit 后读会过期重载）
    return _nca_watermark({"clue_id": clue_id, "status": "已认定",
                           "adjudicated_by": by, "adjudicated_at": at,
                           "note": "已认定：谁认定／何时已留痕（认定 ≠ 存证，池非链）"},
                          nature="real")


class CleanupIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clue_ids: list[str] = Field(min_length=1, max_length=500)
    basis: str = Field(min_length=4, max_length=500)


def _exports_dir() -> Path:
    return Path(os.environ.get("OPS_FILES_DIR", "/var/lib/tdca-ops-files")) / "clue-pool" / "exports"


@ops_router.post("/cleanup")
def clue_cleanup(body: CleanupIn, request: Request):
    """件 3：软清「未认定」条目——标「作废」（⛔ 物理删除、⛔ 破 append-only）。

    五要素留痕：日期／条数／ID 清单／依据／执行者；清前导出留档（JSON 存 ops-files 卷）。
    S-4：⛔ 清「已认定」条目、⛔ 清真实业务账——请求内混有已认定/作废 id 即整单 409 拒。
    """
    user = _ops_user(request, "软清线索池")
    ids = list(dict.fromkeys(body.clue_ids))
    with get_session() as s:
        rows = [s.get(M.CluePoolEntry, i) for i in ids]
        missing = [i for i, r in zip(ids, rows) if r is None]
        if missing:
            raise HTTPException(404, f"线索不存在（不在档）：{missing[:5]}")
        blocked = [e.clue_id for e in rows if e.status != "未认定"]
        if blocked:
            raise HTTPException(
                409, "当前状态不允许此操作：⛔ 清「已认定」或已作废条目"
                     f"（S-4；违规 id：{blocked[:5]}）")
    # 清前导出留档（五要素之「ID 清单」与正文一并留档）
    cleanup_id = f"CLC-{uuid.uuid4().hex[:10]}"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    export_dir = _exports_dir()
    export_dir.mkdir(parents=True, exist_ok=True)
    export_path = export_dir / f"clue-pool-cleanup-{cleanup_id}-{stamp}.json"
    export_payload = {"cleanup_id": cleanup_id, "exported_at": _utc(),
                      "basis": body.basis, "executor": user.get("username") or "unknown",
                      "count": len(rows),
                      "items": [_entry_view(e) for e in rows]}
    export_path.write_text(json.dumps(export_payload, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    # 软清＋五要素留痕
    now = _utc()
    executor = user.get("username") or user.get("agent_id") or "unknown"
    with get_sessionmaker().begin() as s:
        rows = [s.get(M.CluePoolEntry, i) for i in ids]   # 新会话重取（begin 内）
        for e in rows:
            e.status = "作废"                       # 软清：标作废，⛔ 物理删除
            e.void_reason = body.basis
            e.void_by = executor
            e.void_at = now
            e.cleanup_id = cleanup_id
        s.add(M.CluePoolCleanup(
            cleanup_id=cleanup_id, cleaned_at=now, count=len(rows),
            id_list=json.dumps(ids, ensure_ascii=False), basis=body.basis,
            executor=executor, export_path=str(export_path), created_at=now))
    return _nca_watermark({"cleanup_id": cleanup_id, "count": len(rows),
                           "status": "作废", "export_path": str(export_path),
                           "executor": executor, "cleaned_at": now,
                           "note": "软清完成：条目标「作废」保留可审计，"
                                   "五要素（日期/条数/ID 清单/依据/执行者）已留痕"}, nature="real")


@ops_router.get("/cleanups")
def clue_cleanups(request: Request, limit: int = Query(default=50, le=200)):
    """五要素清次清单（append-only 留痕面；⛔ 此面不外发）。"""
    _ops_user(request, "看线索池清次")
    with get_session() as s:
        rows = (s.query(M.CluePoolCleanup)
                .order_by(M.CluePoolCleanup.created_at.desc()).limit(limit).all())
        return {"count": len(rows), "items": [{
            "cleanup_id": c.cleanup_id, "cleaned_at": c.cleaned_at, "count": c.count,
            "id_list": json.loads(c.id_list), "basis": c.basis, "executor": c.executor,
            "export_path": c.export_path} for c in rows]}
