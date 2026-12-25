# -*- coding: utf-8 -*-
"""PRIVDEL-001 私域常驻智能体代办（2-sim 最小面）。

依据件：
- TDCA-HANDOFF-EXEC-L1SI264-PRIVDEL-001（施工令）／-ACK-001（步1设计确认·准予开工）
- TDCA-DESIGN-L1SI264-OWNERCARD-001（条件卡字段）／TDCA-RULING-L1SI264-OWNERCARD-PRIV-001（归私域已落定）
- 设计稿 FROM-EXEC -1094（已确认）

铁界：
- 代理 ≠ 担责：责任主体＝用户（SIM-SUBJECT）；智能体为执行体位，⛔入责任栏。
- 只读在册条文原文（compliance-core 0.3.0 规则包），⛔自造条文、⛔以模型常识补；
  无对应条文 ⟹ 答「在册无对应条文」并注明所缺。
- 条件卡 append-only：新版本新行，旧行永不动（⛔覆盖）。
- 撤销一键即时生效：撤销动作 append-only 留痕（谁、何时、撤哪张卡）。
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone

try:
    from common import TZ8, labels_dict
except Exception:  # pragma: no cover
    TZ8 = timezone(timedelta(hours=8))

    def labels_dict() -> dict:
        return {}

MODULE_VERSION = "0.1.0"

FOOTER = "智能体代理用户执行；责任主体＝用户（SIM-SUBJECT）；智能体为执行体位，⛔入责任栏"

# 代办范围明示清单：清单外事项一律回「超出代办范围」
DELEGATION_SCOPES = ["场景登记类代办（生成 SIM-CASE 之申请与提交）"]

# 意图关键词 → 在册规则（仅 compliance-core 0.3.0 在册规则，⛔自造、⛔以常识补）
RULE_KEYWORDS = [
    ("CCHK-CON-006", ["创世声明", "六要素"]),
    ("CCHK-CON-008", ["版权", "登记凭证"]),
    ("CCHK-CON-001", ["电子签名"]),
    ("CCHK-CON-002", ["仲裁"]),
    ("CCHK-CON-003", ["账期"]),
    ("CCHK-CON-004", ["计费"]),
    ("CCHK-CON-005", ["格式条款"]),
    ("CCHK-CON-007", ["准据法"]),
    ("CCHK-CON-009", ["退出"]),
    ("CCHK-CON-010", ["训练数据"]),
]

CARD_FIELD_SPEC = {
    "have": {"items": list, "domain": (str, type(None))},
    "bounds": {"region": (str, type(None)), "time_window": (dict, type(None)),
               "amount_cap": (int, float, type(None)), "non_transferables": list},
    "wish": {"consideration": (list, type(None)), "accepts_mediation": (bool, type(None)),
             "public_flags": (dict, type(None))},
}
PUBLIC_FLAG_KEYS = ("have", "bounds", "wish")


class PrivdelError(Exception):
    def __init__(self, reason_code: str, detail: str, next_step: str):
        super().__init__(detail)
        self.reason_code = reason_code
        self.detail = detail
        self.next_step = next_step


def _now_iso() -> str:
    tz = TZ8
    return datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+08:00")


def _term_datetime(value: str | None) -> datetime | None:
    """期限只收带时区 ISO；空值不设边界，⛔ 猜测或补写日期。"""
    if value is None or value == "":
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone required")
    except (TypeError, ValueError):
        raise PrivdelError("DELEGATION_TERM_INVALID", "代理期限须为带时区的 ISO 时间", "请核对起止时间格式")
    return parsed


def _term_bounds(term_start: str | None, term_end: str | None) -> tuple[datetime | None, datetime | None]:
    start = _term_datetime(term_start)
    end = _term_datetime(term_end)
    if start is not None and end is not None and end < start:
        raise PrivdelError("DELEGATION_TERM_INVALID", "代理截止时间不得早于起始时间", "请重新填写起止时间")
    return start, end


def _term_state(grant, now: datetime | None = None) -> str:
    """历史脏期限同样 fail-closed；生效判定只由本状态供 active_delegation 使用。"""
    try:
        start, end = _term_bounds(grant["term_start"], grant["term_end"])
    except PrivdelError:
        return "INVALID"
    current = now or datetime.now(timezone.utc)
    if start is not None and current < start:
        return "NOT_STARTED"
    if end is not None and current >= end:
        return "EXPIRED"
    return "ACTIVE"


def _term_text(term_start: str | None, term_end: str | None) -> str:
    return "不限期" if not term_start and not term_end else "按起止时间"


def _clean_card_fields(body: dict) -> dict:
    """校验并规范化条件卡三域；每字段可空，空＝未声明（⛔当无限）。"""
    if not isinstance(body, dict):
        raise PrivdelError("CARD_BODY_INVALID", "条件卡须为 JSON 对象", "请按 我有／我界／我愿 三域填写")
    out = {}
    for domain, spec in CARD_FIELD_SPEC.items():
        raw = body.get(domain)
        if raw is None:
            out[domain] = None
            continue
        if not isinstance(raw, dict):
            raise PrivdelError("CARD_DOMAIN_INVALID", f"「{domain}」域须为对象或空", "请核对该域结构")
        norm = {}
        for k, types in spec.items():
            v = raw.get(k)
            if v is None:
                norm[k] = [] if list in (types if isinstance(types, tuple) else (types,)) else None
                continue
            ok = isinstance(v, types) if isinstance(types, tuple) else isinstance(v, types)
            if not ok:
                raise PrivdelError("CARD_FIELD_TYPE", f"「{domain}.{k}」类型不合规格", "请核对该字段类型")
            norm[k] = v
        for extra in raw:
            if extra not in spec:
                raise PrivdelError("CARD_FIELD_UNKNOWN", f"「{domain}.{extra}」非在册字段（OWNERCARD-001 最小字段）", "请只用 我有／我界／我愿 在册字段")
        out[domain] = norm
    for extra in body:
        if extra not in CARD_FIELD_SPEC:
            raise PrivdelError("CARD_DOMAIN_UNKNOWN", f"「{extra}」非在册域", "请只用 have/bounds/wish 三域")
    flags = (out.get("wish") or {}).get("public_flags")
    if flags is not None:
        for k in flags:
            if k not in PUBLIC_FLAG_KEYS:
                raise PrivdelError("PUBLIC_FLAG_UNKNOWN", f"公开勾选键「{k}」不在册", "公开与否仅可按 have/bounds/wish 逐项勾选")
    return out


def _extract_present_keys(predicate) -> list:
    """从规则 predicate 递归抽取 present 要素名（数据驱动自规则原文，⛔手写）。"""
    keys: list = []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "present" and isinstance(v, str):
                    keys.append(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(predicate)
    return keys


class PrivDelStore:
    """私域代办存储：owner_cards（append-only 版本）＋ delegation_events（grant/revoke 留痕）。"""

    SCHEMA = [
        """
        CREATE TABLE IF NOT EXISTS owner_cards (
            card_seq INTEGER PRIMARY KEY,
            card_id TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            have_json TEXT,
            bounds_json TEXT,
            wish_json TEXT,
            public_flags_json TEXT,
            created_at TEXT NOT NULL,
            actor_id TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS delegation_events (
            seq INTEGER PRIMARY KEY,
            delegation_id TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            scope_json TEXT NOT NULL,
            term_start TEXT,
            term_end TEXT,
            actor_id TEXT NOT NULL,
            at TEXT NOT NULL
        )
        """,
    ]

    def __init__(self, conn: sqlite3.Connection, cchk):
        self.conn = conn
        self.cchk = cchk
        for sql in self.SCHEMA:
            self.conn.execute(sql)
        self.conn.commit()
        self._rules = {r.id: r for r in cchk.rules}

    # ---------- 条件卡（append-only） ----------
    def create_card(self, subject_id: str, fields: dict, actor_id: str) -> dict:
        n = self.conn.execute("SELECT COUNT(*) FROM owner_cards").fetchone()[0] + 1
        card_id = f"OWNERCARD-{n:06d}"
        return self._insert_version(card_id, subject_id, 1, fields, actor_id)

    def amend_card(self, card_id: str, subject_id: str, fields: dict, actor_id: str) -> dict:
        row = self._latest(card_id)
        if not row or row["subject_id"] != subject_id:
            raise PrivdelError("CARD_NOT_FOUND", "条件卡不存在或不属于当前主体", "请先创建条件卡")
        return self._insert_version(card_id, subject_id, int(row["version"]) + 1, fields, actor_id)

    def _insert_version(self, card_id, subject_id, version, fields, actor_id) -> dict:
        public_flags = ((fields.get("wish") or {}).get("public_flags")) or {k: False for k in PUBLIC_FLAG_KEYS}
        cur = self.conn.execute(
            "INSERT INTO owner_cards (card_id, subject_id, version, have_json, bounds_json, wish_json, public_flags_json, created_at, actor_id)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (card_id, subject_id, version,
             json.dumps(fields.get("have"), ensure_ascii=False),
             json.dumps(fields.get("bounds"), ensure_ascii=False),
             json.dumps(fields.get("wish"), ensure_ascii=False),
             json.dumps(public_flags, ensure_ascii=False),
             _now_iso(), actor_id))
        self.conn.commit()
        return {"card_id": card_id, "version": version, "card_seq": cur.lastrowid,
                "created_at": _now_iso(), "append_only": True}

    def _latest(self, card_id: str):
        return self.conn.execute(
            "SELECT * FROM owner_cards WHERE card_id=? ORDER BY version DESC LIMIT 1", (card_id,)).fetchone()

    def list_cards(self, subject_id: str) -> list:
        rows = self.conn.execute(
            "SELECT card_id, MAX(version) AS v, COUNT(*) AS versions FROM owner_cards WHERE subject_id=? GROUP BY card_id",
            (subject_id,)).fetchall()
        return [{"card_id": r["card_id"], "latest_version": r["v"], "version_count": r["versions"]} for r in rows]

    def card_history(self, card_id: str, subject_id: str) -> list:
        rows = self.conn.execute(
            "SELECT * FROM owner_cards WHERE card_id=? ORDER BY version ASC", (card_id,)).fetchall()
        if not rows or rows[0]["subject_id"] != subject_id:
            raise PrivdelError("CARD_NOT_FOUND", "条件卡不存在或不属于当前主体", "请核对卡号")
        return [{
            "version": r["version"], "have": json.loads(r["have_json"] or "null"),
            "bounds": json.loads(r["bounds_json"] or "null"), "wish": json.loads(r["wish_json"] or "null"),
            "public_flags": json.loads(r["public_flags_json"] or "{}"),
            "created_at": r["created_at"], "actor_id": r["actor_id"],
        } for r in rows]

    # ---------- 代理关系（grant/revoke 皆 append-only 留痕） ----------
    def grant(self, subject_id: str, scopes: list, term_start: str | None, term_end: str | None, actor_id: str) -> dict:
        _term_bounds(term_start, term_end)
        if self.active_delegation(subject_id):
            raise PrivdelError("DELEGATION_ALREADY_ACTIVE", "已有在生效之代理关系（可撤销后重新授权）",
                               "如需变更请先撤销，再立新授权")
        for s in scopes:
            if s not in DELEGATION_SCOPES:
                raise PrivdelError("SCOPE_OUT_OF_LIST", f"「{s}」不在代办范围明示清单", "范围只可从明示清单选取")
        n = self.conn.execute("SELECT COUNT(*) FROM delegation_events").fetchone()[0] + 1
        did = f"DELEGATION-{n:06d}"
        self.conn.execute(
            "INSERT INTO delegation_events (delegation_id, subject_id, event_type, scope_json, term_start, term_end, actor_id, at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (did, subject_id, "grant", json.dumps(scopes, ensure_ascii=False), term_start, term_end, actor_id, _now_iso()))
        self.conn.commit()
        return {"delegation_id": did, "event": "grant", "scopes": scopes,
                "term_start": term_start, "term_end": term_end,
                "term_text": _term_text(term_start, term_end), "at": _now_iso()}

    def _grant_state(self, subject_id: str):
        rows = self.conn.execute(
            "SELECT * FROM delegation_events WHERE subject_id=? ORDER BY seq ASC", (subject_id,)).fetchall()
        last_grant = None
        revoked: set = set()
        for r in rows:
            if r["event_type"] == "grant":
                last_grant = r
            elif r["event_type"] == "revoke":
                revoked.add(r["delegation_id"])
        return last_grant, revoked

    def revoke(self, subject_id: str, actor_id: str) -> dict:
        act = self.active_delegation(subject_id)
        if not act:
            last_grant, revoked = self._grant_state(subject_id)
            if (last_grant is not None and last_grant["delegation_id"] not in revoked
                    and _term_state(last_grant) == "EXPIRED"):
                act = last_grant
        if not act:
            raise PrivdelError("DELEGATION_NOT_ACTIVE", "无在生效之代理关系可撤销", "无需撤销")
        self.conn.execute(
            "INSERT INTO delegation_events (delegation_id, subject_id, event_type, scope_json, term_start, term_end, actor_id, at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (act["delegation_id"], subject_id, "revoke", act["scope_json"], None, None, actor_id, _now_iso()))
        self.conn.commit()
        return {"delegation_id": act["delegation_id"], "event": "revoke", "revoked_at": _now_iso(),
                "immediate": True}

    def active_delegation(self, subject_id: str):
        last_grant, revoked = self._grant_state(subject_id)
        if (last_grant is None or last_grant["delegation_id"] in revoked
                or _term_state(last_grant) != "ACTIVE"):
            return None
        return last_grant

    def delegation_history(self, subject_id: str) -> list:
        rows = self.conn.execute(
            "SELECT * FROM delegation_events WHERE subject_id=? ORDER BY seq ASC", (subject_id,)).fetchall()
        return [{"delegation_id": r["delegation_id"], "event": r["event_type"],
                 "scopes": json.loads(r["scope_json"]), "actor_id": r["actor_id"], "at": r["at"]}
                for r in rows]

    # ---------- 判读（只读在册条文原文；四类输出） ----------
    def match_rules(self, intent: str) -> list:
        hits = []
        for rid, kws in RULE_KEYWORDS:
            rule = self._rules.get(rid)
            if rule is None:
                continue  # 在册包内无此规则则不引用（⛔自造）
            if any(k in intent for k in kws):
                hits.append(rule)
        return hits

    def verdict(self, subject_id: str, card_id: str, intent: str) -> dict:
        act = self.active_delegation(subject_id)
        base = {"module_version": MODULE_VERSION, "labels": labels_dict(), "footer": FOOTER}
        if act is None:
            last_grant, revoked = self._grant_state(subject_id)
            hist = self.delegation_history(subject_id)
            if last_grant is not None and last_grant["delegation_id"] not in revoked:
                state = _term_state(last_grant)
                if state == "EXPIRED":
                    pointer = next(h for h in reversed(hist)
                                   if h["event"] == "grant" and h["delegation_id"] == last_grant["delegation_id"])
                    return {**base, "class": "EXPIRED",
                            "verdict": "已过期：代理授权已超过截止时间，智能体不再代办；可重新建立新授权。",
                            "trace_pointer": pointer, "no_longer_delegate": True}
                if state == "NOT_STARTED":
                    raise PrivdelError("DELEGATION_REQUIRED", "代理授权尚未开始", "请在授权起始时间后办理")
            if last_grant is not None and last_grant["delegation_id"] in revoked:
                pointer = next(h for h in reversed(hist)
                               if h["event"] == "revoke" and h["delegation_id"] == last_grant["delegation_id"])
                return {**base, "class": "REVOKED",
                        "verdict": "已撤销：本代理关系已被用户一键撤销，智能体不再代办。",
                        "trace_pointer": pointer, "no_longer_delegate": True}
            raise PrivdelError("DELEGATION_REQUIRED", "尚无在生效之代理关系", "请先在私域入口建立代理授权")
        if not any(s in act["scope_json"] for s in DELEGATION_SCOPES):
            return {**base, "class": "REFUSED",
                    "verdict": "不可办：超出代办范围（代理范围明示清单之外的事项一律不代办）。",
                    "gap": "超出代办范围", "delegation_id": act["delegation_id"]}
        row = self._latest(card_id)
        if not row or row["subject_id"] != subject_id:
            raise PrivdelError("CARD_NOT_FOUND", "条件卡不存在或不属于当前主体", "请先创建或核对条件卡")
        card = {"have": json.loads(row["have_json"] or "null"),
                "bounds": json.loads(row["bounds_json"] or "null"),
                "wish": json.loads(row["wish_json"] or "null")}
        if "登记" not in intent and "场景" not in intent:
            return {**base, "class": "REFUSED",
                    "verdict": "不可办：超出代办范围（本代办仅覆盖场景登记类事项）。",
                    "gap": "超出代办范围", "delegation_id": act["delegation_id"]}
        matched = self.match_rules(intent)
        if not matched:
            return {**base, "class": "NO_RULE",
                    "verdict": "在册无对应条文：所述事项在 compliance-core 0.3.0 在册规则中未检索到对应条文。",
                    "gap": "所缺：与所述事项对应之在册条文（本侧不推测、不以模型常识补）",
                    "rule_pack_version": self.cchk.meta.get("version"),
                    "delegation_id": act["delegation_id"]}
        rule = matched[0]
        presents = _extract_present_keys(getattr(rule, "predicate", None))
        have_items = ((card.get("have") or {}).get("items")) or []
        missing = [p for p in presents if p not in have_items]
        basis = {"rule_id": rule.id, "title": rule.title,
                 "quote": json.dumps(rule.predicate, ensure_ascii=False),
                 "source": "compliance-core pack.yaml",
                 "rule_pack_version": self.cchk.meta.get("version"),
                 "pack_digest": self.cchk.meta.get("digest")}
        if missing:
            return {**base, "class": "REFUSED",
                    "verdict": f"不可办：依据在册条文 {rule.id}「{rule.title}」，条件卡未声明所需要素。",
                    "basis": [basis],
                    "gap": "缺口：条件卡「我有」未声明 " + "、".join(missing),
                    "delegation_id": act["delegation_id"]}
        bounds = card.get("bounds") or {}
        non_tr = bounds.get("non_transferables") or []
        hit_nt = [x for x in non_tr if x and x in intent]
        if hit_nt:
            return {**base, "class": "REFUSED",
                    "verdict": f"不可办：所述事项触及条件卡「我界」声明之不得让予项（{'、'.join(hit_nt)}）。",
                    "basis": [basis],
                    "gap": "缺口：不得让予项 " + "、".join(hit_nt),
                    "delegation_id": act["delegation_id"]}
        tw = bounds.get("time_window")
        if isinstance(tw, dict) and tw.get("start") and tw.get("end"):
            now = _now_iso()
            if not (tw["start"] <= now <= tw["end"]):
                return {**base, "class": "REFUSED",
                        "verdict": "不可办：已出条件卡「我界」声明之时间窗。",
                        "basis": [basis], "gap": f"缺口：时间窗 {tw['start']}～{tw['end']} 外",
                        "delegation_id": act["delegation_id"]}
        m = re.search(r"(\d+(?:\.\d+)?)\s*SIM-UNIT", intent)
        cap = bounds.get("amount_cap")
        if m and cap is not None and float(m.group(1)) > float(cap):
            return {**base, "class": "REFUSED",
                    "verdict": "不可办：所述额度超出条件卡「我界」声明之额度上限。",
                    "basis": [basis], "gap": f"缺口：额度上限 {cap} SIM-UNIT",
                    "delegation_id": act["delegation_id"]}
        return {**base, "class": "ALLOWED",
                "verdict": f"可办：依据在册条文 {rule.id}「{rule.title}」，条件卡要素齐备、未触「我界」。",
                "basis": [basis],
                "next_step": "生成 SIM-CASE（一句话→条件卡→SIM-CASE 主链路 q2，条件卡随案作输入）",
                "delegation_id": act["delegation_id"], "card_id": card_id, "card_version": row["version"]}
