# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# 制度基线运行态观测（只读投影面）：
#   - 唯一权威为在册 NCA-REGISTRY 与现行性台账；本模块只读其投影文件，⛔ 第二写入面。
#   - 状态一律由数据实时算得；缺数据 fail-closed 显示「未建立／未对表」，⛔ 写死绿、⛔ 以 0 冒充未建立。
#   - 公开白名单：件名、版本、生效日、状态、清单、周期与摘要哈希；过程件与判据细节不下放。
# =============================================================================
"""制度基线运行态观测只读端点（GET /api/v1/governance/baseline）。"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, Response

from api_v1 import _consumer_face_m1, _nca_watermark

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/governance", tags=["governance-baseline"])

_CN_TZ = dt.timezone(dt.timedelta(hours=8))
_VNORM_RE = re.compile(r"V\d+\.\d+(?:\.\d+)?")

CAN_PROVE = [
    "可核基线身份与版本：当前基线所载柱版本、基线生效日、复审到期日与基线件摘要 sha256_16（前 16 位大写）可由投影及对应在册原件复核。",
    "可核签批落点：基线换柱签批落地件与现行柱签批落地件是否在登记索引内有 ok 状态记录，已在 sources 的 nca_registered 字段给出。",
    "可核基线构成清单：五件与第六类成员的名称、族码、基线表版本、件头版本、生效日、基线表态与公开属性逐项列出。",
    "可核状态算法：红绿与到期状态由今日日期、next_review、基线载柱版本与现行柱版本实时比较得出，本页与接口同源。",
    "可核现行性台账在登计数：current 与 pending 为现行性登记台账在登明细行按行内版本／状态字样实算，口径与台账时点随 counts_meta 一并给出。",
    "可核来源锚点：sources 给出各来源中文名、原件字节 sha256_16、时点与登记布尔值，可按哈希回核在册原件。",
]

CANNOT_PROVE_BASE = [
    "本接口为在册登记索引与现行性台账的只读投影，不是第二权威源，也不构成对基线原件的修改或重签。",
    "现行性台账明细行计数不等于制度本体全量分母；不得以 current/pending 件数推断制度膨胀率或综合健康度。",
    "现行性台账未设退役状态栏与同名冲突栏，故 retired 与 name_conflicts 为未建立（空值），不以 0 冒充；三族待登部分台账未给件数，未并入 pending。",
    "四件合一版在基线表中的「维持」仅表示基线内关系维持，不代判其单件转正签批状态；其件头自载待复核／待核查状态以原文为准。",
    "readings 中膨胀（inflation）与失效（failure）口径未建立，给空值；僵化（ossification）仅以距上次对表自然日数呈现，非制度质量评分。",
    "触发线 TR-1 因本体全量分母未建立而不判命中（hit 为空值）；TR-2 与 TR-3 采用明示的代理口径，代理未覆盖的变更不保证被捕获。",
    "公开响应仅含件名、版本、生效日、状态、清单、周期与摘要哈希白名单字段；判据细节、过程件与裁定原文请按权限在册内核阅。",
]


def _parse_date(v: Any) -> dt.date | None:
    if not isinstance(v, str) or not v.strip():
        return None
    s = v.strip()[:10]
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def _vnorm(v: Any) -> str | None:
    if not isinstance(v, str) or not v.strip():
        return None
    m = _VNORM_RE.search(v)
    return m.group(0) if m else v.strip()


def _int_or_none(v: Any) -> int | None:
    if isinstance(v, bool):
        return None
    return v if isinstance(v, int) else None


def _num_or_none(v: Any) -> Any:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        try:
            float(v)
            return v
        except ValueError:
            return None
    return None


def _default_runtime_loader() -> dict:
    from api_v1 import system_overview

    ov = system_overview() or {}
    d = ov.get("data") or {}
    return {
        "deliveries": _int_or_none(d.get("total_deliveries")),
        "tax_settled": _num_or_none(d.get("total_tax_settled")),
        "fused": _int_or_none(d.get("total_fused")),
        "fail_closed": _int_or_none(d.get("total_fail_closed")),
        "theta": _num_or_none(d.get("theta")),
        "data_nature": ov.get("data_nature") if ov.get("data_nature") in ("real", "simulated") else None,
    }


def _default_announcement_checker(since_date: str | None) -> int | None:
    """返回上次对表日之后新发布的公告条数；读取异常返回 None（不冒充 0）。"""
    if not since_date or _parse_date(since_date) is None:
        return None
    from api_v1 import get_session
    from db import models as M

    with get_session() as s:
        rows = s.query(M.Announcement.published_at).all()
    n = 0
    for r in rows:
        raw = str(r[0] or "")[:10]
        d = _parse_date(raw)
        if d is not None and raw > since_date:
            n += 1
    return n


def _projection_path() -> Path:
    override = os.environ.get("TDCA_BASELINE_PROJECTION", "").strip()
    if override:
        return Path(override)
    base = Path(os.environ.get("OPS_FILES_DIR", "/var/lib/tdca-ops-files"))
    return base / "governance" / "baseline-projection.json"


def _load_projection() -> dict | None:
    p = _projection_path()
    try:
        raw = p.read_bytes()
        doc = json.loads(raw)
        return doc if isinstance(doc, dict) else None
    except FileNotFoundError:
        logger.warning("governance baseline projection missing: %s", p.name)
        return None
    except Exception as exc:  # noqa: BLE001
        logger.warning("governance baseline projection unreadable (%s): %s", p.name, type(exc).__name__)
        return None


def _safe_members(raw: Any) -> list[dict]:
    out = []
    if not isinstance(raw, list):
        return out
    for m in raw:
        if not isinstance(m, dict):
            continue
        out.append({
            "id": m.get("id") if isinstance(m.get("id"), str) else None,
            "name": m.get("name") if isinstance(m.get("name"), str) else None,
            "role": m.get("role") if isinstance(m.get("role"), str) else None,
            "version": m.get("version") if isinstance(m.get("version"), str) else None,
            "file_version": m.get("file_version") if isinstance(m.get("file_version"), str) else None,
            "effective": _parse_date(m.get("effective")).isoformat() if _parse_date(m.get("effective")) else None,
            "status": m.get("status") if isinstance(m.get("status"), str) else None,
            "public": bool(m.get("public")) if m.get("public") is not None else None,
        })
    return out


def build_response(
    source_doc: dict | None,
    *,
    today: dt.date | str | None = None,
    generated_at: str | None = None,
    runtime_loader: Callable[[], dict] | None = None,
    announcement_checker: Callable[[str | None], int | None] | None = None,
) -> dict:
    """由投影事实与运行读数实时构造观测响应（纯函数，便于注入日期与异常测试）。"""
    now_cn = dt.datetime.now(_CN_TZ)
    if today is None:
        today_d = now_cn.date()
    elif isinstance(today, dt.date):
        today_d = today
    else:
        today_d = _parse_date(today) or now_cn.date()
    gen_at = generated_at or now_cn.isoformat(timespec="seconds")
    today_s = today_d.isoformat()

    src_ok = isinstance(source_doc, dict) and source_doc.get("data_complete") is True
    missing_reasons: list[str] = []
    b_in: dict = {}
    p_in: dict = {}
    lc_base: dict = {}

    if not isinstance(source_doc, dict):
        missing_reasons.append("基线投影文件缺失或不可解析")
    elif source_doc.get("data_complete") is not True:
        mr = source_doc.get("missing_reasons")
        extra = "；".join(str(x) for x in mr) if isinstance(mr, list) and mr else "投影自报核心事实不齐"
        missing_reasons.append("投影数据不完整：" + extra)
    else:
        b_in = source_doc.get("baseline") if isinstance(source_doc.get("baseline"), dict) else {}
        p_in = source_doc.get("pillar") if isinstance(source_doc.get("pillar"), dict) else {}
        lc_base = source_doc.get("last_check_base") if isinstance(source_doc.get("last_check_base"), dict) else {}
        if not b_in:
            missing_reasons.append("缺基线条目")
        if _vnorm(p_in.get("version")) is None:
            missing_reasons.append("缺现行柱版本")
        if _vnorm(p_in.get("baseline_pillar_version") or b_in.get("version")) is None:
            missing_reasons.append("缺基线载柱版本")
        if _parse_date(lc_base.get("at")) is None:
            missing_reasons.append("缺上次对表日期")

    base_pv = p_in.get("baseline_pillar_version") or b_in.get("version")
    cur_pv = p_in.get("version")
    base_pv_n, cur_pv_n = _vnorm(base_pv), _vnorm(cur_pv)
    pillar_current = (base_pv_n == cur_pv_n) if (base_pv_n is not None and cur_pv_n is not None) else None

    next_review_raw = b_in.get("next_review") if b_in else None
    next_review_d = _parse_date(next_review_raw)
    next_review = next_review_d.isoformat() if next_review_d else None

    last_at_d = _parse_date(lc_base.get("at")) if lc_base else None
    last_at = last_at_d.isoformat() if last_at_d else None
    days_since_last = (today_d - last_at_d).days if last_at_d else None

    if missing_reasons:
        status = "UNESTABLISHED"
        status_label = "未建立／未对表"
        fail_closed = True
        overdue_days = (today_d - next_review_d).days if (next_review_d and today_d > next_review_d) else (0 if next_review_d else None)
        status_reasons = missing_reasons + ["fail-closed：缺核心对表事实，不判绿、不以 0 代未建立"]
        # fail-closed 时柱一致性不据局部字段下「现行」结论
        pillar_current_out = None
    else:
        fail_closed = False
        pillar_current_out = pillar_current
        reasons: list[str] = []
        if not b_in.get("signed"):
            reasons.append("基线件未见登记索引内生效签批记录")

        if next_review_d is None:
            status = "EXPIRED"
            overdue_days = None
            reasons.append("缺有效复审到期日 next_review（红）")
        elif today_d > next_review_d:
            overdue_days = (today_d - next_review_d).days
            status = "EXPIRED"
            reasons.append(f"今日 {today_s} 已逾复审到期日 {next_review}（逾期 {overdue_days} 个自然日）")
        elif today_d == next_review_d:
            overdue_days = 0
            status = "DUE"
            reasons.append(f"今日 {today_s} 即复审到期日 {next_review}，到期当日提示对表")
        else:
            overdue_days = 0
            status = "ACTIVE"
            reasons.append(f"今日 {today_s} 未逾复审到期日 {next_review}")

        if pillar_current is not True:
            status = "EXPIRED"
            reasons.append(f"基线载柱版本 {base_pv} 与现行柱版本 {cur_pv} 不一致（红）")
        else:
            reasons.append(f"基线载柱 {base_pv} 与现行柱 {cur_pv} 一致")

        if not b_in.get("signed") and status == "ACTIVE":
            status = "EXPIRED"

        status_label = {
            "ACTIVE": "现行有效",
            "DUE": "今日到期·待对表",
            "EXPIRED": "失效／红",
        }[status]
        status_reasons = reasons

    members = _safe_members(source_doc.get("members")) if isinstance(source_doc, dict) else []

    if src_ok and isinstance(source_doc.get("counts"), dict):
        c_in = source_doc["counts"]
        counts = {
            "current": _int_or_none(c_in.get("current")),
            "retired": _int_or_none(c_in.get("retired")),
            "pending": _int_or_none(c_in.get("pending")),
            "name_conflicts": _int_or_none(c_in.get("name_conflicts")),
        }
        cm_in = source_doc.get("counts_meta") if isinstance(source_doc.get("counts_meta"), dict) else {}
        counts_meta = {
            "ledger_version": cm_in.get("ledger_version") if isinstance(cm_in.get("ledger_version"), str) else None,
            "ledger_as_of": cm_in.get("ledger_as_of") if isinstance(cm_in.get("ledger_as_of"), str) else None,
            "ledger_rows": _int_or_none(cm_in.get("ledger_rows")),
            "scope": cm_in.get("scope") if isinstance(cm_in.get("scope"), str) else "现行性登记台账在登行",
            "retired_note": cm_in.get("retired_note") if isinstance(cm_in.get("retired_note"), str) else "未建立",
            "name_conflicts_note": cm_in.get("name_conflicts_note") if isinstance(cm_in.get("name_conflicts_note"), str) else "未建立",
            "pending_note": cm_in.get("pending_note") if isinstance(cm_in.get("pending_note"), str) else None,
        }
    else:
        counts = {"current": None, "retired": None, "pending": None, "name_conflicts": None}
        counts_meta = {
            "ledger_version": None,
            "ledger_as_of": None,
            "ledger_rows": None,
            "scope": "现行性登记台账在登行（投影未就绪，计数未建立）",
            "retired_note": "未建立（不以 0 冒充）",
            "name_conflicts_note": "未建立（不以 0 冒充）",
            "pending_note": "未建立（不以 0 冒充）",
        }

    ledger_as_of = lc_base.get("ledger_as_of") if isinstance(lc_base.get("ledger_as_of"), str) else counts_meta.get("ledger_as_of")
    if last_at:
        ledger_note = (
            f"；现行性登记台账时点为 {ledger_as_of}，与本次对表日不同，计数仍按该台账时点口径"
            if ledger_as_of and ledger_as_of != last_at
            else "；现行性登记台账时点与本次对表日一致"
        )
        lc_result = f"上次对表日 {last_at}（有基线落地件支撑）{ledger_note}"
    else:
        lc_result = "未对表（缺上次对表日期，fail-closed）" + (f"；台账时点 {ledger_as_of}" if ledger_as_of else "")

    last_check = {
        "at": last_at,
        "result": lc_result,
        "overdue_days": overdue_days,
        "days_since_last_check": days_since_last,
        "ledger_as_of": ledger_as_of,
    }

    readings = {
        "inflation": None,
        "ossification": days_since_last,
        "failure": None,
    }
    readings_note = {
        "inflation": "膨胀读数未建立：本体全量分母与增量比对口径未定，不以件数或计数差替代，给空值（未建立）。",
        "ossification": "僵化读数＝距上次对表自然日数（由今日减 last_check.at 实时算得）；缺上次对表日给空值，非质量评分。",
        "failure": "失效读数未建立：失效判据与退役状态栏未在台账建立，不以 0 或件数冒充，给空值（未建立）。",
    }

    cycle_rule = source_doc.get("cycle_rule") if (isinstance(source_doc, dict) and isinstance(source_doc.get("cycle_rule"), dict)) else None

    # 三触发线（hit: True / False / None；None＝未建立，⛔ 以 False 冒充）
    tr1 = {
        "hit": None,
        "basis": "制度本体全量分母与基线外增删逐项比对口径未建立，TR-1 命中与否给空值（未建立），不以未命中冒充。",
    }
    if last_at:
        n_tr2 = sum(
            1 for m in members
            if _parse_date(m.get("effective")) is not None and (m.get("effective") or "") > last_at
        )
        tr2 = {
            "hit": n_tr2 > 0,
            "basis": f"代理口径：成员生效日晚于上次对表日 {last_at} 的成员 {n_tr2} 件（按生效日代理换版生效，未逐族重放版本链）。",
        }
    else:
        tr2 = {"hit": None, "basis": "缺上次对表日期，TR-2 未建立。"}

    checker = announcement_checker or _default_announcement_checker
    if last_at:
        try:
            n_ann = checker(last_at)
        except Exception as exc:  # noqa: BLE001
            logger.warning("governance baseline TR-3 announcement check failed: %s", type(exc).__name__)
            n_ann = None
        if isinstance(n_ann, int) and not isinstance(n_ann, bool) and n_ann >= 0:
            tr3 = {
                "hit": n_ann > 0,
                "basis": f"代理口径：上次对表日 {last_at} 之后新发布站内公告 {n_ann} 条（以公告发布代理对外可见面变更，非公告面改动未全量入算）。",
            }
        else:
            tr3 = {"hit": None, "basis": "公告发布记录未能读取，TR-3 代理计数未建立（给空值，不以 0 冒充）。"}
    else:
        tr3 = {"hit": None, "basis": "缺上次对表日期，TR-3 未建立。"}

    triggers = {"TR-1": tr1, "TR-2": tr2, "TR-3": tr3}
    triggers_hit = [k for k in ("TR-1", "TR-2", "TR-3") if triggers[k]["hit"] is True]

    r_loader = runtime_loader or _default_runtime_loader
    try:
        r_raw = r_loader() or {}
        runtime = {
            "deliveries": _int_or_none(r_raw.get("deliveries")),
            "tax_settled": _num_or_none(r_raw.get("tax_settled")),
            "fused": _int_or_none(r_raw.get("fused")),
            "fail_closed": _int_or_none(r_raw.get("fail_closed")),
            "theta": _num_or_none(r_raw.get("theta")),
            "data_nature": r_raw.get("data_nature") if r_raw.get("data_nature") in ("real", "simulated") else None,
        }
        runtime_ok = all(runtime[k] is not None for k in ("deliveries", "tax_settled", "fused", "fail_closed", "theta"))
    except Exception as exc:  # noqa: BLE001
        logger.warning("governance baseline runtime loader failed: %s", type(exc).__name__)
        runtime = {
            "deliveries": None, "tax_settled": None, "fused": None,
            "fail_closed": None, "theta": None, "data_nature": None,
        }
        runtime_ok = False

    provenance = {
        "baseline": {"as_of": b_in.get("as_of") if b_in else None, "source": "制度新基线换柱追加件及其签批落地件投影", "endpoint": "/api/v1/governance/baseline"},
        "pillar": {"as_of": p_in.get("effective_at") if p_in else None, "source": "制度治理规范现行版文档与签批落地件投影", "endpoint": "/api/v1/governance/baseline"},
        "members": {"as_of": b_in.get("as_of") if b_in else None, "source": "基线构成表与各成员在册原件投影", "endpoint": "/api/v1/governance/baseline"},
        "counts": {"as_of": ledger_as_of, "source": counts_meta.get("scope") or "现行性登记台账在登行", "endpoint": "/api/v1/governance/baseline"},
        "last_check": {"as_of": last_at, "source": "基线对表落地件与现行性登记台账时点", "endpoint": "/api/v1/governance/baseline"},
        "readings": {"as_of": last_at, "source": "由 last_check 与今日日期实时计算（未建立项给空值）", "endpoint": "/api/v1/governance/baseline"},
        "triggers": {"as_of": last_at, "source": "周期与触发线追加件＋成员生效日＋公告发布记录实时核算", "endpoint": "/api/v1/governance/baseline"},
        "runtime": {"as_of": gen_at, "source": "运行指标快照（同源接口 /api/v1/system/overview，口径见其 data_nature）", "endpoint": "/api/v1/system/overview"},
    }

    cannot_prove = list(CANNOT_PROVE_BASE)
    extra_interp = source_doc.get("extra_interp_unlisted") if isinstance(source_doc, dict) else None
    if isinstance(extra_interp, int) and not isinstance(extra_interp, bool) and extra_interp > 0:
        cannot_prove.append(
            f"登记目录中另有 {extra_interp} 族解释文件未在本基线件逐件明列，本面不代判其是否属于第六类入基范围（仅给实算差值）。"
        )
    cannot_prove.append("对表周期条款原文以在册追加件为准，台账内周期条款尚未入仓，本面周期说明为投影摘要。")

    sources = []
    if isinstance(source_doc, dict) and isinstance(source_doc.get("sources"), list):
        for s in source_doc["sources"]:
            if not isinstance(s, dict):
                continue
            sources.append({
                "label": s.get("label") if isinstance(s.get("label"), str) else None,
                "sha256_16": s.get("sha256_16") if isinstance(s.get("sha256_16"), str) else None,
                "as_of": s.get("as_of") if isinstance(s.get("as_of"), str) else None,
                "nca_registered": s.get("nca_registered") if isinstance(s.get("nca_registered"), bool) else None,
            })

    as_of = b_in.get("as_of") if b_in and isinstance(b_in.get("as_of"), str) else last_at

    return {
        "as_of": as_of,
        "generated_at": gen_at,
        "projection_built_at": source_doc.get("projection_built_at") if isinstance(source_doc, dict) and isinstance(source_doc.get("projection_built_at"), str) else None,
        "nca_registry_as_of": source_doc.get("nca_registry_as_of") if isinstance(source_doc, dict) and isinstance(source_doc.get("nca_registry_as_of"), str) else None,
        "data_nature": "real",
        "data_nature_note": "data_nature=real 指基线台账事实与接口实时计算为真实读取投影；运行读数口径另见 runtime.data_nature（运行快照自载口径）。",
        "baseline": {
            "id": b_in.get("id") if b_in else None,
            "name": b_in.get("name") if b_in else "制度新基线",
            "version": b_in.get("version") if b_in else None,
            "effective_at": b_in.get("effective_at") if b_in else None,
            "status": status,
            "status_label": status_label,
            "fail_closed": fail_closed,
            "status_reasons": status_reasons,
            "next_review": next_review,
            "signed": bool(b_in.get("signed")) if b_in else None,
            "digest": b_in.get("digest") if b_in else None,
            "as_of": as_of,
        },
        "pillar": {
            "id": p_in.get("id") if p_in else "TDCA-STD-INSTITUTION-GOVERNANCE-001",
            "version": cur_pv,
            "effective_at": p_in.get("effective_at") if p_in else None,
            "current": pillar_current_out,
            "baseline_pillar_version": base_pv,
            "signed": bool(p_in.get("signed")) if p_in else None,
        },
        "members": members,
        "counts": counts,
        "counts_meta": counts_meta,
        "last_check": last_check,
        "triggers_hit": triggers_hit,
        "triggers": triggers,
        "triggers_note": "hit=true 为按所示口径命中；hit=空值为未建立或数据不足（不等于未命中）；triggers_hit 仅收 hit=true 项。",
        "cycle_rule": cycle_rule,
        "readings": readings,
        "readings_note": readings_note,
        "runtime": runtime,
        "runtime_complete": runtime_ok,
        "provenance": provenance,
        "can_prove": CAN_PROVE,
        "cannot_prove": cannot_prove,
        "sources": sources,
    }


@router.get("/baseline", summary="制度基线运行态观测（匿名只读投影，状态由数据算得）")
def governance_baseline(response: Response):
    """制度基线运行态观测（匿名只读投影，状态由数据算得，缺数据 fail-closed）。"""
    response.headers["Cache-Control"] = "no-store"
    doc = _load_projection()
    payload = build_response(doc)
    return _nca_watermark(payload, nature="real") | _consumer_face_m1()
