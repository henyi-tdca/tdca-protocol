# -*- coding: utf-8 -*-
"""智能体代办 · 对外条件判读入口（PRIVDEL-PUB 九端点，仅默认判读、固定 dry_run）。

三条声明（逐字）：
智能体默认只代读你的条件卡并查在册条文、给出一句判读；责任主体是你（代理 ≠ 担责）
未经授权、无执行令牌⛔代办；授权与执行令牌齐备时方可代办
判读只引在册条文原文；无对应条文者答「在册无对应条文」；可随时一键撤销

边界：
- 会话鉴权复用主站（_require_session_user）；主体恒取当前登录会话 username，忽略前端 subject_id；
- 私域独立 sqlite（环境变量 TDCA_PRIV_DEL_DB 指定），不读写主库与沙盒库表；
- 规则快照随仓冻结（privdel_rules_snapshot.json，与交付 pack 一致）；
- 不调用案件生成、不生成 SIM-CASE；出参白名单投影，剔除沙盒标注与内部字段。
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from fastapi import APIRouter, Depends, HTTPException, Request

from api_v1 import _require_session_user  # noqa: E402
from ops_auth_gate import require_write_privilege  # noqa: E402
import privdel_core  # noqa: E402

DECLARATIONS = [
    "智能体默认只代读你的条件卡并查在册条文、给出一句判读；责任主体是你（代理 ≠ 担责）",
    "未经授权、无执行令牌⛔代办；授权与执行令牌齐备时方可代办",
    "判读只引在册条文原文；无对应条文者答「在册无对应条文」；可随时一键撤销",
]

COPY_SCOPE_TEXT = "代理范围：限场景登记类事项的条件判读；范围之外的事项不作代办。"

_SIX_MARK_KEYS = {
    "institution_nature", "business_nature", "legal_effect",
    "external_subject", "external_verification", "ownership_truth",
}

_ERR_STATUS = {
    "CARD_NOT_FOUND": 404,
    "DELEGATION_ALREADY_ACTIVE": 409,
    "DELEGATION_NOT_ACTIVE": 409,
}

# 固定安全文案：不回显任何客户端输入片段，防反射注入
_ERR_TEXT = {
    "CARD_BODY_INVALID": "条件卡内容格式不合要求，请按三栏结构填写",
    "CARD_DOMAIN_INVALID": "条件卡分栏内容须为对象或留空",
    "CARD_FIELD_TYPE": "条件卡字段类型不合规格",
    "CARD_FIELD_UNKNOWN": "条件卡含非在册字段，请仅填写在册字段",
    "CARD_DOMAIN_UNKNOWN": "条件卡仅支持三栏结构",
    "PUBLIC_FLAG_UNKNOWN": "公开勾选键不在规格内",
    "SCOPE_OUT_OF_LIST": "超出明示代办范围",
    "CARD_NOT_FOUND": "条件卡不存在或不属于当前主体",
    "DELEGATION_ALREADY_ACTIVE": "已有在生效之代理关系（可撤销后重新授权）",
    "DELEGATION_NOT_ACTIVE": "无在生效之代理关系可撤销",
    "DELEGATION_REQUIRED": "尚无在生效之代理关系，请先建立代理授权",
    "DELEGATION_TERM_INVALID": "代理期限须为带时区的 ISO 时间，且截止不得早于起始",
}

router = APIRouter(prefix="/api/v1/delegation", tags=["delegation-pub"])


class _SnapPack:
    def __init__(self, meta: dict, rules: list):
        self.meta = meta
        self.rules = rules


@lru_cache(maxsize=1)
def _snapshot_pack() -> _SnapPack:
    raw = json.loads(
        (Path(__file__).resolve().parent / "privdel_rules_snapshot.json").read_text(encoding="utf-8"))
    rules = [SimpleNamespace(id=r["id"], title=r["title"], predicate=r["predicate"])
             for r in raw["rules"]]
    return _SnapPack(dict(raw["meta"]), rules)


def _db_path() -> str:
    return os.environ.get("TDCA_PRIV_DEL_DB", "/data/privdel_pub.sqlite3")


@contextmanager
def _store():
    p = Path(_db_path())
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=30000")
    try:
        yield privdel_core.PrivDelStore(conn, _snapshot_pack())
    finally:
        conn.close()


def _subject(request: Request) -> str:
    v = _require_session_user(request)
    return str(v["username"])


async def _json_body(request: Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "请求体须为 JSON 对象")
    if not isinstance(body, dict):
        raise HTTPException(400, "请求体须为 JSON 对象")
    return body


def _raise_err(e: privdel_core.PrivdelError):
    status = _ERR_STATUS.get(e.reason_code, 422)
    detail = _ERR_TEXT.get(e.reason_code, "请求不符合条件判读入口规格")
    raise HTTPException(status, detail)


def _card_fields_from(body: dict) -> dict:
    raw = {k: body.get(k) for k in ("have", "bounds", "wish")}
    try:
        return privdel_core._clean_card_fields(raw)
    except privdel_core.PrivdelError as e:
        _raise_err(e)


def _card_receipt(d: dict) -> dict:
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "card_id": d["card_id"],
        "version": d["version"],
        "created_at": d["created_at"],
        "append_only": bool(d["append_only"]),
    }


def _history_item(h: dict) -> dict:
    return {
        "version": h["version"],
        "have": h["have"],
        "bounds": h["bounds"],
        "wish": h["wish"],
        "public_flags": h["public_flags"],
        "created_at": h["created_at"],
    }


def _basis_item(b: dict) -> dict:
    return {
        "rule_id": b.get("rule_id"),
        "title": b.get("title"),
        "quote": b.get("quote"),
        "source": b.get("source"),
        "rule_pack_version": b.get("rule_pack_version"),
    }


def _verdict_view(v: dict) -> dict:
    out = {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "class": v["class"],
        "verdict": v["verdict"],
    }
    for k in ("gap", "card_id", "card_version", "rule_pack_version", "no_longer_delegate"):
        if k in v:
            out[k] = v[k]
    if isinstance(v.get("basis"), list):
        out["basis"] = [_basis_item(b) for b in v["basis"]]
    tp = v.get("trace_pointer")
    if isinstance(tp, dict):
        out["last_event"] = {"event": tp.get("event"), "at": tp.get("at")}
    return out


@router.get("/entry")
def delegation_entry(request: Request) -> dict:
    """入口说明（登录后返回；三条声明逐字随响应给出）。"""
    subj = _subject(request)
    meta = _snapshot_pack().meta
    with _store() as st:
        act = st.active_delegation(subj)
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "scope_text": COPY_SCOPE_TEXT,
        "has_active_delegation": act is not None,
        "rule_pack": {
            "pack": meta.get("pack"),
            "version": meta.get("version"),
            "rule_count": meta.get("rule_count"),
        },
    }


@router.post("/owner-cards")
async def create_owner_card(
    request: Request,
    _write_user: dict = Depends(require_write_privilege("login")),
) -> dict:
    """创建本人条件卡（append-only 第 1 版）。"""
    subj = _subject(request)
    body = await _json_body(request)
    fields = _card_fields_from(body)
    with _store() as st:
        d = st.create_card(subj, fields, subj)
    return _card_receipt(d)


@router.get("/owner-cards")
def list_owner_cards(request: Request) -> dict:
    """列出本人条件卡最新版本清单。"""
    subj = _subject(request)
    with _store() as st:
        cards = st.list_cards(subj)
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "cards": cards,
    }


@router.get("/owner-cards/{card_id}")
def get_owner_card(card_id: str, request: Request) -> dict:
    """读取本人某张条件卡的全部历史版本（旧版不改）。"""
    subj = _subject(request)
    with _store() as st:
        try:
            hist = st.card_history(card_id, subj)
        except privdel_core.PrivdelError as e:
            _raise_err(e)
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "card_id": card_id,
        "versions": [_history_item(h) for h in hist],
    }


@router.post("/owner-cards/{card_id}/amend")
async def amend_owner_card(
    card_id: str,
    request: Request,
    _write_user: dict = Depends(require_write_privilege("login")),
) -> dict:
    """追加条件卡新版本（旧版本保留不变）。"""
    subj = _subject(request)
    body = await _json_body(request)
    fields = _card_fields_from(body)
    with _store() as st:
        try:
            d = st.amend_card(card_id, subj, fields, subj)
        except privdel_core.PrivdelError as e:
            _raise_err(e)
    return _card_receipt(d)


@router.post("/grant")
async def grant_delegation(
    request: Request,
    _write_user: dict = Depends(require_write_privilege("login")),
) -> dict:
    """建立本人代理关系（范围固定为明示清单，期限取请求起止时间）。"""
    subj = _subject(request)
    body = await _json_body(request)
    ts = body.get("term_start")
    te = body.get("term_end")
    if (ts is not None and not isinstance(ts, str)) or (te is not None and not isinstance(te, str)):
        raise HTTPException(422, "代理期限起止须为字符串或留空")
    with _store() as st:
        try:
            d = st.grant(subj, list(privdel_core.DELEGATION_SCOPES), ts, te, subj)
        except privdel_core.PrivdelError as e:
            _raise_err(e)
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "event": d["event"],
        "scope_text": COPY_SCOPE_TEXT,
        "term_start": d["term_start"],
        "term_end": d["term_end"],
        "term_text": d["term_text"],
        "at": d["at"],
    }


@router.post("/revoke")
def revoke_delegation(
    request: Request,
    _write_user: dict = Depends(require_write_privilege("login")),
) -> dict:
    """一键撤销本人当前代理关系（即时生效，append-only 留痕）。"""
    subj = _subject(request)
    with _store() as st:
        try:
            d = st.revoke(subj, subj)
        except privdel_core.PrivdelError as e:
            _raise_err(e)
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "event": d["event"],
        "revoked_at": d["revoked_at"],
        "immediate": bool(d["immediate"]),
        "no_longer_delegate": True,
    }


@router.get("/state")
def delegation_state(request: Request) -> dict:
    """读取本人代理状态、条件卡清单与授权/撤销留痕（不含内部标识）。"""
    subj = _subject(request)
    with _store() as st:
        act = st.active_delegation(subj)
        cards = st.list_cards(subj)
        hist = st.delegation_history(subj)
    return {
        "outcome": "ok",
        "declarations": list(DECLARATIONS),
        "has_active_delegation": act is not None,
        "delegation": ({
            "term_start": act["term_start"],
            "term_end": act["term_end"],
            "term_text": privdel_core._term_text(act["term_start"], act["term_end"]),
            "scope_text": COPY_SCOPE_TEXT,
        } if act is not None else None),
        "cards": cards,
        "history": [{"event": h["event"], "at": h["at"]} for h in hist],
    }


@router.post("/verdict")
async def delegation_verdict(
    request: Request,
    _write_user: dict = Depends(require_write_privilege("login")),
) -> dict:
    """只读判读：代读本人条件卡、查在册条文并给出一句判读（固定只读不执行）。"""
    subj = _subject(request)
    body = await _json_body(request)
    card_id = body.get("card_id")
    intent = body.get("intent_text", body.get("intent"))
    if not isinstance(card_id, str) or not card_id or not isinstance(intent, str) or not intent:
        raise HTTPException(422, "须提供条件卡标识与判读事项文本")
    with _store() as st:
        try:
            v = st.verdict(subj, card_id, intent)
        except privdel_core.PrivdelError as e:
            _raise_err(e)
    return _verdict_view(v)
