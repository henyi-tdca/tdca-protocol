# -*- coding: utf-8 -*-
"""CCHK 五态报告（两栏并置·覆盖诚实）与 NCA 写入。

承 TDCA-PLAN-L1SI246-CCHK-001 衔接五条：报告系一等存证，走 NCA 链，
四字段照站点既有约定（data_nature／permission／nca_watermark／schema_version），
⛔ 造新格式。候选包期间只出内部试跑读数（签批落地件三条限之③）。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .evaluator import Evaluation
from .schema import FOURTEEN_RINGS

SCHEMA_VERSION = "cchk-report/0.3"
WATERMARK = "TDCA-CCHK"


def build_release_record(adjudicator: str, at: str, reason: str,
                         evidence_digest: str) -> dict:
    """黄区放行留痕（第十八条填实三款·CCHKV10-INGEST-001）：

    一次裁定＋留痕（不设多级）；四要素＝裁定人 · 时点 · 理由 · 证据摘要哈希；
    最低主体级别＝一级裁定即可（有权者一人签·⛔一律创始人）。
    四要素缺一即拒（fail-closed）；返回件带 release_sha256 进 NCA 链由调用侧落。
    """
    missing = [n for n, v in (("裁定人", adjudicator), ("时点", at),
                              ("理由", reason), ("证据摘要哈希", evidence_digest)) if not v]
    if missing:
        raise ValueError(f"黄区放行留痕四要素缺一：{missing}（第十八条第二款·fail-closed 拒绝）")
    rec = {
        "data_nature": "yellow_zone_release",
        "permission": "internal",
        "nca_watermark": WATERMARK,
        "schema_version": SCHEMA_VERSION,
        "release": {
            "adjudicator": adjudicator,   # 四要素其一：裁定人
            "at": at,                     # 四要素其二：时点
            "reason": reason,             # 四要素其三：理由
            "evidence_digest": evidence_digest,  # 四要素其四：证据摘要哈希
            "procedure": "一次裁定＋留痕（不设多级）·一级裁定即可（⛔一律创始人）",
            "basis": "TDCA-AMEND-L1SI257-CCHKV10-D1D5-001 第十八条（V1.0-FROZEN 追加制）",
        },
        "not_exemption": "黄区放行不是豁免（第十二条）；红区无豁免",
    }
    canonical = json.dumps(rec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    rec["release_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return rec


def build_report(pack_meta: dict, pack_digest: str | None,
                 evaluations: list[Evaluation],
                 observations: list[dict] | None = None,
                 trigger_point: str | None = None) -> dict:
    """组装报告。覆盖诚实：covered/total 与 uncovered 清单为强制字段。

    字段名照 TDCA-HANDOFF-EXEC-L1SI246-CCHKPR2-001 交办令 A-2：
    rule_pack_version／evidence_digest／report_sha256。
    两栏并置：每条结果带 institution_state 空栏（制度三态归智库侧裁定栏，
    本侧⛔填写，留空不混写）。
    CCHKV10-INGEST-001（L1SI257）：observations＝「未生效条文」观测项
    （V1.0 第七条（三）：可读可列可报·⛔出红⛔出绿）；trigger_point＝触发点
    （第二十四条两处皆挂之实挂点留痕）。
    """
    # 覆盖诚实：只计本次实际求值且非 not_applicable 的规则所及之环
    from .schema import CheckState as _CS

    covered_rings = sorted({
        ring for ev in evaluations
        if ev.state != _CS.NOT_APPLICABLE
        for ring in ev.rule.applies_to if ring in FOURTEEN_RINGS
    }, key=FOURTEEN_RINGS.index)
    uncovered_rings = [r for r in FOURTEEN_RINGS if r not in covered_rings]
    results = []
    for ev in evaluations:
        row = ev.as_dict()
        row["institution_state"] = None  # 制度三态裁定栏：留空，智库侧填，⛔混写
        results.append(row)
    payload = {
        "pack": pack_meta.get("pack"),
        "rule_pack_version": pack_meta.get("version"),
        "pack_status": pack_meta.get("status"),
        "evidence_digest": pack_digest,
        "rules_evaluated": len(results),
        "results": results,
        "covered_rings": covered_rings,
        "uncovered_rings": uncovered_rings,
        "uncovered": len(uncovered_rings),
        "coverage": f"{len(covered_rings)}/{len(FOURTEEN_RINGS)}",
        "disclaimer": (
            "本检查不构成法律意见；绿不排除个案违法。检查五态与制度三态两栏并置："
            "本报告右栏为检查五态，制度三态（proved/refuted/conditional）归智库侧裁定栏，⛔ 混写。"
        ),
        "schema_version": SCHEMA_VERSION,
    }
    if observations:
        payload["observations"] = observations  # 未生效条文观测项（可读可列可报·⛔出红⛔出绿）
    if trigger_point:
        payload["trigger_point"] = trigger_point  # 第二十四条：两处皆挂之实挂点
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    payload["report_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def save_report(report: dict, out_path: Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def write_nca(report: dict, nca_dir: Path, seq: str = "0001") -> Path:
    """NCA 写入：候选期内标内部试跑读数，四字段照站点约定。"""
    nca_dir = Path(nca_dir)
    nca_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "data_nature": "internal_trial_reading",  # 候选包：内部试跑读数，⛔ 正式报告（冻版后方可改 adjudicated）
        "permission": "internal",
        "nca_watermark": WATERMARK,
        "schema_version": SCHEMA_VERSION,
        "report_sha256": report["report_sha256"],
        "report": report,
    }
    path = nca_dir / f"TDCA-NCA-cchk-{seq}-{report['report_sha256'][:12]}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
