# -*- coding: utf-8 -*-
"""CCHK 规则 schema（八栏）——唯一合法规则形态。

承 TDCA-EXEC-L1SI246-CCHKSEM-001 规则语义草案 V0.2（八栏）：
  栏1 规则号（id）            栏5 失败级（on_fail）
  栏2 来源条文（source 三段）   栏6 适用环（applies_to）
  栏3 谓词（trigger/predicate） 栏7 归属（owner）
  栏4 正反样例（fixtures）      栏8 要素类＋法源层（element_class/law_layer）

加载器四硬约束（fail-closed，见 loader.py）：
  L1 unverified → 拒绝装载；L2 mirror 时 on_fail 不得为 red；
  L3 谓词引用字段 ⊆ evidence.required；L4 fixtures.pass/fail 缺一拒绝。
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field


class VerificationLevel(str, enum.Enum):
    VERIFIED = "verified"
    MIRROR = "mirror"
    UNVERIFIED = "unverified"


class CheckState(str, enum.Enum):
    """检查五态（G-4 右栏；制度三态归智库侧裁定栏，⛔ 混写）。"""

    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"
    UNCOVERED = "uncovered"
    NOT_APPLICABLE = "not_applicable"


class OnFail(str, enum.Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"
    OBSERVE = "observe"  # 观察级：记录不入闸


class Owner(str, enum.Enum):
    MACHINE = "machine"
    HUMAN = "human"


class ElementClass(str, enum.Enum):
    AGENT = "agent"  # 智能体六要素（条例第 8 条）
    FUNC = "func"  # 函数七要素
    SCENE = "scene"  # 场景六要素
    NONE = "none"  # 非要素款


class LawLayer(str, enum.Enum):
    META = "meta"  # 元函数层：是什么、归谁、能否作标的
    INTERP = "interp"  # 解释项层：构成、品质、披露
    NEGSPACE = "negspace"  # 负空间解释项层：底线红线


# 十四环枚举（运行视角；六环节仅审计归类，不作为流转依据）
FOURTEEN_RINGS = (
    "授权配置", "结算计税", "注册缔约", "发现", "相遇", "握手", "签约",
    "交付", "验收", "履约准备", "履约", "结算分配", "信用及遗产管理", "争议裁决",
)

# 非运行时检查时机（SELF 四条照册标 uncovered，不充通过）
OFF_RING_TIMINGS = ("制度发布前", "装载时")

# CCHKV10-INGEST-001（L1SI257，依 TDCA-AMEND-L1SI257-CCHKV10-D1D5-001 新增第二十四条）：
# 检查器触发点两处皆挂（静态两处·⛔以「按需编译」为由跳过发起前检查）；L2 动态按需。
TRIGGER_POINTS = ("制度件/工程件发布前", "协作发起前")

RULE_ID_RE = r"^CCHK-(MOU|SELF|NS|CON|DID)-\d{3}$"


@dataclass
class SourceRef:
    """栏2 来源条文：三段齐（件号＋所在册＋条款位）。"""

    doc: str  # 件号
    registry: str  # 所在册（册位/仓内路径）
    clause: str  # 条款位

    def validate(self) -> list[str]:
        errs = []
        for name, val in (("doc", self.doc), ("registry", self.registry), ("clause", self.clause)):
            if not val or not str(val).strip():
                errs.append(f"source.{name} 缺失（来源条文须三段齐：件号＋所在册＋条款位）")
        return errs


@dataclass
class Rule:
    """一条 CCHK 规则（八栏的机读形态）。"""

    id: str
    title: str
    revision: int
    source: SourceRef
    law: str
    article: str
    law_version: str
    verification_level: VerificationLevel
    applies_to: list  # 十四环值，或非运行时时机（OFF_RING_TIMINGS）
    trigger: dict  # 触发条件（结构化判式）
    predicate: dict  # 判定逻辑（结构化判式；五态输出）
    evidence_required: list
    evidence_digest_required: bool
    on_fail: OnFail
    owner: Owner
    element_class: ElementClass
    law_layer: LawLayer
    fixtures: dict  # pass/fail（E-4 规则另有 e4_fail）
    adjudication: dict
    e4: dict | None = None  # E-4 要素闭合子判式（涉要素集规则必配）
    # CCHKV10-INGEST-001（L1SI257，2026-12-17）：V1.0-FROZEN 十三字段并入之两元数据——
    # actor（义务主体）与 effective_date（生效日期·YYYY-MM-DD 或 not-yet；⛔ effective_from 一词两形 R-04）。
    # 未生效规则之判定处置（可读可列可报·⛔出红⛔出绿）在 cli/report 层（观测项），不在五态内造第六态。
    actor: list | None = None
    effective_date: str | None = None
    raw: dict = field(default_factory=dict)

    def five_state_output(self) -> list[CheckState]:
        """谓词输出之五态集合（green/yellow/red/not_applicable；uncovered 系无规则环）。"""
        states = {CheckState.GREEN, CheckState.NOT_APPLICABLE}
        states.add(CheckState.RED if self.on_fail == OnFail.RED else CheckState.YELLOW)
        if self.e4:
            states.add(CheckState.YELLOW)  # E-4 要素不闭合分支恒为 yellow
        return sorted(states, key=lambda s: s.value)


def iter_condition_fields(node) -> list[str]:
    """从结构化判式（trigger/predicate/e4.check）中抽取全部字段引用（L3 用）。

    支持形态：
      {"present": <field>}                 存在性
      {"field": <f>, "op": <op>}           比较（value 为字面量）
      {"field": <f>, "op": "in", "value": [...]}
      {"not_citing_as_current": [...]}     废止法名检查（引用 evidence 中文本字段）
      {"same": [f1, f2]}                    跨字段同值（PR-3：版本现行／行数同源）
      {"cross_doc_consistent": [f...]}     跨文档同一事实一致性（SELF-003）
      {"no_level": <level>}                包级检查（不引用个案字段）
      {"all": [...]} / {"any": [...]}      布尔组合
    """
    fields: list[str] = []

    def walk(n):
        if isinstance(n, dict):
            if "present" in n:
                fields.append(str(n["present"]))
            if "field" in n:
                fields.append(str(n["field"]))
            if "not_citing_as_current" in n:
                fields.append(str(n.get("text_field", "document_text")))
            if "no_level" in n:
                pass  # 包级检查，不引用个案字段
            if "same" in n:
                fields.extend(str(x) for x in n["same"])
            if "cross_doc_consistent" in n:
                fields.extend(str(x) for x in n["cross_doc_consistent"])
            for key in ("all", "any"):
                if key in n:
                    walk(n[key])
        elif isinstance(n, list):
            for item in n:
                walk(item)

    walk(node)
    return fields


def condition_references_text_only(node) -> bool:
    """判式是否只引用纯文本字段（特殊算子）。"""
    return isinstance(node, dict) and "not_citing_as_current" in node
