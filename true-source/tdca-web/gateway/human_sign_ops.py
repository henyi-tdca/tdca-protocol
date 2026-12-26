# -*- coding: utf-8 -*-
"""HUMANWRITE A 档第一版：人类签署、裁决与本人确认共用私域骨架。

边界：全部端点仅登录会话；私有 SQLite 存附件与 append-only 版本；不触碰条件卡／授权 revoke；
不在公网目录落文件；不把签署正文、附件内容或附件哈希以外的内容写入 NCA 公开参数。
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict

from api_v1 import _nca_append, _require_session_user
from ops_auth_gate import require_write_privilege

router = APIRouter(prefix="/api/v1/human-sign", tags=["human-sign"])

KIND_LABELS = {"human_sign": "人类签署", "ruling_confirm": "裁决与本人确认"}
STATE_LABELS = {"received": "已收", "pending_sign": "待签", "effective": "已生效", "revoked": "已撤"}
OPINION_LABELS = {"agree": "同意", "disagree": "不同意", "conditional": "附条件"}
CONFIRM_KEYS = ("matter", "who", "when", "permission", "responsibility", "withdrawal")
WITHDRAW_SECONDS = 24 * 60 * 60
MAX_ATTACHMENT_BYTES = 2 * 1024 * 1024
MAX_ATTACHMENTS = 5
ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".zip": "application/zip",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS human_sign_versions (
    receipt_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    owner TEXT NOT NULL,
    kind TEXT NOT NULL,
    fields_json TEXT NOT NULL,
    state TEXT NOT NULL,
    confirmations_json TEXT NOT NULL,
    action TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    nca_ref TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (receipt_id, version)
);
CREATE TABLE IF NOT EXISTS human_sign_attachments (
    attachment_id TEXT PRIMARY KEY,
    owner TEXT NOT NULL,
    filename TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    data BLOB NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _parse_iso(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("须带时区")
    return dt.astimezone(timezone.utc)


def _db_path() -> Path:
    return Path(os.environ.get("TDCA_HUMAN_SIGN_DB", "/data/human-sign-private.sqlite3"))


@contextmanager
def _store():
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    conn = sqlite3.connect(str(path), timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=30000")
    conn.executescript(SCHEMA)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    try:
        yield conn
    finally:
        conn.close()


def _field_specs() -> list[dict[str, Any]]:
    return [
        {"key": "title", "label": "签署事项题名", "required": True,
         "description": "用一句话写明本次要确认的具体事项，不要只写编号。",
         "example": "2027 年度场景接入确认"},
        {"key": "object_text", "label": "被签对象", "required": True,
         "description": "写明本意见所针对的文件、方案或事项对象及其版本。",
         "example": "场景接入方案 V1.2（sha256 前 16 位 ABCD1234EFGH5678）"},
        {"key": "opinion", "label": "意见", "required": True,
         "description": "三选一；选择附条件时必须把条件写清楚。",
         "example": "同意／不同意／附条件"},
        {"key": "note", "label": "条件或备注", "required": False,
         "description": "附条件时必填具体条件；其他意见可补充范围、保留意见或说明。",
         "example": "限首次试运行一个月，期满须另行确认"},
        {"key": "attachment_ids", "label": "附件", "required": False,
         "description": "可附私域佐证文件；系统只向本人展示件名、字节数与哈希。",
         "example": "sign-evidence.pdf（≤2MB）"},
        {"key": "deadline", "label": "期限", "required": False,
         "description": "需要完成签署的目标时间，带时区 ISO 格式；不是 24 小时撤销窗。",
         "example": "2027-01-31T17:00:00+08:00"},
    ]


class AttachmentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str
    content_base64: str


class FormIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: str
    title: str = ""
    object_text: str = ""
    opinion: str = ""
    note: str = ""
    deadline: str = ""
    attachment_ids: list[str] = []


class ConfirmIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmations: dict[str, bool]


class WithdrawIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = ""


def _clean_text(value: Any, name: str, max_len: int, required: bool = False) -> str:
    if not isinstance(value, str):
        raise HTTPException(422, f"{name}须为文本")
    out = value.strip()
    if required and not out:
        raise HTTPException(422, f"{name}为必填项")
    if len(out) > max_len:
        raise HTTPException(422, f"{name}长度不得超过 {max_len} 字")
    return out


def _clean_form(body: FormIn, owner: str) -> tuple[str, dict[str, Any]]:
    if body.kind not in KIND_LABELS:
        raise HTTPException(422, "签署类型不在 A 档两类范围内")
    fields = {
        "title": _clean_text(body.title, "签署事项题名", 120, True),
        "object_text": _clean_text(body.object_text, "被签对象", 200, True),
        "opinion": body.opinion if body.opinion in OPINION_LABELS else "",
        "note": _clean_text(body.note, "条件或备注", 2000),
        "deadline": _clean_text(body.deadline, "期限", 80),
        "attachment_ids": body.attachment_ids,
    }
    if not fields["opinion"]:
        raise HTTPException(422, "意见须从同意、不同意、附条件中选择")
    if fields["opinion"] == "conditional" and not fields["note"]:
        raise HTTPException(422, "选择附条件时，条件或备注必填")
    if fields["deadline"]:
        try:
            _parse_iso(fields["deadline"])
        except Exception:
            raise HTTPException(422, "期限须为带时区的 ISO 时间，例如 2027-01-31T17:00:00+08:00")
    ids = fields["attachment_ids"]
    if not isinstance(ids, list) or len(ids) > MAX_ATTACHMENTS or any(not isinstance(x, str) for x in ids):
        raise HTTPException(422, f"附件最多 {MAX_ATTACHMENTS} 个，且标识须为文本")
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "同一附件标识不要重复提交")
    _attachment_meta(ids, owner)
    return body.kind, fields


def _attachment_meta(ids: list[str], owner: str) -> list[dict[str, Any]]:
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    with _store() as conn:
        rows = conn.execute(
            f"SELECT attachment_id,filename,content_type,size_bytes,sha256,created_at FROM human_sign_attachments "
            f"WHERE owner=? AND attachment_id IN ({marks})", [owner, *ids],
        ).fetchall()
    by_id = {r["attachment_id"]: r for r in rows}
    if set(by_id) != set(ids):
        raise HTTPException(422, "附件不存在或不属于当前登录本人")
    return [dict(by_id[x]) for x in ids]


def _fields_hash(kind: str, fields: dict, state: str, action: str, confirmations: dict) -> str:
    raw = json.dumps({"kind": kind, "fields": fields, "state": state, "action": action,
                      "confirmations": confirmations}, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _nca(action: str, owner: str, receipt_id: str, digest: str) -> str:
    return _nca_append(f"HUMAN_SIGN_{action.upper()}", owner,
                       artifact_path=f"human-sign:{receipt_id}:{digest[:16]}")


def _insert_version(owner: str, kind: str, fields: dict, state: str, action: str,
                    confirmations: dict | None = None, receipt_id: str | None = None) -> dict:
    rid = receipt_id or "HW-" + uuid.uuid4().hex[:16].upper()
    confirmations = confirmations or {}
    digest = _fields_hash(kind, fields, state, action, confirmations)
    nca_ref = _nca(action, owner, rid, digest)
    created = _iso(_now())
    with _store() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT MAX(version) AS v FROM human_sign_versions WHERE receipt_id=?", (rid,)).fetchone()
            current_v = row["v"] or 0
            if receipt_id is None and current_v != 0:
                raise RuntimeError("receipt collision")
            version = current_v + 1
            conn.execute(
                "INSERT INTO human_sign_versions (receipt_id,version,owner,kind,fields_json,state,confirmations_json,action,content_sha256,nca_ref,created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (rid, version, owner, kind, json.dumps(fields, ensure_ascii=False, sort_keys=True), state,
                 json.dumps(confirmations, ensure_ascii=False, sort_keys=True), action, digest, nca_ref, created),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        row = conn.execute("SELECT * FROM human_sign_versions WHERE receipt_id=? AND version=?", (rid, version)).fetchone()
        return dict(row)


def _latest_rows(owner: str) -> list[dict]:
    with _store() as conn:
        rows = conn.execute(
            "SELECT v.* FROM human_sign_versions v JOIN "
            "(SELECT receipt_id,MAX(version) AS mv FROM human_sign_versions WHERE owner=? GROUP BY receipt_id) m "
            "ON v.receipt_id=m.receipt_id AND v.version=m.mv WHERE v.owner=? ORDER BY v.created_at DESC,v.receipt_id DESC",
            (owner, owner),
        ).fetchall()
    return [dict(r) for r in rows]


def _own_latest(owner: str, receipt_id: str) -> tuple[list[dict], dict]:
    with _store() as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM human_sign_versions WHERE receipt_id=? AND owner=? ORDER BY version",
            (receipt_id, owner),
        ).fetchall()]
    if not rows:
        raise HTTPException(404, "回执号不存在或不属于当前登录本人")
    return rows, rows[-1]


def _summary(row: dict) -> dict:
    fields = json.loads(row["fields_json"])
    created = _parse_iso(row["created_at"])
    can_withdraw = row["state"] == "effective" and 0 <= (_now() - created).total_seconds() <= WITHDRAW_SECONDS
    return {
        "receipt_id": row["receipt_id"], "version": row["version"], "kind": row["kind"],
        "kind_label": KIND_LABELS[row["kind"]], "state": row["state"], "status": STATE_LABELS[row["state"]],
        "title": fields["title"], "object_text": fields["object_text"], "deadline": fields["deadline"],
        "action": row["action"], "created_at": row["created_at"], "content_sha256": row["content_sha256"],
        "can_withdraw": can_withdraw,
        "withdraw_deadline": _iso(created + timedelta(seconds=WITHDRAW_SECONDS)) if row["state"] == "effective" else None,
    }


def _confirm_summary(row: dict, fields: dict) -> list[dict[str, str]]:
    texts = {
        "matter": f"什么事：{KIND_LABELS[row['kind']]}「{fields['title']}」，被签对象为「{fields['object_text']}」；意见为{OPINION_LABELS[fields['opinion']]}。",
        "who": "谁：由当前登录的本人亲自确认，系统不把确认转交智能体，也不允许他人代签。",
        "when": f"何时：本次确认时间以提交时服务器记录为准（当前 { _iso(_now()) }），回执与版本一并留痕。",
        "permission": "可做不可做：本确认只使本回执所载事项生效，不新增代理权限，不替任何条件卡或授权卡扩容。",
        "responsibility": "责任：签署内容由本人确认并由本人负责；系统保留内容哈希、版本与 NCA 存证引用供核验。",
        "withdrawal": "如何撤：本提交件自生效起 24 小时内可撕回并保留留痕；过期请追加更正。授权卡 revoke 是另一动作，不受此 24 小时窗限制。",
    }
    return [{"key": key, "text": texts[key]} for key in CONFIRM_KEYS]


def _project(rows: list[dict], current: dict, include_history: bool = True) -> dict:
    fields = json.loads(current["fields_json"])
    confirmations = json.loads(current["confirmations_json"])
    out = _summary(current)
    out.update({
        "outcome": "ok", "fields": fields,
        "opinion_label": OPINION_LABELS[fields["opinion"]],
        "attachments": _attachment_meta(fields.get("attachment_ids", []), current["owner"]),
        "confirmations": confirmations, "nca_ref": current["nca_ref"],
        "append_only": True, "status_options": list(STATE_LABELS.values()),
        "summary": _confirm_summary(current, fields),
        "notice": "撕回只撤回本提交件；授权 revoke 撤销的是授权卡、始终可办且不受 24 小时窗限制。",
    })
    if include_history:
        out["history"] = [_summary(r) for r in rows]
    return out


@router.get("/templates")
def templates(request: Request):
    _require_session_user(request)
    fields = _field_specs()
    return {"outcome": "ok", "templates": [
        {"kind": kind, "label": KIND_LABELS[kind], "tier": "A", "fields": fields}
        for kind in ("human_sign", "ruling_confirm")
    ]}


@router.get("/todos")
def todos(request: Request):
    user = _require_session_user(request)
    items = [_summary(r) for r in _latest_rows(user["username"]) if r["state"] in ("received", "pending_sign")]
    return {"outcome": "ok", "todos": items, "count": len(items)}


@router.get("/receipts")
def list_receipts(request: Request, status: str = ""):
    user = _require_session_user(request)
    wanted = status.strip()
    state = {v: k for k, v in STATE_LABELS.items()}.get(wanted, wanted) if wanted else ""
    rows = [r for r in _latest_rows(user["username"]) if not state or r["state"] == state]
    return {"outcome": "ok", "receipts": [_summary(r) for r in rows], "count": len(rows)}


@router.get("/receipts/{receipt_id}")
def get_receipt(receipt_id: str, request: Request):
    user = _require_session_user(request)
    rows, current = _own_latest(user["username"], receipt_id)
    return _project(rows, current)


@router.get("/attachments/{attachment_id}")
def download_attachment(attachment_id: str, request: Request):
    user = _require_session_user(request)
    with _store() as conn:
        row = conn.execute("SELECT * FROM human_sign_attachments WHERE attachment_id=? AND owner=?",
                           (attachment_id, user["username"])).fetchone()
    if row is None:
        raise HTTPException(404, "附件不存在或不属于当前登录本人")
    return Response(content=bytes(row["data"]), media_type=row["content_type"], headers={
        "Content-Disposition": f"attachment; filename=download; filename*=UTF-8''{quote(row['filename'])}",
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.post("/attachments", status_code=201)
async def upload_attachment(request: Request, _write_user: dict = Depends(require_write_privilege("login"))):
    owner = _write_user["username"]
    try:
        raw_json = await request.json()
        body = AttachmentIn.model_validate(raw_json)
    except Exception:
        raise HTTPException(400, "附件请求须为含 filename 与 content_base64 的 JSON 对象")
    filename = _clean_text(body.filename, "附件件名", 180, True)
    if Path(filename).name != filename or "/" in filename or "\\" in filename or filename in (".", ".."):
        raise HTTPException(422, "附件件名不可包含路径或目录跳转")
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_TYPES:
        raise HTTPException(422, "附件类型不支持：仅允许 PDF、TXT、MD、JSON、ZIP、PNG、JPG/JPEG，拒绝原因已说明")
    try:
        data = base64.b64decode(body.content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "附件内容编码无效，须为合法 base64")
    if not data:
        raise HTTPException(422, "空文件不可上传")
    if len(data) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(413, f"附件超过大小上限：最大 {MAX_ATTACHMENT_BYTES // 1024}KB（2MB），本次 {len(data)} 字节")
    aid = "AT-" + uuid.uuid4().hex[:16].upper()
    digest = hashlib.sha256(data).hexdigest()
    created = _iso(_now())
    with _store() as conn:
        conn.execute(
            "INSERT INTO human_sign_attachments (attachment_id,owner,filename,content_type,size_bytes,sha256,data,created_at) VALUES (?,?,?,?,?,?,?,?)",
            (aid, owner, filename, ALLOWED_TYPES[ext], len(data), digest, data, created),
        )
    return {"outcome": "ok", "attachment_id": aid, "filename": filename, "size_bytes": len(data),
            "bytes": len(data), "sha256": digest, "content_type": ALLOWED_TYPES[ext], "created_at": created,
            "storage": "private"}


@router.post("/receipts", status_code=201)
async def receive_receipt(request: Request, _write_user: dict = Depends(require_write_privilege("login"))):
    owner = _write_user["username"]
    try:
        body = FormIn.model_validate(await request.json())
    except Exception:
        raise HTTPException(422, "表单字段格式不合规，请核对类型、必填项和字段名")
    kind, fields = _clean_form(body, owner)
    row = _insert_version(owner, kind, fields, "received", "receive")
    return _project(*_own_latest(owner, row["receipt_id"]))


@router.post("/receipts/{receipt_id}/confirm")
async def confirm_receipt(receipt_id: str, request: Request,
                          _write_user: dict = Depends(require_write_privilege("login"))):
    owner = _write_user["username"]
    rows, current = _own_latest(owner, receipt_id)
    try:
        body = ConfirmIn.model_validate(await request.json())
    except Exception:
        raise HTTPException(422, "确认项格式不合规")
    expected = set(CONFIRM_KEYS)
    if set(body.confirmations) != expected or not all(body.confirmations[k] is True for k in CONFIRM_KEYS):
        raise HTTPException(422, "六项确认须逐项全部勾选后方可提交，系统不接受代确认")
    if current["state"] == "revoked":
        raise HTTPException(409, "该回执已撕回；如需重新办理请新建回执")
    if current["state"] == "effective":
        raise HTTPException(409, "该版本已生效，不重复签署；如需变化请用追加更正")
    fields = json.loads(current["fields_json"])
    row = _insert_version(owner, current["kind"], fields, "effective", "confirm", body.confirmations, receipt_id)
    return _project(*_own_latest(owner, row["receipt_id"]))


@router.post("/receipts/{receipt_id}/amend")
async def amend_receipt(receipt_id: str, request: Request,
                        _write_user: dict = Depends(require_write_privilege("login"))):
    owner = _write_user["username"]
    rows, current = _own_latest(owner, receipt_id)
    if current["state"] == "revoked":
        raise HTTPException(409, "已撕回回执不再追加更正；请新建回执")
    try:
        body = FormIn.model_validate(await request.json())
    except Exception:
        raise HTTPException(422, "追加更正表单格式不合规")
    if body.kind != current["kind"]:
        raise HTTPException(422, "追加更正不能更换 A 档签署类型；如需换类请新建回执")
    kind, fields = _clean_form(body, owner)
    row = _insert_version(owner, kind, fields, "pending_sign", "amend", {}, receipt_id)
    return _project(*_own_latest(owner, row["receipt_id"]))


@router.post("/receipts/{receipt_id}/withdraw")
async def withdraw_receipt(receipt_id: str, request: Request,
                           _write_user: dict = Depends(require_write_privilege("login"))):
    owner = _write_user["username"]
    rows, current = _own_latest(owner, receipt_id)
    try:
        body = WithdrawIn.model_validate(await request.json() or {})
    except Exception:
        raise HTTPException(422, "撕回说明格式不合规")
    if current["state"] == "revoked":
        raise HTTPException(409, "该回执已经撕回，留痕已在册，不重复删改")
    if current["state"] != "effective":
        raise HTTPException(409, "只有已生效提交件可撕回；待签件可直接放弃而无需撕回")
    age = (_now() - _parse_iso(current["created_at"])).total_seconds()
    if age < 0 or age > WITHDRAW_SECONDS:
        raise HTTPException(410, "已超过 24 小时撕回窗；请使用追加更正，系统会出新版并保留旧版")
    fields = json.loads(current["fields_json"])
    note = _clean_text(body.reason, "撕回说明", 500)
    fields["note"] = (fields["note"] + ("\n" if fields["note"] and note else "") + f"撕回说明：{note}") if note else fields["note"]
    row = _insert_version(owner, current["kind"], fields, "revoked", "withdraw", {}, receipt_id)
    return _project(*_own_latest(owner, row["receipt_id"]))
