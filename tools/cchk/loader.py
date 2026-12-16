# -*- coding: utf-8 -*-
"""CCHK fail-closed 规则加载器（四硬约束 L1–L4）。

承 TDCA-REG-L1SI246-CCHKPACK-PROMOTE-001（V1.0-FROZEN）与
TDCA-PLAN-L1SI246-CCHK-001 P1-1 验收：三类坏输入（✕ 级／无 fixture／
证据脱节）皆须在装载阶段拒绝，不得进入运行时。

四硬约束：
  L1 verification_level == unverified → 拒绝装载（✕ 不得作依据）
  L2 verification_level == mirror 时 on_fail 不得为 red（封顶黄）
  L3 谓词/触发/E-4 引用字段 ⊆ evidence.required（防证据脱节）
  L4 fixtures.pass 与 fixtures.fail 缺一拒绝（测试先行）
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from .schema import (
    FOURTEEN_RINGS,
    OFF_RING_TIMINGS,
    RULE_ID_RE,
    ElementClass,
    LawLayer,
    OnFail,
    Owner,
    SourceRef,
    Rule,
    VerificationLevel,
    iter_condition_fields,
)


class LoadError(Exception):
    """装载拒绝（fail-closed）：带规则 id 与违反约束号。"""

    def __init__(self, rule_id: str, constraint: str, reason: str):
        self.rule_id = rule_id
        self.constraint = constraint
        super().__init__(f"[{constraint}] {rule_id}: {reason}")


def _load_yaml(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 — 装载器对一切坏输入 fail-closed
        raise LoadError(str(path), "YAML", f"解析失败：{exc}") from exc
    if not isinstance(data, dict):
        raise LoadError(str(path), "YAML", "顶层必须是映射")
    return data


def _require(rule_id: str, data: dict, key: str, constraint: str = "SCHEMA") -> object:
    val = data.get(key)
    if val is None or (isinstance(val, str) and not val.strip()):
        raise LoadError(rule_id, constraint, f"必填字段缺失：{key}")
    return val


def _parse_rule(path: Path, data: dict, pack_dir: Path) -> Rule:
    rid = str(data.get("id") or path.stem)
    if not re.match(RULE_ID_RE, rid):
        raise LoadError(rid, "SCHEMA", f"规则号形态须 {RULE_ID_RE}")

    src = _require(rid, data, "source")
    source = SourceRef(
        doc=str(_require(rid, src, "doc", "SCHEMA.source")),
        registry=str(_require(rid, src, "registry", "SCHEMA.source")),
        clause=str(_require(rid, src, "clause", "SCHEMA.source")),
    )
    for err in source.validate():
        raise LoadError(rid, "SCHEMA.source", err)

    level = VerificationLevel(str(_require(rid, data, "verification_level")))

    # L1：✕ 级拒装
    if level == VerificationLevel.UNVERIFIED:
        raise LoadError(rid, "L1", "verification_level=unverified（✕ 不得作依据，拒绝装载）")

    on_fail = OnFail(str(_require(rid, data, "on_fail")))
    # L2：mirror 封顶黄
    if level == VerificationLevel.MIRROR and on_fail == OnFail.RED:
        raise LoadError(rid, "L2", "mirror 级来源 on_fail 不得为 red（G-3 封顶黄）")

    applies_to = [str(x) for x in _require(rid, data, "applies_to")]
    for ring in applies_to:
        if ring not in FOURTEEN_RINGS and ring not in OFF_RING_TIMINGS:
            raise LoadError(rid, "SCHEMA.applies_to", f"非法环值：{ring}")

    trigger = _require(rid, data, "trigger")
    predicate = _require(rid, data, "predicate")
    evidence = _require(rid, data, "evidence")
    required = [str(x) for x in _require(rid, evidence, "required", "SCHEMA.evidence")]

    # L3：判定逻辑与证据不脱节
    refs = iter_condition_fields(trigger) + iter_condition_fields(predicate)
    e4 = data.get("e4")
    if e4:
        refs += iter_condition_fields(e4.get("check", {}))
    missing = sorted({f for f in refs if f not in required})
    if missing:
        raise LoadError(rid, "L3", f"谓词引用字段不在 evidence.required：{missing}（证据脱节）")

    # E-4：涉要素集规则（element_class=agent/func/scene）必配负空间款检查
    element_class = ElementClass(str(_require(rid, data, "element_class")))
    if element_class != ElementClass.NONE and not e4:
        raise LoadError(rid, "E-4", "涉要素集规则必配 e4 负空间款检查（要素闭合必要项）")
    if e4:
        e4_on = e4.get("on_missing")
        if e4_on != "yellow":
            raise LoadError(rid, "E-4", "e4.on_missing 必须为 yellow（要素不闭合⛔判绿）")

    # L4：正反 fixture 缺一拒绝
    fixtures = dict(_require(rid, data, "fixtures"))
    for side in ("pass", "fail"):
        rel = fixtures.get(side)
        if not rel:
            raise LoadError(rid, "L4", f"缺 fixtures.{side}（测试先行：正反例缺一拒装）")
        fpath = (pack_dir / rel).resolve()
        if not fpath.is_file():
            raise LoadError(rid, "L4", f"fixtures.{side} 文件不存在：{rel}")
        fx = _load_yaml(fpath)
        if "expected" not in fx:
            raise LoadError(rid, "L4", f"fixture {rel} 缺 expected（期望五态）")
        if side == "pass" and fx["expected"] != "green":
            raise LoadError(rid, "L4", f"pass fixture 期望须为 green，实得 {fx['expected']}")

    # CCHKV10-INGEST-001（L1SI257，依 TDCA-STD-CCHK-001 V1.0-FROZEN 第六条·十三字段）：
    # actor 与 effective_date 两元数据并入（键名照在册机读骨架·⛔ effective_from 一词两形 R-04）。
    actor = data.get("actor")
    if actor is not None:
        actor = [str(x) for x in actor]
    eff = data.get("effective_date")
    if eff is not None:
        eff = str(eff)
        if eff != "not-yet" and not re.match(r"^\d{4}-\d{2}-\d{2}$", eff):
            raise LoadError(rid, "SCHEMA.effective_date",
                            "effective_date 须 YYYY-MM-DD 或 not-yet（照 V1.0 第六条；⛔ effective_from 一词两形）")

    return Rule(
        id=rid,
        title=str(_require(rid, data, "title")),
        revision=int(data.get("revision", 1)),
        source=source,
        law=str(_require(rid, data, "law")),
        article=str(_require(rid, data, "article")),
        law_version=str(_require(rid, data, "law_version")),
        verification_level=level,
        applies_to=applies_to,
        trigger=trigger,
        predicate=predicate,
        evidence_required=required,
        evidence_digest_required=bool(evidence.get("digest_required", False)),
        on_fail=on_fail,
        owner=Owner(str(_require(rid, data, "owner"))),
        element_class=element_class,
        law_layer=LawLayer(str(_require(rid, data, "law_layer"))),
        fixtures=fixtures,
        adjudication=dict(_require(rid, data, "adjudication")),
        e4=e4,
        actor=actor,
        effective_date=eff,
        raw=data,
    )


def load_rule(path: Path, pack_dir: Path | None = None) -> Rule:
    path = Path(path)
    return _parse_rule(path, _load_yaml(path), Path(pack_dir) if pack_dir else path.parent)


def load_pack(pack_yaml: Path) -> tuple[dict, list[Rule]]:
    """装载整个规则包：pack.yaml 元数据＋全部规则。任一规则被拒即整包拒装。"""
    pack_yaml = Path(pack_yaml)
    meta = _load_yaml(pack_yaml)
    pack_dir = pack_yaml.parent
    rules = [load_rule(pack_dir / f"{rid}.yaml", pack_dir) for rid in meta.get("rules", [])]
    return meta, rules
