# -*- coding: utf-8 -*-
"""合规检查对外公开只读查询面（CCHKAPP-OUT-001 对外正式面）。

口径：
  - 仅匿名只读 GET（规则清单／单条规则／检查结果与报告口径三端点），不匿名接收个案检查提交；
  - 单一事实源：在册公开规则索引净面件（_read_doc 白名单读取＋清单 pin sha256_16 校验），
    与公开页、公开文档接口同源；解析或 pin 校验失败返回 503 fail-closed（不放行残缺清单）；
  - 正式对外面：不含沙盒六标六键、不含沙盒标识与演习声明句，附正式免责句与「检查不等于裁定」；
  - 限流：沿用公开只读接口在册限流阈值 _RATE_LIMIT_PER_MIN（60 次/分/客户端地址，60 秒滑动窗口）；
  - 规则语义、失败级、核验档与规则包 digest 均照公开索引原文读取，本模块不改写、不增删规则。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import hashlib
import re
import threading
import time
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from error_codes import with_code
from api_v1 import _consumer_face_m1  # noqa: E402
from public_docs_ops import (
    _RATE_LIMIT_PER_MIN,
    _REGULATION_DOCS_SRC,
    _display_slug,
    _read_doc,
)

router = APIRouter(prefix="/api/public/cchk", tags=["public-cchk"])

DOC_FILENAME = "合规规则包规则索引（compliance-core·v0.3.0）.md"
EXPECTED_PACK_DIGEST = "sha256:57007c7d07a1ee5ffc98b08f723a1cbc4242514069a3e4a99b693a79dcf43427"
REPORT_SCHEMA_VERSION = "cchk-report/0.3"

# ── 共享文案（与 tdca-site/src/lib/cchkPublicCopy.mjs 逐字一致，由 test_public_cchk.py 对账）──
DISCLAIMER = "本检查不构成法律意见，绿不排除个案违法"
NOT_VERDICT = "检查不等于裁定：检查器只出报告与风险等级，不替代裁定，检查器无任何裁定权。"
FORMAL_FACE_NOTE = "本面为正式对外查询面，不适用沙盒六标与沙盒演习声明；公开页与只读接口读取同一份在册公开规则索引文件。"
RATE_LIMIT_TEXT = "匿名只读访问按客户端网络地址限流：每分钟 60 次（60 秒滑动窗口），超出限额的请求返回 429 状态并附机器可读错误码。"
AUTH_NOTES = [
    "读：本组查询接口全部开放匿名只读访问（仅支持 GET、HEAD 安全方法），无需登录或令牌，人与机器读取同一事实源。",
    "写：本组接口不开放写入，也不匿名接收在线提交个案检查；非只读方法一律拒绝并返回非成功状态（401 或 405）及机器可读错误码，按失败即关闭处理。",
    "签：签名须由签署人本人一次性签署并留痕；本公开查询面不代签、不重放、不代收签名材料。",
]
SEMANTICS = [
    {
        "key": "hit",
        "title": "命中规则：拒绝并给出完整依据",
        "detail": "命中规则时拒绝放行，并同时给出规则号、依据条文、失败级与下一步处置建议，做到信号完备。",
        "next_step": "按返回的规则号查询对应条文与法源，依失败级处置并补齐要件。",
    },
    {
        "key": "miss",
        "title": "不命中规则：放行且记录",
        "detail": "未命中规则时不拦截放行，同时保留检查记录，不做无记录的静默放行。",
        "next_step": "在检查报告中核对本次通过项与覆盖范围记录。",
    },
    {
        "key": "version_mismatch",
        "title": "规则版本不符：拒绝或给出明确版本信号",
        "detail": "规则版本与要求不符时拒绝判定或发出明确版本信号，不使用错误版本作出通过判定。",
        "next_step": "核对规则包版本号与规则包摘要值，确认版本一致后再判断。",
    },
    {
        "key": "missing_input",
        "title": "检查输入缺字段：返回 4xx 与下一步指引",
        "detail": "检查所需字段缺失时返回 4xx 客户端错误状态，响应体携带机器可读错误码 code 与人话处置建议 next_step，不以成功状态加空结果敷衍。",
        "next_step": "按 next_step 提示补齐缺失字段后重新提交。",
    },
    {
        "key": "engine_unavailable",
        "title": "引擎或规则源不可用：返回 503 且不放行",
        "detail": "检查引擎或规则数据源不可用时返回 503 服务不可用，并按失败即关闭原则停止放行，绝不降级放行。",
        "next_step": "稍后重试；若持续不可用，暂停依赖本结果的放行流程。",
    },
    {
        "key": "repeat_consistency",
        "title": "同输入重复调用：幂等得到同结果",
        "detail": "同一输入在相同规则版本下重复调用得到一致结论；本组只读接口对相同请求返回字节一致的响应。",
        "next_step": "可比对两次请求的响应字节或摘要值验证一致性。",
    },
    {
        "key": "human_machine_same_source",
        "title": "页面与接口同源：同一事实源同一结论",
        "detail": "人读公开页与机器可读接口读取同一在册公开规则索引文件与同一口径说明，二者结论一致。",
        "next_step": "可对照公开页展示字段与接口返回字段逐项核验。",
    },
    {
        "key": "report_basis",
        "title": "检查报告：正式免责句齐、依据可回指、时点明确",
        "detail": "对外检查报告附正式免责句并声明检查不等于裁定；每条结论可回指规则号与法源条文；报告时点 as_of 由服务器接口层或存证记录给出；正式对外面不使用沙盒六标。",
        "next_step": "凭报告中的规则号查询条文与依据，并按哈希三步法复核报告完整性。",
    },
]
STATES = [
    {"value": "green", "label": "绿", "meaning": "要件齐备、判定通过（仍不排除个案违法，且不构成法律意见）。"},
    {"value": "yellow", "label": "黄", "meaning": "要件存疑，须经裁定后方可放行，且放行必须留痕。"},
    {"value": "red", "label": "红", "meaning": "红线命中，触发熔断禁止放行。"},
    {"value": "uncovered", "label": "未覆盖", "meaning": "本次检查未覆盖该项；外部依赖不可用或超出覆盖范围时如实标注，不冒充通过。"},
    {"value": "not_applicable", "label": "不适用", "meaning": "该规则对当前检查对象不适用，不计入覆盖环统计。"},
]
ON_FAIL = [
    {"value": "green", "label": "失败级 green", "meaning": "失败处置级为绿：本包公开 14 条规则均未采用此档。"},
    {"value": "yellow", "label": "失败级 yellow", "meaning": "失败处置级为黄：规则未通过时判为存疑，须经裁定后方可放行且放行留痕。"},
    {"value": "red", "label": "失败级 red", "meaning": "失败处置级为红：规则未通过时触发红线熔断，禁止放行且无豁免。"},
    {"value": "observe", "label": "失败级 observe", "meaning": "失败处置级为观察级：仅作记录不进入放行闸口；本包公开 14 条规则均未采用此档。"},
]
VERIFY_NOTES = [
    "规则核验分级为 unverified（未核验）的规则一律拒载，不进入检查与放行。",
    "核验级别为 mirror（镜像核验）的规则，失败级最高只能为 yellow（黄），不得硬化为红色阻断。",
    "未到生效日期的规则可读、可列、可报，记入未生效条文观测项，不出红也不出绿。",
    "依赖外部接口的检查点在外部接口不可用时必须报未覆盖（uncovered），不得报通过（green）。",
    "黄区放行不是豁免：须一次裁定并留痕四要素（裁定人、时点、理由、证据摘要哈希）；红区无豁免。",
    "规则包目录版本超规定时限（SLA）未更新时，拒出检查报告，只出具规则陈旧告警。",
]
AS_OF_NOTE = "报告时点（as_of）由服务器接口层或存证记录给出；离线求值内核不读系统时钟，以保证同案同包两次计算哈希一致。"
TRACEABILITY_NOTE = (
    "报告 results 数组每条记录的 rule 值即规则号，可代入 /api/public/cchk/rules/{rule_id} 查询对应题名、法源、条文、"
    "版本、核验档与失败级，并经 source_doc_url 与 doc_sha256 回指公开规则索引原文及校验完整性；"
    "报告中的 rule_pack_version 与 evidence_digest 对应接口返回的 rule_pack_version 与 digest。"
)
HASH_STEPS = [
    "第一步：取待核报告对象，移除其中的 report_sha256 字段（其余字段名与字段值保持原样，不做删改）。",
    '第二步：对该副本作 JSON 序列化，参数固定为 ensure_ascii=False、sort_keys=True、separators=(",", ":")（对象键按字典序排列、非 ASCII 字符不转义、无多余空白），并将结果按 UTF-8 编码为字节序列。',
    "第三步：对所得字节序列计算 SHA-256 摘要并取小写十六进制字符串，与报告中的 report_sha256 逐字符比对，一致即通过完整性复算。",
]
RINGS = [
    "授权配置", "结算计税", "注册缔约", "发现", "相遇", "握手", "签约",
    "交付", "验收", "履约准备", "履约", "结算分配", "信用及遗产管理", "争议裁决",
]

EXPECTED_HEADER = ["规则号", "题名", "法源", "条文", "版本", "核验档", "失败级", "归属", "要素类", "法源层", "适用环"]
RULE_KEYS = [
    "rule_id", "title", "law_source", "article", "version",
    "verification_level", "on_fail", "owner", "element_class", "law_layer", "applies_to",
]
_META_RE = re.compile(
    r"^-\s*包元数据：包名 `([^`]+)`｜版本 `([^`]+)`｜状态 `([^`]+)`｜规则数 `(\d+)`｜摘要值 `(sha256:[0-9a-f]{64})`",
    re.M,
)
_RULE_ID_RE = re.compile(r"^CCHK-[A-Z]+-\d{3}$")


class _PackUnavailable(Exception):
    pass


# ── 限流（独立桶，与 docs 桶互不抢占；阈值引用公开面同一在册常量）──
_hits: dict[str, list[float]] = {}
_hits_lock = threading.Lock()


def _now() -> float:
    return time.monotonic()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client and request.client.host else "unknown"


def _rate_limited(ip: str) -> bool:
    now = _now()
    with _hits_lock:
        lst = _hits.setdefault(ip, [])
        cutoff = now - 60.0
        while lst and lst[0] < cutoff:
            lst.pop(0)
        if len(lst) >= _RATE_LIMIT_PER_MIN:
            return True
        lst.append(now)
        return False


def _rate_limit_info() -> dict:
    return {
        "limit_per_minute": _RATE_LIMIT_PER_MIN,
        "window_seconds": 60,
        "scope": "按客户端网络地址分别计数的进程内滑动窗口",
        "over_limit_status": 429,
        "text": RATE_LIMIT_TEXT,
    }


def _guard(request: Request) -> JSONResponse | None:
    if _rate_limited(_client_ip(request)):
        body = with_code(
            {
                "detail": f"请求过于频繁，已触发公开接口限流（每分钟每地址最多 {_RATE_LIMIT_PER_MIN} 次）",
                "next_step": "请稍候再试，避免高频重复请求；可通过规则清单一次获取全部公开规则",
            },
            429,
        )
        return JSONResponse(body, status_code=429)
    return None


def _pin_sha16() -> str | None:
    return dict(_REGULATION_DOCS_SRC).get(DOC_FILENAME)


def _load_pack() -> dict:
    """每次请求现读在册公开索引件并做 pin 与结构双重校验；任一不符抛 _PackUnavailable。"""
    pin = _pin_sha16()
    if not pin:
        raise _PackUnavailable("公开清单未登记该规则索引件")
    got = _read_doc(DOC_FILENAME, "regulation")
    if got is None:
        raise _PackUnavailable("规则索引件暂不可读")
    raw, sha256_hex = got
    sha16 = sha256_hex.upper()[:16]
    if sha16 != pin.upper():
        raise _PackUnavailable("规则索引件摘要值与在册固化值不符")
    text = raw.decode("utf-8")
    m = _META_RE.search(text)
    if not m:
        raise _PackUnavailable("包元数据行缺失或格式不符")
    pack_name, version, pack_status, rc_s, digest = m.groups()
    rule_count = int(rc_s)
    if digest != EXPECTED_PACK_DIGEST or rule_count <= 0:
        raise _PackUnavailable("包摘要值或规则数与冻版值不符")

    lines = text.splitlines()
    header = None
    rows: list[list[str]] = []
    for i, ln in enumerate(lines):
        if ln.startswith("|") and ln.endswith("|"):
            cells = [c.strip() for c in ln.strip("|").split("|")]
            if cells == EXPECTED_HEADER:
                header = cells
                for nxt in lines[i + 2:]:
                    if not (nxt.startswith("|") and nxt.endswith("|")):
                        break
                    rcells = [c.strip() for c in nxt.strip("|").split("|")]
                    if len(rcells) != len(EXPECTED_HEADER):
                        raise _PackUnavailable("规则表数据行列数不符")
                    rows.append(rcells)
                break
    if header is None or len(rows) != rule_count:
        raise _PackUnavailable("规则表行数与包元数据声明规则数不一致")

    rules = []
    seen = set()
    for rcells in rows:
        if any(not c for c in rcells):
            raise _PackUnavailable("规则表存在空字段")
        item = dict(zip(RULE_KEYS, rcells))
        rid = item["rule_id"]
        if not _RULE_ID_RE.match(rid) or rid in seen:
            raise _PackUnavailable("规则号格式异常或重复")
        seen.add(rid)
        rules.append(item)

    slug = _display_slug(DOC_FILENAME)
    qslug = quote(slug, safe="")
    source = {
        "family": "regulation",
        "doc_filename": DOC_FILENAME,
        "doc_slug": slug,
        "doc_sha256": sha256_hex,
        "doc_sha256_16": sha16,
        "doc_api_url": f"/api/public/docs/regulation/{qslug}",
        "doc_page_url": f"/docs/regulation/{qslug}",
    }
    return {
        "pack": pack_name,
        "rule_pack_version": version,
        "pack_status": pack_status,
        "rule_count": len(rules),
        "digest": digest,
        "rules": rules,
        "source": source,
    }


def _unavailable_response() -> JSONResponse:
    body = with_code(
        {
            "detail": "规则数据源暂不可用或完整性校验未通过，本次查询不予放行",
            "next_step": "请稍后重试；恢复前请以已公示的在册规则索引原文为准，勿据残缺结果放行",
        },
        503,
    )
    return JSONResponse(body, status_code=503)


def _base_fields(pack: dict) -> dict:
    return {
        "pack": pack["pack"],
        "rule_pack_version": pack["rule_pack_version"],
        "pack_status": pack["pack_status"],
        "rule_count": pack["rule_count"],
        "digest": pack["digest"],
        "source": pack["source"],
        "disclaimer": DISCLAIMER,
        "check_not_verdict": NOT_VERDICT,
        "formal_face_note": FORMAL_FACE_NOTE,
        "rate_limit": _rate_limit_info(),
    }


def _rule_with_links(item: dict, source: dict) -> dict:
    out = dict(item)
    out["rule_api"] = f"/api/public/cchk/rules/{item['rule_id']}"
    out["source_doc_url"] = source["doc_api_url"]
    out["source_doc_page"] = source["doc_page_url"]
    return out


@router.get("/rules")
def list_rules(request: Request):
    """规则清单（匿名只读，含 14 条规则全部公开字段与来源回指）。"""
    deny = _guard(request)
    if deny is not None:
        return deny
    try:
        pack = _load_pack()
    except _PackUnavailable:
        return _unavailable_response()
    body = _base_fields(pack)
    body.update({
        "online_check": False,
        "auth": "匿名只读（无需凭据，仅开放 GET/HEAD）",
        "endpoint_paths": [
            "/api/public/cchk/rules",
            "/api/public/cchk/rules/{rule_id}",
            "/api/public/cchk/check-result-spec",
        ],
        "rules": [_rule_with_links(r, pack["source"]) for r in pack["rules"]],
    })
    body.update(_consumer_face_m1())
    return body


@router.get("/rules/{rule_id}")
def get_rule(rule_id: str, request: Request):
    """单条规则（按规则号精确匹配；未知规则统一 404 带 code 与 next_step）。"""
    deny = _guard(request)
    if deny is not None:
        return deny
    try:
        pack = _load_pack()
    except _PackUnavailable:
        return _unavailable_response()
    for item in pack["rules"]:
        if item["rule_id"] == rule_id:
            body = _base_fields(pack)
            body.update(_rule_with_links(item, pack["source"]))
            return body
    body = with_code(
        {
            "detail": "该规则不存在或未列入公开规则清单",
            "next_step": "请核对规则号拼写，或先查询规则清单 /api/public/cchk/rules 获取有效规则号",
        },
        404,
    )
    return JSONResponse(body, status_code=404)


def _report_spec(pack: dict) -> dict:
    return {
        "report_schema_version": REPORT_SCHEMA_VERSION,
        "disclaimer": DISCLAIMER,
        "check_not_verdict": NOT_VERDICT,
        "as_of_note": AS_OF_NOTE,
        "header_fields": [
            {"name": "pack", "meaning": "规则包名称（本包为 compliance-core）"},
            {"name": "rule_pack_version", "meaning": "本次检查所用规则包版本号（如 0.3.0）"},
            {"name": "pack_status", "meaning": "规则包状态（冻版生效包为 frozen-effective）"},
            {"name": "evidence_digest", "meaning": "本次检查所用规则包摘要值（sha256: 加 64 位十六进制）"},
            {"name": "schema_version", "meaning": "报告结构版本号（当前为 cchk-report/0.3）"},
            {"name": "data_nature", "meaning": "报告数据性质标注（沿用站点存证记录约定字段）"},
            {"name": "permission", "meaning": "访问权限级别标注（沿用站点存证记录约定字段）"},
            {"name": "nca_watermark", "meaning": "存证水印标识（沿用站点存证记录约定字段）"},
            {"name": "report_sha256", "meaning": "报告完整性摘要：对不含本字段的报告体按固定参数序列化后计算 SHA-256（算法见下方三步）"},
            {"name": "as_of", "meaning": "报告时点（由服务器接口层或存证记录给出，不在离线求值内核内生成）"},
        ],
        "result_fields": [
            {"name": "rule", "meaning": "规则号：凭此值经单条规则接口回指题名、法源、条文、版本、核验档与失败级"},
            {"name": "title", "meaning": "规则题名（与公开规则清单逐字一致）"},
            {"name": "state", "meaning": "本条检查五态结论（green／yellow／red／uncovered／not_applicable）"},
            {"name": "note", "meaning": "本条判定说明（信号与理由摘要）"},
            {"name": "on_fail", "meaning": "该规则的失败处置级（取公开清单失败级原值）"},
            {"name": "owner", "meaning": "核验执行主体类型（machine 机器核验／human 人工核验）"},
            {"name": "element_class", "meaning": "要素类别标记（取自规则元数据）"},
            {"name": "law_layer", "meaning": "法源层标记（取自规则元数据：meta／interp／negspace）"},
            {"name": "institution_state", "meaning": "制度三态裁定栏：检查器只留空不填值，制度状态裁定与检查五态结论分栏不混写"},
        ],
        "coverage_fields": [
            {"name": "rules_evaluated", "meaning": "本次实际求值的规则条数"},
            {"name": "covered_rings", "meaning": "本次覆盖的环节名称列表（按十四环权威序排列，仅计非不适用规则所及且属于十四环的环节）"},
            {"name": "uncovered_rings", "meaning": "本次未覆盖的环节名称列表（十四环中未被覆盖的环节）"},
            {"name": "uncovered", "meaning": "未覆盖环数（等于 uncovered_rings 列表长度）"},
            {"name": "coverage", "meaning": "覆盖环数比，形如 X/14：分母恒为十四环总数 14，不是规则条数；规则项维度的覆盖与未覆盖数量另在报告首页给出"},
            {"name": "observations", "meaning": "未生效条文观测项数组（可选字段：规则可读可列可报但不出红不出绿）"},
            {"name": "trigger_point", "meaning": "检查触发点留痕（可选字段，如制度件发布前或协作发起前）"},
        ],
        "visibility_levels": [
            {"level": "L0", "audience": "任意第三方", "content": "结论、规则号、规则包版本与报告摘要哈希 report_sha256"},
            {"level": "L1", "audience": "协作相对方", "content": "在 L0 基础上增加逐要件结论与证据摘要哈希，不含证据原文"},
            {"level": "L2", "audience": "裁定与审计", "content": "全字段及证据原文（按权限开放，不在本匿名只读面提供）"},
        ],
        "traceability": TRACEABILITY_NOTE,
        "traceability_template": "/api/public/cchk/rules/{rule_id}",
        "traceability_example_url": f"/api/public/cchk/rules/{pack['rules'][0]['rule_id']}",
        "hash_verify_steps": list(HASH_STEPS),
        "uncovered_note": "未覆盖（uncovered）是一等状态：外部依赖不可用或超出覆盖范围时必须如实报未覆盖，不得报通过；报告须如实给出覆盖与未覆盖统计。",
        "boundary_note": "本对外面提供规则与检查结果口径的查询及检查报告对外格式说明，不匿名在线接收个案检查材料，也不在本查询接口内生成个案绿红结论。",
    }


@router.get("/check-result-spec")
def check_result_spec(request: Request):
    """检查结果与报告口径（匿名只读：检查口径、五态、失败级、限流、鉴权边界与报告回指格式）。"""
    deny = _guard(request)
    if deny is not None:
        return deny
    try:
        pack = _load_pack()
    except _PackUnavailable:
        return _unavailable_response()

    on_fail_counts: dict[str, int] = {}
    level_counts: dict[str, int] = {}
    for r in pack["rules"]:
        on_fail_counts[r["on_fail"]] = on_fail_counts.get(r["on_fail"], 0) + 1
        level_counts[r["verification_level"]] = level_counts.get(r["verification_level"], 0) + 1

    body = _base_fields(pack)
    body.update({
        "online_check": False,
        "semantics": SEMANTICS,
        "states": STATES,
        "on_fail_levels": ON_FAIL,
        "on_fail_counts": on_fail_counts,
        "verification_level_counts": level_counts,
        "verification_notes": VERIFY_NOTES,
        "rings": RINGS,
        "auth_boundary": {
            "principle": "鉴权三分：读、写、签分离",
            "notes": list(AUTH_NOTES),
            "anonymous_read": True,
            "write_route_defined": False,
        },
        "report_spec": _report_spec(pack),
    })
    return body
