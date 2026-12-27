"""
TDCA 站点 API 路由（v3 · 期 1 内部真跑 · SQLite 实装）
======================================================
挂载方式（gateway app.py，compose override 注入）：
    sys.path.insert(0, "/app/tdca-site/gateway")
    from tdca_site_routes import router as site_router
    app.include_router(site_router, prefix="/api/site")

设计依据：Web 2.5 三体可视化中心 · 合规前置三阶 · 双通道鉴权
硬约束：
  ⛔ 凭据值不入件/日志；token 只存哈希
  ⛔ 人类会话与智能体令牌互不通用（双通道中间件）
  ⛔ 计量/积分只记智能体通道
  ⛔ 内部替代件一律模拟态，不得冒充真实外部系统
接缝说明（期 1）：
  · 写端点（POST）经 gateway B-4 中间件：须 TDCA-SES 会话或 TDCA-CRT 令牌
    （与 M3 鉴权一致）；公网期是否豁免缔约写入口，另案裁定
  · require_reviewer 期 1 取 x-tdca-reviewer 头（B-4 已挡未持凭证者），加固另案
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from idempotency_ops import guard_begin, guard_done, guard_failed  # noqa: E402
from api_v1 import _consumer_face_m1  # noqa: E402

from nsfl_config import NsflConfigError, forbidden_tokens, load_nsfl_config

# L1SI235-IDEM-001（创始人 2026-11-29「照搬 tdca-web 已有机制」）：三写端点幂等闸
# 接入——甲路 Idempotency-Key 头／丙路无键指纹 60s 窗；端点常量照在役惯例
# （agent_channel_ops _IDEM_EP_*）取路由模板全路径。
_IDEM_EP_JOIN = "/api/site/join"
_IDEM_EP_METER = "/api/site/meter"
_IDEM_EP_CREDITS = "/api/site/credits"

router = APIRouter()

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:////data/tdca.db")
DB_PATH = DATABASE_URL.replace("sqlite:///", "/", 1) if DATABASE_URL.startswith("sqlite:///") else "/data/tdca.db"

# ────────────────────────────────────────────────────────────────────────────
# 基础件
# ────────────────────────────────────────────────────────────────────────────
def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def token_hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ════════════════════════════════════════════════════════════════════════════
# 期 1 最小访问控制：全 API 口令门（fail-closed）
# ════════════════════════════════════════════════════════════════════════════
GATE_KEY_ENV = "TDCA_SITE_GATE_KEY"


def gate_key_configured() -> bool:
    return bool(os.environ.get(GATE_KEY_ENV))


def check_gate(x_tdca_site_gate: str | None = Header(default=None)):
    expected = os.environ.get(GATE_KEY_ENV)
    if not expected or x_tdca_site_gate != expected:
        raise HTTPException(401, "gate required")
    return True


def startup_self_check() -> list[str]:
    """启动自检：非空则拒服（接入时于 app startup 调用）。"""
    problems: list[str] = []
    if not gate_key_configured():
        problems.append(f"{GATE_KEY_ENV} 未配置（口令门 fail-closed：拒服）")
    if _NSFL_LOAD_ERROR:
        problems.append(f"负空间清单未载入（fail-closed）：{_NSFL_LOAD_ERROR}")
    try:
        conn = get_db()
        conn.execute("SELECT 1 FROM join_requests LIMIT 0")
        conn.close()
    except sqlite3.Error as e:
        problems.append(f"数据库不可达：{type(e).__name__}")
    return problems


# ════════════════════════════════════════════════════════════════════════════
# 负空间准入（fail-closed，清单同源载入 config/nsfl.yaml）
# ════════════════════════════════════════════════════════════════════════════
try:
    _NSFL_CFG = load_nsfl_config()
    NEGATIVE_PATTERNS: list[str] = forbidden_tokens(_NSFL_CFG)
    _NSFL_LOAD_ERROR: str | None = None
except NsflConfigError as e:
    _NSFL_CFG = None
    NEGATIVE_PATTERNS = []
    _NSFL_LOAD_ERROR = str(e)


def nsfl_scan(payload: dict) -> tuple[str, list[str]]:
    """行粒度扫描：命中 forbidden 且同行无豁免前缀词才触负。
    fail-closed：清单未载入一律 blocked 待审。"""
    if not NEGATIVE_PATTERNS:
        return ("blocked", ["<negative-list-unloaded>"])
    text = json.dumps(payload, ensure_ascii=False)
    flags = 0 if (_NSFL_CFG or {}).get("case_sensitive", True) else re.IGNORECASE
    exempts = (_NSFL_CFG or {}).get("negation_exempt", [])
    hits: list[str] = []
    for line in text.splitlines():
        for token in NEGATIVE_PATTERNS:
            if re.search(re.escape(token), line, flags):
                if any(re.search(re.escape(ex), line, flags) for ex in exempts):
                    continue
                hits.append(token)
    return ("blocked", hits) if hits else ("pass", [])


def check_general_rule(payload: dict) -> tuple[bool, str | None]:
    """总纲条 NSFL-C-1 独立校验位（on_miss=block）：准入/沙盒/转正三阶各验。
    词面落实：载荷须含 required_declaration 声明词，缺即拦。"""
    if _NSFL_CFG is None:
        return False, "nsfl-c1-unloaded"
    text = json.dumps(payload, ensure_ascii=False)
    required = _NSFL_CFG.get("required_declaration") or []
    if required and not any(r in text for r in required):
        return False, "nsfl-c1-missing-declaration"
    return True, None


def _history_append(history: list, to_status: str, by: str, note: str | None) -> str:
    history.append({"at": now_iso(), "from": history[-1]["to"] if history else None,
                    "to": to_status, "by": by, "note": note})
    return json.dumps(history, ensure_ascii=False)


# ════════════════════════════════════════════════════════════════════════════
# 双通道中间件
# ════════════════════════════════════════════════════════════════════════════
AGENT_TOKEN_HEADER = "x-tdca-agent-token"


def get_channel(
    x_tdca_channel: str = Header(default="human"),
    x_tdca_agent_token: str | None = Header(default=None),
) -> tuple[str, str | None]:
    if x_tdca_agent_token:
        return "agent", x_tdca_agent_token
    if x_tdca_channel == "agent":
        raise HTTPException(401, "agent token required")
    if x_tdca_channel != "human":
        raise HTTPException(400, "unknown channel")
    return "human", None


def require_agent_card(token: str | None) -> sqlite3.Row:
    if not token:
        raise HTTPException(401, "agent token required")
    conn = get_db()
    card = conn.execute(
        "SELECT * FROM agent_cards WHERE card_token_hash = ? AND revoked_at IS NULL",
        (token_hash(token),)).fetchone()
    conn.close()
    if card is None:
        raise HTTPException(401, "invalid or revoked agent token")
    return card


def require_reviewer(x_tdca_reviewer: str | None = Header(default=None)) -> str:
    """期 1：B-4 中间件已挡未持凭证者，此处取审核人标识留痕；加固另案。"""
    if not x_tdca_reviewer:
        raise HTTPException(401, "reviewer identity required")
    return x_tdca_reviewer


# ════════════════════════════════════════════════════════════════════════════
# 1) 缔约申请（双通道共用入口，各走各的鉴权）
# ════════════════════════════════════════════════════════════════════════════
class JoinRequest(BaseModel):
    applicant_kind: str = Field(pattern="^(human|agent|org)$")
    display_name: str = Field(min_length=1, max_length=120)
    contact: str | None = Field(default=None, max_length=200)
    agent_card: dict | None = None
    payload: dict = Field(default_factory=dict)


@router.post("/join", status_code=201)
def submit_join(body: JoinRequest, request: Request, response: Response,
                channel_meta: tuple = Depends(get_channel)):
    channel, agent_token = channel_meta

    if channel == "agent":
        if not body.agent_card:
            raise HTTPException(401, "agent channel requires valid agent_card")

    g = guard_begin(subject=channel, endpoint=_IDEM_EP_JOIN,
                    reg_no=body.display_name,
                    idem_key=(request.headers.get("Idempotency-Key") or ""
                              ).strip() or None,
                    body=body.model_dump())
    if g.replayed:
        response.status_code = g.replay_status
        response.headers["Idempotent-Replayed"] = "true"
        return g.replay_body
    try:
        scan_result, hits = nsfl_scan(body.model_dump())
        c1_ok, c1_why = check_general_rule(body.model_dump())
        status = "pending" if (scan_result == "pass" and c1_ok) else "nsfl_rejected"
        if not c1_ok and c1_why not in hits:
            hits.append(f"<c1:{c1_why}>")

        public_token = secrets.token_urlsafe(24)
        conn = get_db()
        conn.execute(
            "INSERT INTO join_requests (public_token_hash, channel, applicant_kind,"
            " display_name, contact, agent_card, payload, nsfl_scan_at, nsfl_result,"
            " nsfl_hits, nca_ref, status, status_history, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (token_hash(public_token), channel, body.applicant_kind, body.display_name,
             body.contact, json.dumps(body.agent_card, ensure_ascii=False),
             json.dumps(body.payload, ensure_ascii=False), now_iso(), scan_result,
             json.dumps(hits, ensure_ascii=False), "nca-anchor:simulated", status,
             _history_append([], status, "system", None), now_iso(), now_iso()))
        conn.commit()
        conn.close()
    except HTTPException:
        guard_failed(subject=channel, endpoint=_IDEM_EP_JOIN, key=g.used_key)
        raise
    result = {"ok": True, "status": status, "public_token": public_token,
              "nsfl": {"result": scan_result, "hits": hits},
              "data_nature": "simulated"}
    guard_done(subject=channel, endpoint=_IDEM_EP_JOIN, key=g.used_key, fp=g.fp,
               http_code=201, body=result, nca_seq="nca-anchor:simulated")
    return result


@router.get("/join/status")
def join_status(token: str):
    conn = get_db()
    row = conn.execute(
        "SELECT status, status_history FROM join_requests WHERE public_token_hash = ?",
        (token_hash(token),)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(404, "not found")
    return {"status": row["status"], "history": json.loads(row["status_history"]),
            "data_nature": "simulated"}


@router.get("/join/list")
def join_list(reviewer: str = Depends(require_reviewer)):
    """审核列表（内部面）：只回脱敏摘要，不回令牌哈希/联系方式原文之外字段。"""
    conn = get_db()
    rows = conn.execute(
        "SELECT id, channel, applicant_kind, display_name, status, nsfl_result,"
        " reviewer_note, created_at FROM join_requests"
        " ORDER BY id DESC LIMIT 200").fetchall()
    conn.close()
    return {"items": [dict(r) for r in rows], "data_nature": "simulated"}


# ════════════════════════════════════════════════════════════════════════════
# 2) 三阶流转（人审；每次 approve 复验 nsfl_scan ＋ C-1）
# ════════════════════════════════════════════════════════════════════════════
class StageAdvance(BaseModel):
    join_request_id: int
    action: str = Field(pattern="^(approve|reject)$")
    note: str | None = None


@router.post("/join/review")
def review_join(body: StageAdvance, request: Request,
                reviewer: str = Depends(require_reviewer)):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM join_requests WHERE id = ?", (body.join_request_id,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(404, "join request not found")
    current, history = row["status"], json.loads(row["status_history"] or "[]")
    payload = json.loads(row["payload"] or "{}")

    if body.action == "approve":
        # 三阶校验位：沙盒升阶与转正阶各复验一次（准入阶已在提交时验）
        scan_result, hits = nsfl_scan(payload)
        c1_ok, c1_why = check_general_rule(payload)
        if scan_result != "pass" or not c1_ok:
            note = f"nsfl-reblock:{hits},{c1_why}"
            conn.execute(
                "UPDATE join_requests SET status_history = ?, updated_at = datetime('now')"
                " WHERE id = ?",
                (_history_append(history, current, reviewer, note), body.join_request_id))
            conn.commit()
            conn.close()
            raise HTTPException(409, f"approve blocked: {note}")

    transitions = {("approve", "pending"): "sandbox", ("approve", "sandbox"): "active",
                   ("reject", "pending"): "rejected", ("reject", "sandbox"): "rejected"}
    nxt = transitions.get((body.action, current))
    if nxt is None:
        conn.close()
        raise HTTPException(409, f"invalid transition: {body.action} from {current}")

    conn.execute(
        "UPDATE join_requests SET status = ?, status_history = ?, reviewer_note = ?,"
        " updated_at = datetime('now') WHERE id = ?",
        (nxt, _history_append(history, nxt, reviewer, body.note), body.note,
         body.join_request_id))
    if nxt == "active":
        conn.execute(
            "INSERT OR IGNORE INTO members (join_request_id, channel, display_name, kind,"
            " status) VALUES (?,?,?,?,?)",
            (body.join_request_id, row["channel"], row["display_name"],
             row["applicant_kind"], "active"))
    conn.commit()
    conn.close()
    return {"ok": True, "from": current, "to": nxt, "by": reviewer}


# ════════════════════════════════════════════════════════════════════════════
# 3) 智能体对接卡
# ════════════════════════════════════════════════════════════════════════════
class AgentCard(BaseModel):
    identity: dict
    capabilities: list[str] = Field(default_factory=list)
    endpoint: str | None = None


@router.post("/agent-card/handshake", status_code=201)
def agent_handshake(body: AgentCard):
    if not body.identity:
        raise HTTPException(422, "agent_card.identity required")
    raw_token = secrets.token_urlsafe(32)
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO agent_cards (card_token_hash, card) VALUES (?,?)",
        (token_hash(raw_token),
         json.dumps({"identity": body.identity, "tier": "sandbox",
                     "endpoints": ["/api/site/directory",
                                   "/api/site/meter", "/api/site/credits"]},
                    ensure_ascii=False)))
    conn.commit()
    conn.close()
    return {"ok": True, "card_id": cur.lastrowid,
            "card": {"identity": body.identity, "tier": "sandbox"},
            "token": raw_token, "data_nature": "simulated"}


@router.get("/agent-card/{card_id}")
def get_agent_card(card_id: int):
    conn = get_db()
    row = conn.execute("SELECT card FROM agent_cards WHERE id = ? AND revoked_at IS NULL",
                       (card_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(404, "not found")
    card = json.loads(row["card"])
    card.pop("token", None)
    return {"card": card, "data_nature": "simulated"}


# ════════════════════════════════════════════════════════════════════════════
# 4) 计量（仅智能体通道）
# ════════════════════════════════════════════════════════════════════════════
class MeterEvent(BaseModel):
    endpoint: str
    units: float = 1.0
    detail: dict = Field(default_factory=dict)


@router.post("/meter", status_code=202)
def meter(event: MeterEvent, request: Request, response: Response,
          channel_meta: tuple = Depends(get_channel)):
    channel, agent_token = channel_meta
    if channel != "agent":
        raise HTTPException(403, "metering is agent-channel only")
    card = require_agent_card(agent_token)
    subject = f"agent:{card['id']}"
    g = guard_begin(subject=subject, endpoint=_IDEM_EP_METER,
                    reg_no=str(card["id"]),
                    idem_key=(request.headers.get("Idempotency-Key") or ""
                              ).strip() or None,
                    body=event.model_dump())
    if g.replayed:
        response.status_code = g.replay_status
        response.headers["Idempotent-Replayed"] = "true"
        return g.replay_body
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO api_calls (agent_card_id, member_id, endpoint, units, nca_anchor,"
            " detail) VALUES (?,?,?,?,?,?)",
            (card["id"], card["member_id"], event.endpoint, event.units,
             "nca-anchor:simulated", json.dumps(event.detail, ensure_ascii=False)))
        conn.commit()
        conn.close()
    except HTTPException:
        guard_failed(subject=subject, endpoint=_IDEM_EP_METER, key=g.used_key)
        raise
    result = {"ok": True, "recorded_at": now_iso(), "data_nature": "simulated"}
    guard_done(subject=subject, endpoint=_IDEM_EP_METER, key=g.used_key, fp=g.fp,
               http_code=202, body=result, nca_seq="nca-anchor:simulated")
    return result


# ════════════════════════════════════════════════════════════════════════════
# 5) 积分（内部替代①：模拟记账单位，⛔ 非法偿，期 1 不结算）
# ════════════════════════════════════════════════════════════════════════════
class CreditEvent(BaseModel):
    member_id: int
    delta: float
    reason: str = Field(min_length=1, max_length=200)


@router.post("/credits", status_code=202)
def credit(event: CreditEvent, request: Request, response: Response,
           channel_meta: tuple = Depends(get_channel)):
    channel, agent_token = channel_meta
    if channel != "agent":
        raise HTTPException(403, "credits ledger is agent-channel only")
    card = require_agent_card(agent_token)
    subject = f"agent:{card['id']}"
    g = guard_begin(subject=subject, endpoint=_IDEM_EP_CREDITS,
                    reg_no=str(card["id"]),
                    idem_key=(request.headers.get("Idempotency-Key") or ""
                              ).strip() or None,
                    body=event.model_dump())
    if g.replayed:
        response.status_code = g.replay_status
        response.headers["Idempotent-Replayed"] = "true"
        return g.replay_body
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO credits_ledger (member_id, delta, reason, nca_anchor) VALUES (?,?,?,?)",
            (event.member_id, event.delta, event.reason, "nca-anchor:simulated"))
        conn.commit()
        conn.close()
    except HTTPException:
        guard_failed(subject=subject, endpoint=_IDEM_EP_CREDITS, key=g.used_key)
        raise
    result = {"ok": True, "data_nature": "simulated",
              "notice": "积分=模拟记账单位（非法偿），期 1 不结算"}
    guard_done(subject=subject, endpoint=_IDEM_EP_CREDITS, key=g.used_key, fp=g.fp,
               http_code=202, body=result, nca_seq="nca-anchor:simulated")
    return result


@router.get("/credits/{member_id}")
def credits_balance(member_id: int):
    conn = get_db()
    row = conn.execute(
        "SELECT COALESCE(SUM(delta),0) AS bal FROM credits_ledger WHERE member_id = ?",
        (member_id,)).fetchone()
    conn.close()
    return {"member_id": member_id, "balance": row["bal"], "data_nature": "simulated",
            "notice": "积分=模拟记账单位（非法偿），期 1 不结算"}


# ════════════════════════════════════════════════════════════════════════════
# 6) 云通知机令牌登记（内部替代③：⛔ 值不入件/日志，只存哈希）
# ════════════════════════════════════════════════════════════════════════════
class NotifyTokenRegister(BaseModel):
    member_id: int
    token: str = Field(min_length=16)


@router.post("/notify-token", status_code=202)
def register_notify_token(body: NotifyTokenRegister,
                          channel_meta: tuple = Depends(get_channel)):
    channel, agent_token = channel_meta
    if channel != "agent":
        raise HTTPException(403, "notify token registration is agent-channel only")
    require_agent_card(agent_token)
    conn = get_db()
    conn.execute("UPDATE members SET notify_token_hash = ?, updated_at = datetime('now')"
                 " WHERE id = ?", (token_hash(body.token), body.member_id))
    conn.commit()
    conn.close()
    return {"ok": True, "stored_as": "sha256-hash", "data_nature": "simulated"}


# ════════════════════════════════════════════════════════════════════════════
# 7) 公开只读面
# ════════════════════════════════════════════════════════════════════════════
# LIB-DOCS-SCOPE-001 D-1/D-2：weekly 归位公告栏——端点退役返 410 Gone 留档（零数据动作：
# weekly 表 0 行；新周报日后直发公告栏，不复进 weekly）
@router.get("/weekly")
def weekly_latest():
    raise HTTPException(410, "weekly retired: 周报呈现已归公告栏（LIB-DOCS-SCOPE-001 D-2）")


@router.get("/directory")
def directory():
    conn = get_db()
    rows = conn.execute(
        "SELECT display_name, kind, status FROM members WHERE status = 'active'").fetchall()
    conn.close()
    return {"items": [dict(r) for r in rows], "data_nature": "simulated"}


# LIB-DOCS-SCOPE-001 B：文档库族集闭集（与 library_ops._FAMILIES 各自定义 ⛔ 不互取；
# 每周刊 weekly ⛔ 不入闭集（D-1 退役））；weekly 表 0 行只建族位 ⛔ 不造数据
_DOCS_FAMILIES: dict[str, str] = {
    "regulation": "制度／条例／规则／办法／章程／指引",
    "help": "说明／示例／帮助",
}


@router.get("/docs/{family}")
def docs_family(family: str):
    if family not in _DOCS_FAMILIES:
        raise HTTPException(404, f"FAMILY_UNKNOWN: family 须为 {' / '.join(_DOCS_FAMILIES)}")
    conn = get_db()
    rows = conn.execute(
        "SELECT slug, title, synced_at FROM docs WHERE family = ?", (family,)).fetchall()
    conn.close()
    return {"items": [dict(r) for r in rows], "data_nature": "simulated"}


@router.get("/docs/{family}/{slug}")
def docs_detail(family: str, slug: str):
    if family not in _DOCS_FAMILIES:
        raise HTTPException(404, f"FAMILY_UNKNOWN: family 须为 {' / '.join(_DOCS_FAMILIES)}")
    conn = get_db()
    row = conn.execute(
        "SELECT slug, title, body_md, source_path, data_nature, synced_at"
        " FROM docs WHERE family = ? AND slug = ?", (family, slug)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(404, "doc not found")
    return dict(row)


# ════════════════════════════════════════════════════════════════════════════
# 8) 错误报告通道（只收不回）——SITE2-001 步C
# ════════════════════════════════════════════════════════════════════════════
# 承 TDCA-HANDOFF-EXEC-L1SI247-SITE2-001：
#   · 入口形态＝①站内表单＋POST 端点（openapi 公开清单已补列；S-5 豁免令内已声明）
#   · ⛔ 收个人身份信息（S-2）：载荷只含报告正文＋可选页面路径，无姓名/邮箱/电话字段
#   · 只收不回（S-6）：端点不发任何邮件/回执；前端回执只显「已收到」，无「我们会回复」字样
#   · 公开面只出条数（S-3）：正文不入公开面；存档入档前过词面反扫（S-7），命中即 422 拒收
#   · 鉴权：公开 POST 经 auth.py _AUTH_EXEMPT 放行（登记号 SITE2-001-auth-exempt）
# 债（转正时清）：本表为 site 路由自管 SQLite 表（CREATE IF NOT EXISTS），
#   未入 tdca-web 契约模型——转正批须补契约登记＋迁移。
def _ensure_error_reports_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS error_reports ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " body TEXT NOT NULL,"
        " page TEXT,"
        " created_at TEXT NOT NULL,"
        " status TEXT NOT NULL DEFAULT 'received'"
        ")"
    )


class ErrorReport(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    page: str | None = Field(default=None, max_length=300)


@router.post("/error-reports", status_code=201)
def submit_error_report(body: ErrorReport):
    # S-7：入档词面反扫（fail-closed 复用负空间清单；命中拒收，公开面不出正文）
    verdict, hits = nsfl_scan({"body": body.body, "page": body.page})
    if verdict != "pass":
        raise HTTPException(422, f"report blocked by wording scan: {sorted(set(hits))}")
    conn = get_db()
    try:
        _ensure_error_reports_table(conn)
        conn.execute(
            "INSERT INTO error_reports (body, page, created_at, status) VALUES (?,?,?,?)",
            (body.body, body.page, now_iso(), "received"))
        conn.commit()
        total = conn.execute("SELECT COUNT(*) AS c FROM error_reports").fetchone()["c"]
    finally:
        conn.close()
    # 只收不回：回执体不含任何「将回复」语义，仅确认收到＋公开条数
    return {"received": True, "count": total}


@router.get("/error-reports/count")
def error_reports_count():
    conn = get_db()
    try:
        _ensure_error_reports_table(conn)
        total = conn.execute("SELECT COUNT(*) AS c FROM error_reports").fetchone()["c"]
    finally:
        conn.close()
    return {"count": total, "data_nature": "real"} | _consumer_face_m1()
