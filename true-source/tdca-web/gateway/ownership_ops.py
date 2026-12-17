# -*- coding: utf-8 -*-
"""
P8a 权属登记管理（一期段）：/api/v1/ownership/* —— 登记／变更／注销／查询（权属侧）。

口径（组四 P8a 要件）：
  - 登记二分（《TDCA 注册登记制度》V1.0-FROZEN）：权属登记＝归谁／授权登记＝谁能怎么用；
    本面只做权属侧四操作；转让／许可属权利处分，⛔ 一期不做（归 8b）；
  - 入口＝凡具表达形式者皆可登记；每件须载生成来源谱系（与 P2 谱系账本口径互通）；
  - 场景 ⛔ 非必须——载明适用时从宽，⛔ 不得因无场景拒登记；
  - 法域四支仅为索引分支（表达形式→著作权／发明→专利法／数字结构化→数据法／标识→商标法），
    ⛔ 不代作法律判定、⛔ 不就权利归属下结论；
  - 公开面守四条不公开负空间：内部编号／凭据密钥／自然人敏感信息／负空间词面——
    写入时 fail-closed 拦截（400），读取时兜底脱敏（⛔ 不回显命中内容）；
  - 全程 SIMULATED 硬标注；改动走 PR；⛔ 不重写制度正文、⛔ 不复制另存。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from db import get_session, get_sessionmaker  # noqa: E402
from db import models as M  # noqa: E402
from api_v1 import _nca_append, _nca_watermark, _require_session_user, _utc  # noqa: E402
from rights_bundle import rb_parse  # noqa: E402

router = APIRouter(prefix="/api/v1/ownership", tags=["ownership"])
from ops_auth_gate import require_write_privilege  # noqa: E402  AUTHFOUR-001/D-1

# 法域四支（索引分支，⛔ 不代作法律判定）
JURISDICTION_BRANCHES = {
    "copyright": {"branch": "著作权", "entry": "表达形式"},
    "patent": {"branch": "专利法", "entry": "发明"},
    "data": {"branch": "数据法", "entry": "数字结构化"},
    "trademark": {"branch": "商标法", "entry": "标识"},
}

# MINPATH-001（2026-12-12，L1SI250）：登记三态——TDCA-STD-L1SI250-REGINTERNAL-001
# RG-1 值域封闭；RG-2 REG-INTERNAL ⟹ third_party_effect==false；
# RG-3 REG-NATIONAL ⟹ 必携 certificate_no（建设期国家登记机构不可达，见下 REG_NATIONAL_BLOCKED）
REG_STATES = ("REG-NATIONAL", "REG-INTERNAL", "REG-NONE")
# 页面/匿名面显示全称（RG-5：⛔ 简写「已登记」——仅 REG-NATIONAL 可用该字样）
REG_STATE_DISPLAY = {
    "REG-NATIONAL": "已登记（国家登记）",
    "REG-INTERNAL": "内部登记（未接通国家登记）",
    "REG-NONE": "未登记",
}

# 四条不公开负空间（写入拦截／读取兜底脱敏；命中只报类别，⛔ 不回显内容）
_PUBLIC_SPACE_PATTERNS = [
    ("凭据密钥形态", re.compile(
        r"(?i)(password|passwd|secret|token|api[_-]?key|access[_-]?token|"
        r"authorization|credential)\s*[:=]")),
    ("凭据密钥形态", re.compile(r"(?i)bearer\s+[a-z0-9._\-]{8,}")),
    ("自然人敏感信息", re.compile(r"\b\d{17}[\dXx]\b")),
    ("自然人敏感信息", re.compile(r"\b1[3-9]\d{9}\b")),
    ("内部编号词面", re.compile(
        r"(?i)\b(GSEQ-\d+|L\d+SI\d+|KIMI-L\d+SI\d+|NCA-WEB-[0-9a-f]{6,})\b")),
    ("负空间词面", re.compile(r"NSFL|负空间")),
]


def _public_space_hits(fields: dict) -> list:
    """四条不公开负空间扫描：返回命中类别（去重；⛔ 不含命中内容）。"""
    hits = []
    for name, pat in _PUBLIC_SPACE_PATTERNS:
        for value in fields.values():
            if value and pat.search(str(value)) and name not in hits:
                hits.append(name)
    return hits


def _redact(fields: dict) -> dict:
    """读取兜底脱敏：命中字段以占位符替换（不公开面不回显）。"""
    out = {}
    for key, value in fields.items():
        text = "" if value is None else str(value)
        if any(pat.search(text) for _, pat in _PUBLIC_SPACE_PATTERNS):
            out[key] = "[不公开·已按四条负空间脱敏]"
        else:
            out[key] = value
    return out


def _record_view(r: M.OwnershipRecord) -> dict:
    redacted = _redact({
        "work_title": r.work_title, "owner_ref": r.owner_ref,
        "expression_form": r.expression_form, "source_lineage": r.source_lineage,
        "scene": r.scene, "note": r.note,
        "evidence": getattr(r, "evidence", None),
        "certificate_no": getattr(r, "certificate_no", None),
        "rights_holder_full": getattr(r, "rights_holder_full", None),
    })
    return {
        "record_id": r.record_id, "status": r.status,
        "jurisdiction_branch": r.jurisdiction_branch,
        "jurisdiction_index": JURISDICTION_BRANCHES.get(r.jurisdiction_branch),
        "registration": {
            "state": getattr(r, "registration_state", None),
            "state_display": REG_STATE_DISPLAY.get(
                getattr(r, "registration_state", None), "未登记"),
            "third_party_effect": bool(getattr(r, "third_party_effect", False)),
            "as_of": getattr(r, "as_of", None),
            "evidence": redacted["evidence"],
            "certificate_no": redacted["certificate_no"],
        },
        "nca_ref": r.nca_ref, "data_provenance": r.data_provenance,
        "created_at": r.created_at, "updated_at": r.updated_at,
        **{k: v for k, v in redacted.items()
           if k in ("work_title", "owner_ref", "expression_form",
                    "source_lineage", "scene", "note",
                    "rights_holder_full")},
    }


@router.get("/rules")
def ownership_rules(request: Request):
    """权属登记口径（登记二分·入口·法域四支·四条不公开负空间）。"""
    _require_session_user(request)
    return _nca_watermark({
        "registry_split": {
            "ownership": "权属登记＝归谁（本面四操作：登记／变更／注销／查询）",
            "authorization": "合约备案＝协作配置中双方约定的权利义务（⛔ 非确权）"},
        "entry": "凡具表达形式者皆可登记",
        "lineage_required": "每件须载生成来源谱系（登记必填；与 P2 谱系账本口径互通）",
        "scene_optional": "场景非必须——⛔ 不得因无场景拒登记",
        "jurisdiction_branches": [
            {"key": k, **v} for k, v in JURISDICTION_BRANCHES.items()],
        "no_legal_judgement": "法域四支仅为索引分支：⛔ 不代作法律判定、⛔ 不就权利归属下结论",
        "out_of_scope": "转让／许可属权利处分，⛔ 一期不做（归 8b 后续）；"
                        "所有权转让属交易合约，可备案存档（⛔ 非确权）",
        "non_public_four": ["内部编号", "凭据密钥", "自然人敏感信息", "负空间词面"],
        "registration_states": [
            {"state": k, "display": v} for k, v in REG_STATE_DISPLAY.items()],
        "registration_rules": {
            "rg1": "任一登记记录 state ∈ 三态（值域封闭）",
            "rg2": "REG-INTERNAL ⟹ third_party_effect=false（不对抗第三人）",
            "rg3": "REG-NATIONAL ⟹ 必携 certificate_no（建设期不受理国家登记）",
            "rg4": "对外交易前置＝REG-NATIONAL",
            "rg5": "页面⛔简写「已登记」——REG-INTERNAL 显全称「内部登记（未接通国家登记）」",
            "as_of_evidence_required": "每态必带 as_of＋evidence",
            "no_rewrite": "内部登记记录不回改；国家登记后追加 REG-NATIONAL 记录并指向前件",
        },
        "authority": "《TDCA 注册登记制度》（V1.0-FROZEN）为唯一权威源——"
                     "本端只列名目与索引入口（/api/v1/regulations/index），"
                     "⛔ 不重写正文、⛔ 不复制另存",
        "simulated": True,
        "note": "期一内部真跑：「全网可查」仅为内部呈现；对外另须创始人明示"})


@router.get("/catalog")
def ownership_catalog(request: Request):
    """PUBLICFACE-001 A2（2026-12-07，L1SI244，唯一归因本令）：权属登记匿名目录面。

    登记件状态四字段（权属信息／授权信息／授权状态／获取方式）；「获取方式 ≠ 已获授权」显式标；
    未登记者视为不存在（空表 200）；命中四禁项（内部编号／凭据密钥／自然人敏感信息／负空间词面）
    之件整行不列（fail-closed）。本面⛔放开写面、⛔改旧登记数据；明细面 /query 仍须登录会话
    （身份验证面，本面⛔替代）；权属与授权两面⛔互为替代、字段⛔混用。

    VERIFYFACE-001 项2（L1SI250，2026-12-12）：目录过滤——record_id 精确过滤、
    state 登记态过滤；未知参数 400 明示（⛔ 静默返全量）；无参仍返全量（向后兼容）。

    OWNERNAME-001（L1SI257，2026-12-17，覆盖 RIGHTHOLDER-002 硬约束「匿名面 ⛔ 返回」）：
    目录每行**须返回 rights_holder_full**（创始人明示对外可查；暴露面仅此一字段，
    仍受四条不公开负空间 fail-closed 约束——该字段命中禁项整行不列）。
    """
    allowed = {"record_id", "state"}
    unknown = [k for k in request.query_params.keys() if k not in allowed]
    if unknown:
        raise HTTPException(
            400, f"目录过滤仅识别参数：record_id（精确）／state（登记态三值之一）；"
                 f"未知参数：{'、'.join(sorted(unknown))}（⛔ 静默忽略返全量）")
    f_rid = (request.query_params.get("record_id") or "").strip()
    f_state = (request.query_params.get("state") or "").strip()
    if f_state and f_state not in REG_STATES:
        raise HTTPException(
            400, f"state 值域封闭：{'／'.join(REG_STATES)}（fail-closed）")
    with get_session() as s:
        q = s.query(M.OwnershipRecord)
        if f_rid:
            q = q.filter(M.OwnershipRecord.record_id == f_rid)
        if f_state:
            q = q.filter(M.OwnershipRecord.registration_state == f_state)
        rows = q.order_by(M.OwnershipRecord.created_at.desc()).all()
    items = []
    dropped = 0
    for r in rows:
        fields = {
            "权属信息": r.work_title or "未提供",
            "授权信息": "本登记不载授权内容（授权登记另册）",
            "授权状态": r.status or "registered",
            "登记态": REG_STATE_DISPLAY.get(
                getattr(r, "registration_state", None), "未登记"),
            "获取方式": "公开登记状态可查 ≠ 已获授权（使用须另立授权登记）",
            "rights_holder_full": r.rights_holder_full,   # OWNERNAME-001：对外可查
        }
        if _public_space_hits(fields):   # fail-closed：命中禁项整行不列（⛔回显命中内容）
            dropped += 1
            continue
        items.append({"record_id": r.record_id, **fields})
    return _nca_watermark({
        "count": len(items),
        "items": items,
        "dropped_forbidden": dropped,
        "public_fields": ["权属信息", "授权信息", "授权状态", "登记态", "获取方式"],
        "reg_states": [{"state": k, "display": v} for k, v in REG_STATE_DISPLAY.items()],
        "simulated": True,
        "note": "匿名目录面：仅登记状态五字段；登记态显全称（RG-5：内部登记显"
                "「内部登记（未接通国家登记）」，⛔ 简写「已登记」）；权利人引用"
                "（owner_ref）不入匿名面（fail-closed 从简）；"
                "获取方式≠已获授权；未登记者视为不存在"})


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    work_title: str
    owner_ref: str
    source_lineage: str = ""     # 生成来源谱系（登记必填；空 → 400 fail-closed）
    expression_form: str = ""
    jurisdiction_branch: str = "unspecified"
    scene: str = ""              # ⛔ 非必须
    note: str = ""
    # MINPATH-001 登记三态（TDCA-STD-L1SI250-REGINTERNAL-001；每态必带 as_of＋evidence）
    registration_state: str = "REG-INTERNAL"   # RG-1 值域封闭（三态之一）
    third_party_effect: bool = False           # RG-2：REG-INTERNAL 必为 false
    as_of: str = ""            # 效力基准日（缺省＝登记日）
    evidence: str = ""         # 依据引用（必填；空 → 400 fail-closed）
    certificate_no: str = ""   # RG-3：REG-NATIONAL 必携（建设期不受理，见端内守卫）


@router.post("/register", status_code=201)
def ownership_register(req: RegisterIn, request: Request,
                      user: dict = Depends(require_write_privilege("login"))):
    """权属登记（入口＝凡具表达形式者皆可登记；场景非必须）。"""
    if req.jurisdiction_branch not in (*JURISDICTION_BRANCHES, "unspecified"):
        raise HTTPException(400, "jurisdiction_branch 须为 copyright/patent/data/"
                                 "trademark 之一；不预判法域可省略或取 unspecified")
    if not req.work_title.strip() or not req.owner_ref.strip():
        raise HTTPException(400, "work_title 与 owner_ref 为必填（权属登记）")
    if not req.source_lineage.strip():
        raise HTTPException(400, "登记须载生成来源谱系 source_lineage（⛔ 不得空缺）")
    # MINPATH-001 登记三态守卫（RG-1~RG-3；效力边界：建设期 ⛔ 国家登记）
    if req.registration_state not in REG_STATES:
        raise HTTPException(400, f"registration_state 须为 {'／'.join(REG_STATES)} 之一"
                                 "（RG-1 值域封闭）")
    if req.registration_state == "REG-INTERNAL" and req.third_party_effect:
        raise HTTPException(400, "RG-2：内部登记（REG-INTERNAL）third_party_effect 必为 "
                                 "false——内部登记不对抗第三人")
    if req.registration_state == "REG-NATIONAL":
        raise HTTPException(400, "建设期 ⛔ 受理国家登记（REG-NATIONAL）——国家登记机构"
                                 "为外部依赖；开通后同一路径追加并须携 certificate_no"
                                 "（RG-3）")
    if req.registration_state == "REG-NONE" and req.third_party_effect:
        raise HTTPException(400, "未登记（REG-NONE）不得声明对抗第三人效力")
    if not req.evidence.strip():
        raise HTTPException(400, "登记三态须带依据引用 evidence（⛔ 不得空缺）")
    as_of = req.as_of.strip() or _utc()[:10]
    try:
        note_norm, _rb, rb_anomaly = rb_parse(req.note)
    except ValueError as e:
        raise HTTPException(400, str(e))
    fields = {"work_title": req.work_title, "owner_ref": req.owner_ref,
              "expression_form": req.expression_form, "source_lineage": req.source_lineage,
              "scene": req.scene, "note": note_norm,
              "evidence": req.evidence, "certificate_no": req.certificate_no}
    hits = _public_space_hits(fields)
    if hits:
        raise HTTPException(400, f"PUBLIC_SPACE_VIOLATION: 命中四条不公开负空间之 "
                                 f"{'／'.join(hits)}——已 fail-closed 拦截（⛔ 内容不回显）")
    rid = f"OR-{uuid.uuid4().hex[:10]}"
    nca_ref = _nca_append("OWNERSHIP_REGISTER", user["username"],
                          artifact_path=f"ownership:{rid}")
    with get_sessionmaker().begin() as s:
        s.add(M.OwnershipRecord(
            record_id=rid, work_title=req.work_title.strip(),
            owner_ref=req.owner_ref.strip(),
            expression_form=req.expression_form.strip() or None,
            jurisdiction_branch=req.jurisdiction_branch,
            source_lineage=req.source_lineage.strip(),
            scene=req.scene.strip() or None, note=note_norm.strip() or None,
            status="registered", nca_ref=nca_ref,
            registration_state=req.registration_state,
            third_party_effect=bool(req.third_party_effect),
            as_of=as_of,
            evidence=req.evidence.strip(),
            certificate_no=req.certificate_no.strip() or None,
            created_at=_utc(), updated_at=_utc()))
    payload = {
        "record_id": rid, "status": "registered", "nca_ref": nca_ref,
        "registration": {
            "state": req.registration_state,
            "state_display": REG_STATE_DISPLAY[req.registration_state],
            "third_party_effect": bool(req.third_party_effect),
            "as_of": as_of,
            "evidence": req.evidence.strip(),
            "certificate_no": req.certificate_no.strip() or None,
        },
        "simulated": True,
        "scene_recorded": bool(req.scene.strip()),
        "note": "权属登记已入册（NCA 存证；登记态＝"
                f"{REG_STATE_DISPLAY[req.registration_state]}）；"
                "场景非必须——未载明不影响登记"}
    if rb_anomaly:
        payload["rb_anomaly"] = rb_anomaly
    return _nca_watermark(payload)


class AmendIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_id: str
    expression_form: str = ""
    jurisdiction_branch: str = ""
    scene: str = ""
    note: str = ""


@router.post("/amend")
def ownership_amend(req: AmendIn, request: Request,
                   user: dict = Depends(require_write_privilege("login"))):
    """权属变更（已注销者 409；变更须载明事项）。"""
    if req.jurisdiction_branch and req.jurisdiction_branch not in JURISDICTION_BRANCHES:
        raise HTTPException(400, "jurisdiction_branch 须为 copyright/patent/data/"
                                 "trademark 之一（变更不提供则保留原值）")
    if not any([req.expression_form.strip(), req.jurisdiction_branch.strip(),
                req.scene.strip(), req.note.strip()]):
        raise HTTPException(400, "变更须至少载明一项（expression_form／"
                                 "jurisdiction_branch／scene／note）")
    try:
        note_norm, _rb, rb_anomaly = rb_parse(req.note)
    except ValueError as e:
        raise HTTPException(400, str(e))
    hits = _public_space_hits({"expression_form": req.expression_form,
                               "scene": req.scene, "note": note_norm})
    if hits:
        raise HTTPException(400, f"PUBLIC_SPACE_VIOLATION: 命中四条不公开负空间之 "
                                 f"{'／'.join(hits)}——已 fail-closed 拦截（⛔ 内容不回显）")
    with get_session() as s:
        row = s.get(M.OwnershipRecord, req.record_id)
    if row is None:
        raise HTTPException(404, "record_id 不存在")
    if row.status == "cancelled":
        raise HTTPException(409, "该记录已注销——⛔ 不得变更（历史档案不回改）")
    nca_ref = _nca_append("OWNERSHIP_AMEND", user["username"],
                          artifact_path=f"ownership:{row.record_id}")
    with get_sessionmaker().begin() as s:
        r = s.get(M.OwnershipRecord, req.record_id)
        if req.expression_form.strip():
            r.expression_form = req.expression_form.strip()
        if req.jurisdiction_branch.strip():
            r.jurisdiction_branch = req.jurisdiction_branch.strip()
        if req.scene.strip():
            r.scene = req.scene.strip()
        if note_norm.strip():
            r.note = note_norm.strip()
        r.status = "amended"
        r.nca_ref = nca_ref
        r.updated_at = _utc()
    payload = {"record_id": row.record_id, "status": "amended",
               "nca_ref": nca_ref, "simulated": True,
               "note": "权属变更已登记（NCA 存证）"}
    if rb_anomaly:
        payload["rb_anomaly"] = rb_anomaly
    return _nca_watermark(payload)


class CancelIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_id: str
    note: str = ""


@router.post("/cancel")
def ownership_cancel(req: CancelIn, request: Request,
                    user: dict = Depends(require_write_privilege("login"))):
    """权属注销（协作终结留痕口径；已注销者 409）。"""
    hits = _public_space_hits({"note": req.note})
    if hits:
        raise HTTPException(400, f"PUBLIC_SPACE_VIOLATION: 命中四条不公开负空间之 "
                                 f"{'／'.join(hits)}——已 fail-closed 拦截（⛔ 内容不回显）")
    with get_session() as s:
        row = s.get(M.OwnershipRecord, req.record_id)
    if row is None:
        raise HTTPException(404, "record_id 不存在")
    if row.status == "cancelled":
        raise HTTPException(409, "该记录已注销——重复注销不受理（历史档案不回改）")
    nca_ref = _nca_append("OWNERSHIP_CANCEL", user["username"],
                          artifact_path=f"ownership:{row.record_id}")
    with get_sessionmaker().begin() as s:
        r = s.get(M.OwnershipRecord, req.record_id)
        r.status = "cancelled"
        r.note = ((r.note or "") + (" ｜ " if r.note else "")
                  + (req.note.strip() or "注销（无附言）"))
        r.nca_ref = nca_ref
        r.updated_at = _utc()
    return _nca_watermark({"record_id": row.record_id, "status": "cancelled",
                           "nca_ref": nca_ref, "simulated": True,
                           "note": "权属注销已登记（NCA 存证；记录留存为历史档案）"})


# RIGHTHOLDER-002（2026-12-13，L1SI251）：权利人全称补记——在册裁定取值（TDCA-AMEND-L1SI250-CREATION-001
# §二 权利人三类表；TDCA-HANDOFF-L1SI251-002 §四 P0-③）。值域封闭两全称：
# 创世节点类＋理论著作类 → 恒益场景（厦门）数字经济研究院；工具与运营类 → 思为函数智能科技有限公司。
# ⛔ 简写 ⛔ 自然人姓名；扩域须另案裁定。归类依据 source_lineage 之 _fam_of 族。
# OWNERALL-002（2026-12-17，L1SI257，本侧裁示）：本白名单为历史值域承接 NCA 历史链旧值
# （追加制留痕所必需）；「思为函数智能科技有限公司」一列系历史值域·非现行权利主张主体·
# ⛔ 用于现行 rights_holder_full 赋值（现行一律恒益，见 TDCA-RULING-L1SI257-OWNERALL-001）。
_HOLDERS_ALLOWLIST = (
    "恒益场景（厦门）数字经济研究院",
    "思为函数智能科技有限公司",
)


class HolderBackfillIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_id: str
    rights_holder_full: str


@router.post("/holder-backfill")
def ownership_holder_backfill(req: HolderBackfillIn, request: Request,
                              user: dict = Depends(require_write_privilege("login"))):
    """权利人全称补记（RIGHTHOLDER-002 甲案：只录不公开）。

    只准「空→有」或「旧值→新值且旧值入 NCA 链」；cancelled 记录 409 不受理；
    每次补记必写 NCA 链（action=OWNERSHIP_HOLDER_BACKFILL·
    artifact_path=ownership:{record_id}）；旧值经 handshake_id 列入链留痕。
    ⛔ 改 owner_ref（锁语义）⛔ 改历史字段原值（追加制）⛔ 匿名面返回该字段。
    """
    new = req.rights_holder_full.strip()
    if new not in _HOLDERS_ALLOWLIST:
        raise HTTPException(400, "rights_holder_full 须为在册两全称之一"
                                 "（⛔ 简写／⛔ 自然人姓名／⛔ 域外自定）")
    hits = _public_space_hits({"rights_holder_full": new})
    if hits:
        raise HTTPException(400, f"PUBLIC_SPACE_VIOLATION: 命中四条不公开负空间之 "
                                 f"{'／'.join(hits)}——已 fail-closed 拦截（⛔ 内容不回显）")
    with get_session() as s:
        row = s.get(M.OwnershipRecord, req.record_id)
    if row is None:
        raise HTTPException(404, "record_id 不存在")
    if row.status == "cancelled":
        raise HTTPException(409, "该记录已注销——⛔ 不得补记（历史档案不回改）")
    old = (row.rights_holder_full or "").strip() or None
    if old == new:
        return _nca_watermark({"record_id": row.record_id,
                               "rights_holder_full": new, "changed": False,
                               "simulated": True,
                               "note": "权利人全称已在册，幂等返回（未重复写链）"})
    # 旧值入链：_nca_append 无自由文本列，handshake_id（可空 Text）为本动作承载
    # prev_holder 留痕之唯一可用列；空→有分支无旧值，保持 NULL（⛔ 造值）。
    nca_ref = _nca_append(
        "OWNERSHIP_HOLDER_BACKFILL", user["username"],
        artifact_path=f"ownership:{row.record_id}",
        handshake_id=(f"prev_holder={old}" if old else None))
    with get_sessionmaker().begin() as s:
        r = s.get(M.OwnershipRecord, req.record_id)
        r.rights_holder_full = new
        r.updated_at = _utc()
    return _nca_watermark({"record_id": row.record_id,
                           "rights_holder_full": new, "changed": True,
                           "previous_present": bool(old),
                           "nca_ref": nca_ref, "simulated": True,
                           "note": ("权利人全称已补记（NCA 存证；旧值入链留痕）"
                                    if old else
                                    "权利人全称已补记（NCA 存证；空→有）")})


@router.get("/query")
def ownership_query(request: Request, status: str = "",
                    jurisdiction_branch: str = "", owner_ref: str = ""):
    """权属查询（内部呈现；输出经四条不公开负空间兜底脱敏）。"""
    _require_session_user(request)
    if status and status not in ("registered", "amended", "cancelled"):
        raise HTTPException(400, "status 过滤值非法")
    if jurisdiction_branch and jurisdiction_branch not in (*JURISDICTION_BRANCHES,
                                                           "unspecified"):
        raise HTTPException(400, "jurisdiction_branch 过滤值非法")
    with get_session() as s:
        q = s.query(M.OwnershipRecord).order_by(M.OwnershipRecord.created_at)
        if status:
            q = q.filter_by(status=status)
        if jurisdiction_branch:
            q = q.filter_by(jurisdiction_branch=jurisdiction_branch)
        if owner_ref:
            q = q.filter_by(owner_ref=owner_ref)
        rows = q.all()
    return _nca_watermark({
        "simulated": True, "count": len(rows),
        "records": [_record_view(r) for r in rows],
        "note": "权属查询（登记二分之权属侧；⛔ 不含授权侧 8b；"
                "输出已按四条不公开负空间兜底脱敏）"})


# ALPHA-ALL-001 B 组（2026-11-15）：权属确权历史只读呈现数据源。
# ⛔ 不改登记数据、⛔ 不新增字段：事件序列机取既有 nca_chain 留痕
# （登记／变更／注销三动作 artifact_path 恒为 ownership:{record_id}）。
_EVENT_LABEL = {"OWNERSHIP_REGISTER": "登记", "OWNERSHIP_AMEND": "变更",
                "OWNERSHIP_CANCEL": "注销"}


@router.get("/history/{record_id}")
def ownership_history(record_id: str, request: Request):
    """权属确权历史（只读）：单件 登记／变更／注销 事件时间轴＋四要件齐备度标记。

    数据源＝ownership_records 现状＋既有 nca_chain 机取；四要件（人／时／物／意）
    仅呈现齐备与否并附一句通俗说明，⛔ 不代法律判定。"""
    _require_session_user(request)
    with get_session() as s:
        row = s.get(M.OwnershipRecord, record_id)
    if row is None:
        raise HTTPException(404, "record_id 不存在")
    with get_session() as s:
        events = (s.query(M.NcaChain)
                  .filter(M.NcaChain.artifact_path == f"ownership:{record_id}")
                  .order_by(M.NcaChain.ts).all())
    timeline = [{"event": _EVENT_LABEL.get(e.action, e.action),
                 "actor": e.actor, "ts": e.ts, "nca_ref": e.nca_id}
                for e in events]
    four = [
        {"key": "人", "ready": bool((row.owner_ref or "").strip()),
         "note": ("已载明权利人" if (row.owner_ref or "").strip()
                  else "未载明权利人")},
        {"key": "时", "ready": bool((row.created_at or "").strip()),
         "note": ("已载明登记时间" if (row.created_at or "").strip()
                  else "未载明登记时间")},
        {"key": "物",
         "ready": bool((row.work_title or "").strip()
                       or (row.expression_form or "").strip()),
         "note": ("已载明登记对象" if ((row.work_title or "").strip()
                  or (row.expression_form or "").strip())
                  else "未载明登记对象")},
        {"key": "意", "ready": bool((row.source_lineage or "").strip()),
         "note": ("已载明生成来源谱系" if (row.source_lineage or "").strip()
                  else "未载明生成来源谱系")},
    ]
    return _nca_watermark({
        "simulated": True, "record_id": record_id, "status": row.status,
        "timeline": timeline, "four_requirements": four,
        "note": ("确权历史只读呈现（事件序列机取既有存证链；"
                 "四要件仅标齐备与否，⛔ 法律判定）")})


@router.get("/query/{record_id}")
def ownership_query_one(record_id: str, request: Request):
    """权属单条查询（内部呈现；输出兜底脱敏）。"""
    _require_session_user(request)
    with get_session() as s:
        row = s.get(M.OwnershipRecord, record_id)
    if row is None:
        raise HTTPException(404, "record_id 不存在")
    return _nca_watermark({"simulated": True, "record": _record_view(row)})
