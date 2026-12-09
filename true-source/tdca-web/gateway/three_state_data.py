# -*- coding: utf-8 -*-
"""B1-001 三态可读面 · 单一事实源（页与接口同源：前端只读本模块之 API 输出）。

来源纪律（照 TDCA-HANDOFF-EXEC-L1SI228-B1-001 §二/§四）：
- 负空间十五格：条款级清单（⛔ 词面级禁项清单属「不公开四条」边界，本模块不载词面）；
  ⭐ NEGTABLE-001（承 TDCA-HANDOFF-EXEC-L1SI247-REPLY-001 六项裁定）：自 2026-12-10 起
  负空间改读专表 protocols/negspace/neg-table.yaml（条款级单一事实源），本模块只作映射层
  （grid.cells → cells／human_judged 直读）；信封字段（version/purpose/wording_note/
  categories/operators）静态逐字不变；旧常量归档 gateway/archive/negative_space_legacy_v1.py（⛔删）。
- 沙盒四维：可行域两源（负空间清单引用＋场景允许域）＋功能/安全/性能/合规分项，无解如实标；
- 正空间认读：生效制度件选编（与 doc-map-rules.yaml 一致性由 tests/test_three_state_faces.py 把守）；
- 人读字段零内部编号（⛔ GSEQ/NCA-/块号/FC 号）；件号仅入 basis_ref 凭证字段。
"""
from __future__ import annotations

from pathlib import Path

import yaml

# 专表路径解析：仓根 protocols/（本地/CI：gateway → tdca-web → true-source → 仓根）
# 部署面若仅挂 gateway 目录，须以 cwd 或同目录副本兜底（部署另令裁，⛔ 本模块隐式复制专表）。
_NEG_TABLE_CANDIDATES = (
    Path(__file__).resolve().parents[3] / "protocols" / "negspace" / "neg-table.yaml",
    Path(__file__).resolve().parent / "neg-table.yaml",
    Path("protocols/negspace/neg-table.yaml"),
)


def _load_neg_table() -> dict:
    """读负空间专表（键名以报数器 tools/cchk/neg_report.py 为准；⛔ 改报数器）。"""
    for cand in _NEG_TABLE_CANDIDATES:
        if cand.is_file():
            raw = yaml.safe_load(cand.read_text(encoding="utf-8")) or {}
            return raw.get("neg_table", raw)
    raise FileNotFoundError(
        "neg-table.yaml 未找到（NEGTABLE-001）：" + " / ".join(str(c) for c in _NEG_TABLE_CANDIDATES))


def _map_cells(table: dict, rows_by_id: dict) -> list:
    """grid.cells → 接口 cells（逐字段点名，承 REPLY-001 §三 B；字段名/序 ⛔ 改）。"""
    out = []
    for c in table["grid"]["cells"]:
        cell = {"category": c["category"], "operator": c["operator"]}
        if c["status"] == "has_clauses":
            cell["status"] = "has_clauses"
            cell["clauses"] = [_clause_from_row(rows_by_id[rid]) for rid in c["clauses"]]
        elif c["status"] == "empty_registered":
            cell["status"] = "no_clauses"
            cell["clauses"] = []
            cell["note"] = c["reason"]
            parts = str(c["basis"]).split("｜")
            if len(parts) != 3:  # REPLY-001 追加条①：段数非 3 即停（防静默错拆）
                raise ValueError(f"空格 basis 段数≠3（{c['category']}{c['operator']}）：{c['basis']!r}")
            cell["note_basis_doc"], cell["note_basis_ref"], cell["note_basis_volume"] = parts
        else:
            raise ValueError(f"未知格状态：{c['status']!r}")
        out.append(cell)
    return out


def _clause_from_row(row: dict) -> dict:
    """rows 行展开为接口 clause 对象（8 键为基线，REPLY-001 §二项1：⛔ 少键、⛔ 改键序）。"""
    return {k: row[k] for k in (
        "text", "basis_doc", "basis_ref", "basis_volume",
        "basis_sha256_16", "basis_commit", "anchor", "strength")}


def _build_negative_space() -> dict:
    """专表 → 接口 NEGATIVE_SPACE（信封静态 + cells 映射 + human_judged 直读逐字照录）。"""
    table = _load_neg_table()
    rows_by_id = {r["row_id"]: r for r in table["rows"]}
    return {
        "version": "B1-1-V1.0-20261124",
        "purpose": "负空间清单式呈现：五类 × 三操作符（禁止 ⊗／限制 ⊘／观察 ⊙）逐格到款。本清单列制度条款级判据，不列具体禁项词面。",
        "wording_note": "具体禁项的词面属不公开面，公开页不列、不转载；判定以制度内机器可读负空间为准（承站上 /negativespace 页红线口径）。",
        "categories": ["法律", "公序良俗", "情绪", "信仰", "技术"],
        "operators": [
            {"symbol": "⊗", "name": "禁止", "desc": "命中即拒（fail-closed），无任何绕过通道。"},
            {"symbol": "⊘", "name": "限制", "desc": "附条件放行；条件缺失即 hold，补齐后方可继续。"},
            {"symbol": "⊙", "name": "观察", "desc": "不拦但计量留痕；达阈升级人判或年度复核。"},
        ],
        "cells": _map_cells(table, rows_by_id),
        "human_judged": table["human_judged"],
    }


try:
    NEGATIVE_SPACE = _build_negative_space()
except Exception:
    NEGATIVE_SPACE = None  # fail-closed：three_state_ops 之 _unavailable 语义

SANDBOX = {
    "version": "B1-2-V1.0-20261124",
    "purpose": "沙盒可行域与四维分项（功能／安全／性能／合规）——探索怎么做的边界与读数。",
    "feasible_domain": {
        "source_one": {"name": "负空间清单引用", "detail": "可行域上界＝本接口负空间清单十五格（/api/v1/three-state/negative-space）；触格即拒或限制，无绕过。"},
        "source_two": {"name": "场景允许域", "detail": "SEA 五要件（/api/v1/sandbox/sea-status 匿名实测）＋场景线（嵌套二层三层、资产沉淀四基准）＋入盒申请（/api/v1/sandbox/apply，须证书）。"},
        "gate": {"name": "出盒门槛", "detail": "激活系数大于 1.2（制度占位，采值待实例——如实标注，⛔ 写死场景映射）。"},
    },
    "dimensions": [
        {"key": "functional", "name": "功能", "reads": [
            "入盒申请：场景标识、预算、负空间边界三参（fail-closed 管道，未过即拒）",
            "SEA 五要件状态匿名可查（空表回退演示态，如实标注）",
            "嵌套场景：二层三层模型（统摄单向、越级即元函数、冲突外层优先）",
            "资产沉淀：四基准对照（独立干沉淀为零、协作效用、跨场景增量）",
            "市场管理挂出之演练例外（仅沙盒演练，例外不旁路闸门）",
        ], "evidence": [
            {"type": "件哈希", "label": "嵌套场景模型沙盒记录", "sha256_16": "D2E737109CB19DDF", "ref": "TDCA-SANDBOX-L1SI214-NESTED-001", "volume": "sandbox", "commit": "fefd7722", "note": "14 断言通过"},
            {"type": "存证号", "label": "MCP 桥匿名写落证（熔断整改首证）", "sha256_16": None, "ref": "NCA-MCP-20261104-021", "volume": "records", "commit": "fefd7722", "note": "三态接入令 §一 在册引用"},
        ], "unsolved": ""},
        {"key": "security", "name": "安全", "reads": [
            "写先落沙盒分卷，与正空间面分卷（物理卷或逻辑前缀，限流参数可配）",
            "熔断回退：越界拒本次＋状态降级＋落熔断存证＋限期重整；触法律负空间即封禁",
            "行为全量计量留痕（调用计数与信用台账）",
            "出盒须过验证周期并留人类签位（正空间段人类签署一律 Not-Required，保留熔断位）",
            "转正前置：效用保金有效额闸（配置缺失即关闭，fail-closed）",
        ], "evidence": [
            {"type": "件哈希", "label": "资产沉淀增益沙盒记录", "sha256_16": "3F570C4BDE44483C", "ref": "TDCA-SANDBOX-L1SI214-SEDIMENT-001", "volume": "sandbox", "commit": "fefd7722", "note": "含首版口径更正（如实）"},
            {"type": "件哈希", "label": "非原生通道三空间接入施工令", "sha256_16": "625753737FC5EE37", "ref": "TDCA-HANDOFF-EXEC-L1SI194-TRISPACE-001", "volume": "handoffs", "commit": "fefd7722", "note": "A1-A10 逐项可验"},
        ], "unsolved": ""},
        {"key": "performance", "name": "性能", "reads": [
            "限流：沙盒写分卷限流参数可配（速率参数走配置，不写死）",
            "计量字段：调用计数与信用台账字段机读可查",
            "本站读数：sea-status 接口匿名实测 200 在役（2026-11-24 实测）",
        ], "evidence": [
            {"type": "实测", "label": "GET /api/v1/sandbox/sea-status 匿名 200", "sha256_16": None, "ref": "", "volume": "", "commit": "fefd7722", "note": "2026-11-24 02:xx 匿名 curl 实测"},
        ], "unsolved": "吞吐量与时延基准值：本批无解——在册无沙盒性能基准件；建议制度侧立项补基准（走追加制）。"},
        {"key": "compliance", "name": "合规", "reads": [
            "四判出证：类型声明完整性、禁止操作符覆盖度、法律负空间绝对化、最小化合——四判过出带有效期之判定证书",
            "出盒门槛：激活系数大于 1.2（占位待实例）",
            "人签位：出盒留人类签署位；正空间段件人类签署一律 Not-Required（保留熔断位）",
            "存证语义：未过验证者不计入正式存证语义；跨空间同链连续",
        ], "evidence": [
            {"type": "件哈希", "label": "非原生通道三空间接入施工令（四判与门槛口径）", "sha256_16": "625753737FC5EE37", "ref": "TDCA-HANDOFF-EXEC-L1SI194-TRISPACE-001", "volume": "handoffs", "commit": "fefd7722", "note": "§三 门槛照原定，内外一致"},
        ], "unsolved": "门槛采值：待实例——现值为制度占位（创始人原词照原定），映射方法待创始人一句。"},
    ],
}

POSITIVE_SPACE = {
    "version": "B1-3-V1.0-20261124",
    "purpose": "正空间认读文件：照什么条例做——生效制度件选编，人可读、对存证可复算（每件给复算路径＋仓端提交号＋件哈希）。",
    "recompute_how": "复算路径（人人可跑）：① 站上公布件（文档库制度规范族对应条目）取件 → ② 本地对件做 sha256、取前 16 位大写 → ③ 与下表件哈希逐位对位；再与仓端提交号所指版本对读。三步核验另有专页（/verify）。",
    "items": [
        {"name": "身份可信等级认定条例（对外版 V1.0 已生效）", "klass": "条例", "read": "四档身份可信如何认定、判定次序与三态——主体进场与升级的照做依据。",
         "commit": "ab1468eb", "sha256_16": "910B19E1C3D05329", "bytes": 6861, "path": "docs/regulations/TDCA-PUB-CORPUS-029-卷二纯版第二批清理版重出-身份可信等级认定条例对外版（仅去符号·语义同028·六检通过）.md"},
        {"name": "智能体定义条例（对外版 V1.0 已生效·二十一条）", "klass": "条例", "read": "何为智能体、主体与执行体二分、生命周期二十一条——智能体协作的照做依据。",
         "commit": "ab1468eb", "sha256_16": "27BDA4C41F0EE091", "bytes": 6926, "path": "docs/regulations/TDCA-PUB-CORPUS-030-卷二纯版第三批-智能体定义条例对外版（二十一条·V1.0已生效·六检通过·引用不重写）.md"},
        {"name": "惩罚三态与守门器（对外纯版 V1.0 已生效）", "klass": "条例", "read": "冻结、降级、吊销三态与守门器规则——违约处置的照做依据。",
         "commit": "ab1468eb", "sha256_16": "27199AD0194ABA04", "bytes": 6131, "path": "docs/regulations/TDCA-PUB-CORPUS-069-惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md"},
        {"name": "租户与环境作用域凭证绑定条例（对外纯版 V1.0 已生效）", "klass": "条例", "read": "凭证绑定的三规则一通路一分层——凭据使用的照做依据。",
         "commit": "ab1468eb", "sha256_16": "ED87D66CEA4A8977", "bytes": 4391, "path": "docs/regulations/TDCA-PUB-CORPUS-070-租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md"},
        {"name": "存证（NCA）制度对外节选版（V1.1 已生效）", "klass": "基本制度", "read": "存证制度对外口径——留痕、举证与核验的照做依据。",
         "commit": "f9bd2254", "sha256_16": "05F316A0915631EC", "bytes": 6892, "path": "docs/regulations/TDCA-PUB-NCA-STD-001-EXT-V1.1-存证（NCA）制度对外节选版（已生效·与内部V1.1同版·差异清单）-R2.md"},
        {"name": "IP 版权资产评估管理办法（对外纯版 V1.0 已生效·三十一条）", "klass": "规范与细则", "read": "IP 版权资产评估的三十一条操作细则——评估场景的照做依据。",
         "commit": "ab1468eb", "sha256_16": "6477D5E812E07200", "bytes": 10002, "path": "docs/regulations/TDCA-PUB-CORPUS-071-IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md"},
        {"name": "授权件模板（对外版 V1.0-FROZEN）", "klass": "模板与表单", "read": "授权件八字段与四要件模板——授权起草签署的照做依据。",
         "commit": "ab1468eb", "sha256_16": "746C808BAF7BA3E4", "bytes": 4980, "path": "docs/regulations/TDCA-PUB-CORPUS-103-授权件模板对外版（中文人读·V1.0-FROZEN按签批更正版本面貌·八字段与四要件）.md"},
    ],
    "selection_note": "选编口径：生效态、站内可读（文档库制度规范族）、覆盖条例／基本制度／规范与细则／模板与表单四类；制度地图全量在 /rules 页（单一事实源：doc-map-rules.yaml）。",
}
