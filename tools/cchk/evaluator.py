# -*- coding: utf-8 -*-
"""CCHK 谓词求值器（确定性：无网络、无时钟、无随机）。

PR-2 验收硬门槛（TDCA-WITNESS-L1SI246-CCHKPR1-R-001 附条 2）：
同案两次 report_sha256 相同——本模块不取系统时间，全部结论
只依赖（规则包, 案件输入）两参。
"""
from __future__ import annotations

from .schema import CheckState, Rule


class Evaluation:
    def __init__(self, rule: Rule, state: CheckState, note: str = ""):
        self.rule = rule
        self.state = state
        self.note = note

    def as_dict(self) -> dict:
        return {
            "rule": self.rule.id,
            "title": self.rule.title,
            "state": self.state.value,
            "note": self.note,
            "on_fail": self.rule.on_fail.value,
            "owner": self.rule.owner.value,
            "element_class": self.rule.element_class.value,
            "law_layer": self.rule.law_layer.value,
        }


def _eval_condition(node, inputs: dict, levels: dict | None) -> bool:
    """结构化判式求值。只支持 schema.iter_condition_fields 所列形态。"""
    if isinstance(node, dict):
        if "present" in node:
            v = inputs.get(str(node["present"]))
            return v is not None and v != ""
        if "field" in node:
            f, op = str(node["field"]), str(node["op"])
            v = inputs.get(f)
            target = node.get("value")
            if v is None:
                return False
            if op == "<=":
                return v <= target
            if op == ">=":
                return v >= target
            if op == "<":
                return v < target
            if op == ">":
                return v > target
            if op == "==":
                return v == target
            if op == "!=":
                return v != target
            if op == "contains":
                return isinstance(v, (list, tuple, set)) and target in v
            if op == "in":
                return v in target
            raise ValueError(f"未知算子：{op}")
        if "not_citing_as_current" in node:
            return not _cites_repealed_as_current(
                str(inputs.get("document_text", "")), list(node["not_citing_as_current"])
            )
        if "no_level" in node:
            banned = str(node["no_level"])
            return all(str(lv) != banned for lv in (levels or {}).values())
        if "same" in node:
            f1, f2 = [str(x) for x in node["same"]]
            v1, v2 = inputs.get(f1), inputs.get(f2)
            return v1 is not None and v1 != "" and v1 == v2
        if "cross_doc_consistent" in node:
            texts = {str(f): str(inputs.get(str(f)) or "")
                     for f in node["cross_doc_consistent"]}
            state, _ = check_cross_document_consistency(texts)
            return state == CheckState.GREEN
        if "all" in node:
            return all(_eval_condition(c, inputs, levels) for c in node["all"])
        if "any" in node:
            return any(_eval_condition(c, inputs, levels) for c in node["any"])
        raise ValueError(f"未知判式形态：{list(node)}")
    raise ValueError(f"判式必须是映射：{node!r}")


def _cites_repealed_as_current(text: str, repealed: list[str]) -> bool:
    """废止法名作为现行依据之引用（历史叙述豁免：同句含「废止」上下文不命中）。"""
    for name in repealed:
        start = 0
        while True:
            i = text.find(name, start)
            if i < 0:
                break
            window = text[max(0, i - 24): i + len(name) + 24]
            if "废止" not in window and "原《" not in window:
                return True
            start = i + len(name)
    return False


def evaluate_rule(rule: Rule, inputs: dict, levels: dict | None = None) -> Evaluation:
    """单规则五态求值。trigger 不满足 → not_applicable；谓词过 → green；
    谓词不过 → red（on_fail=red）或 yellow；E-4：要素齐而无负空间款 → yellow（要素不闭合）。"""
    if not _eval_condition(rule.trigger, inputs, levels):
        return Evaluation(rule, CheckState.NOT_APPLICABLE, "触发条件不满足")

    # 跨文档一致性：矛盾时 yellow＋逐键列示（SELF-003 语义，V0.2 八栏）
    if isinstance(rule.predicate, dict) and "cross_doc_consistent" in rule.predicate:
        fields = [str(f) for f in rule.predicate["cross_doc_consistent"]]
        texts = {f: str(inputs.get(f) or "") for f in fields}
        state, note = check_cross_document_consistency(texts)
        if state == CheckState.GREEN:
            return Evaluation(rule, CheckState.GREEN, note)
        if rule.on_fail.value == "red":
            return Evaluation(rule, CheckState.RED, note)
        return Evaluation(rule, CheckState.YELLOW, note)

    ok = _eval_condition(rule.predicate, inputs, levels)
    if ok:
        if rule.e4 and not _eval_condition(rule.e4["check"], inputs, levels):
            return Evaluation(rule, CheckState.YELLOW, "要素不闭合：六要素齐而无禁止/限制款（E-4）")
        return Evaluation(rule, CheckState.GREEN, "要件齐备")
    if rule.on_fail.value == "red":
        return Evaluation(rule, CheckState.RED, "红线命中")
    return Evaluation(rule, CheckState.YELLOW, "要件存疑，须裁定")


def evaluate_case(rules: list[Rule], case_inputs: dict, levels: dict | None = None) -> list[Evaluation]:
    return [evaluate_rule(r, case_inputs, levels) for r in rules]


# ---- CCHKV10-INGEST-001（L1SI257）：未生效条文处置（V1.0 第七条（三）·追加制不落五态第六态） ----

def partition_not_yet_effective(rules: list[Rule], as_of: str | None) -> tuple[list[Rule], list[Rule]]:
    """按生效日切分规则集（fail-closed 第三款）。

    未到 effective_date 之规则：**可读可列可报 · ⛔出红 ⛔出绿**，记「未生效条文」观测项——
    故不进 evaluate_case（不出五态判定），由报告层单列观测。
    包内任一带真实生效日（⛔ not-yet 占位）之规则而 as_of 缺 ⟹ 抛错拒跑
    （确定性原则：结论只依赖（规则包, 案件输入），as_of 必为案件输入之一）。
    """
    dated = [r for r in rules if r.effective_date not in (None, "not-yet")]
    if dated and not as_of:
        raise ValueError(
            "fail-closed（V1.0 第七条（三））：包内规则带 effective_date"
            f"（{[r.id for r in dated]}）而案件输入缺 as_of，拒跑")
    if not as_of:
        return list(rules), []
    active, not_yet = [], []
    for r in rules:
        if r.effective_date not in (None, "not-yet") and r.effective_date > as_of:
            not_yet.append(r)
        else:
            active.append(r)
    return active, not_yet


# ---- SELF-003 跨文档一致性（真实缺陷回归用，承 TDCA-ASSESS-L1SI246-CCHKSEM-R-001） ----

# 事实键之取值抽取：同一键多取值并存 ⟹ 不一致（yellow）。
_CLAIM_PATTERNS = {
    "sorry_count": [
        r"sorry\D{0,20}?(\d+)\s*处",
        r"sorry\s*[=＝]\s*(\d+)",
    ],
    "machine_verified": [
        r"本机已机验",
        r"\[proof:\s*pending\]",
    ],
}


def extract_claims(text: str, key: str) -> set[str]:
    import re as _re

    values: set[str] = set()
    for pat in _CLAIM_PATTERNS.get(key, []):
        for m in _re.finditer(pat, text):
            values.add(m.group(1) if m.groups() else m.group(0))
    return values


def check_cross_document_consistency(doc_texts: dict[str, str]) -> tuple[CheckState, str]:
    """跨文档同一事实一致性（SELF-003 语义）。矛盾 → yellow＋逐键列示。"""
    findings = []
    for key in _CLAIM_PATTERNS:
        merged: dict[str, set[str]] = {}
        for doc, text in doc_texts.items():
            for v in extract_claims(text, key):
                merged.setdefault(v, set()).add(doc)
        if len(merged) > 1:
            findings.append(f"{key}: " + " ｜ ".join(f"「{v}」见 {sorted(d)}" for v, d in sorted(merged.items())))
    if findings:
        return CheckState.YELLOW, "；".join(findings)
    return CheckState.GREEN, "同一事实各文档取值一致"
