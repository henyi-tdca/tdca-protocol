# -*- coding: utf-8 -*-
"""
P9 规范索引区与最小挂接（入册面配套）：/api/v1/regulations/*。

口径（组四 P9 要件 2）：
  - 站内以在册规范为唯一权威源——本区只列名目与索引入口；
    ⛔ 不复制正文、⛔ 不另存副本、⛔ 不重写条文；
  - 版本读件内真实值（机读版 version 字段），⛔ 不硬编码；
    生效状态读在仓注记件——两者分源标注（照 P4 模板区同口径）；
  - 与 P7 运维端红线第八项（登记制度）之索引入口同源一致（ops_ops 引用本区 helper）；
  - 未入册件如实报「未收录」（⛔ 不冒充、⛔ 不自拟正文）；
    以其为权威源的挂接端点缺失时 503 fail-closed。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from api_v1 import _consumer_face_m1, _nca_watermark, _require_session_user  # noqa: E402
# 与 P4 模板区同源一致：版本/生效读取复用 toolshelf_ops 之 helper（⛔ 不另起口径）
from toolshelf_ops import (  # noqa: E402
    _EFFECTIVE_NOTE, _TEMPLATE_DIR, _TEMPLATE_FILES,
    _effective_from_note, _version_from_machine,
)
# STATUSFIELDS-001（L1SI265）：index 覆盖面扩全量之生效态出自唯一源
# REG_DOC_STATUS（⛔ 端点层自写）；无据件（UNMARKED）⛔ 补登、只报缺。
from reg_docs_manifest import REG_DOC_STATUS as _REG_DOC_STATUS  # noqa: E402

router = APIRouter(prefix="/api/v1/regulations", tags=["regulations"])

_REGULATIONS_DIR = _TEMPLATE_DIR  # docs/regulations/（索引区唯一落点）

# 规范索引登记（只列名目与在仓状态；⛔ 不复制正文）
# 《授权件模板》已入册（件名以在册为准）；《注册登记制度》《配置权市场规范》
# 待创始人转交权威件后入册——此处仅以文件名关键词探测收录状态，缺失如实报。
_REGULATIONS = [
    {"key": "template_auth", "name": "《授权件模板》", "doc_id": "TDCA-TEMPLATE-AUTH-001"},
    {"key": "registration_registry", "name": "《TDCA 注册登记制度》",
     "doc_id": "TDCA-SPEC-REGISTER-OF-RIGHTS-001"},
    {"key": "config_market", "name": "《配置权市场规范》",
     "doc_id": "TDCA-SPEC-CONFIGMARKET-001"},
]

_KEYWORD_BY_KEY = {
    "template_auth": "TDCA-TEMPLATE-AUTH-001",
    "registration_registry": "注册登记制度",
    "config_market": "配置权市场",
}


def _regulation_files(key: str) -> list:
    """在仓件清单（只报文件名/sha256_8/字节数；⛔ 不回显正文）。"""
    kw = _KEYWORD_BY_KEY.get(key, key)
    out = []
    for fpath in sorted(_REGULATIONS_DIR.glob(f"*{kw}*")):
        if fpath.is_file():
            raw = fpath.read_bytes()
            out.append({"filename": fpath.name,
                        "sha256_8": hashlib.sha256(raw).hexdigest()[:8],
                        "bytes": len(raw)})
    return out


def regulation_index_entry(key: str) -> dict:
    """单件索引（P7 红线第八项同源引用本 helper——保证索引入口一致）。"""
    spec = next((s for s in _REGULATIONS if s["key"] == key), None)
    if spec is None:
        raise KeyError(key)
    files = _regulation_files(key)
    present = bool(files)
    entry = {"key": key, "name": spec["name"], "doc_id": spec["doc_id"],
             "present": present, "files": files,
             "index_dir": "docs/regulations/",
             "note": ("已入册（引用在仓、逐字一致）" if present
                      else "未入册（索引区未收录）——不另存副本、不自拟正文；"
                           "以创始人转交之权威件为准")}
    if key == "template_auth" and present:
        # 版本/生效分源读取（与 P4 模板区同一 helper，零口径分叉）
        machine = _REGULATIONS_DIR / dict(
            (lang, fname) for lang, fname in _TEMPLATE_FILES)["machine"]
        if machine.is_file():
            entry["version"] = _version_from_machine(
                machine.read_text(encoding="utf-8"))
            entry["version_source"] = "机读版件内 version 字段（逐字读取，非硬编码）"
        eff = _effective_from_note()
        entry["effective_status"] = eff["effective"]
        entry["effective_source"] = eff["source"] + "（GSEQ-3626 创始人签批）"
    elif present:
        # 通用读取：机读版 version 字段＋生效凭据件（签批落地件/生效注记件，
        # 照 AUTH 先例：件内版本与生效状态分源标注——正文原样入仓、⛔ 不回改件内字样）
        # TAIL-CLEAN-001 块B：DRAFT/FROZEN 并存时取现行生效件（FROZEN）机读版，
        # 版本读件内真实值口径不变（⛔ 不硬编码），仅多件并存的选择序收敛到 FROZEN。
        machine = next((f for f in files
                        if f["filename"].endswith(".yaml") and "FROZEN" in f["filename"]),
                       next((f for f in files if f["filename"].endswith(".yaml")), None))
        if machine:
            entry["version"] = _version_from_machine(
                (_REGULATIONS_DIR / machine["filename"]).read_text(encoding="utf-8"))
            entry["version_source"] = "机读版件内 version 字段（逐字读取，非硬编码）"
        note = next((f for f in files
                     if ("签批落地件" in f["filename"] or "生效注记" in f["filename"])),
                    None)
        if note:
            m = re.search(r"(V\d+\.\d+-FROZEN)",
                          (_REGULATIONS_DIR / note["filename"])
                          .read_text(encoding="utf-8"))
            entry["effective_status"] = m.group(1) if m else "UNKNOWN"
            entry["effective_source"] = (f"docs/regulations/{note['filename']}"
                                         "（签批落地件；范围期一内部运行）")
    return entry


@router.get("/index")
def regulations_index(request: Request):
    """规范索引区总目（只列名目与在仓状态；版本/生效读件内，⛔ 不硬编码）。
    RULING-ENTRY-CONTENT-DEPLOY-001 裁示3：恢复匿名可见——索引只列名目/键/在册状态
    （regulation_index_entry 白名单口径，⛔ 无内部字段），匿名直出；/spec/{key} 维持登录。"""
    entries = [regulation_index_entry(s["key"]) for s in _REGULATIONS]
    # GATES-001 块B（L1SI259，2026-12-18）：面级 note 随 present 派生（⛔ 再写死
    # 件名与状态——旧句写「待转交未入册」而三件 present 皆 true，过时自相矛盾，
    # 见 TDCA-CHECK-L1SI259-REGDOCSIDX-001）；simulated 维持写死字面（名目索引面
    # 声明性标注，本侧已判不评缺陷），note 内加注说明。
    n_present = sum(1 for e in entries if e["present"])
    note = (f"规范索引区 {len(_REGULATIONS)} 件名目：在册 {n_present} 件／未入册 "
            f"{len(_REGULATIONS) - n_present} 件；未入册件依赖端点一律 503 "
            f"fail-closed（不冒充在册），以创始人转交之权威件为准；"
            f"simulated 系名目索引面声明性标注（⛔ 模拟数据行聚合）")
    # STATUSFIELDS-001（L1SI265）：生效态覆盖面 3 件→全量（regulation 族 101 件）。
    # 只加不改：上方 regulations 名目三件与 note 一字不动；本节新键附于响应。
    # 逐件须有在册依据：UNMARKED（真无据）⛔ 补登、只报缺（missing_basis 列名）。
    _full = [{"filename": f, "effective_status": st, "effective_source": src}
             for f, st, src in _REG_DOC_STATUS]
    _documented = [e for e in _full if e["effective_status"] != "UNMARKED"]
    _missing = [e["filename"] for e in _full if e["effective_status"] == "UNMARKED"]
    return _nca_watermark({
        "simulated": True,
        "index_dir": "docs/regulations/",
        "principle": "以在册规范为唯一权威源——只列名目与索引入口；"
                     "⛔ 不复制正文、⛔ 不另存副本、⛔ 不重写条文",
        "regulations": entries,
        "effective_coverage": {
            "total": len(_full),
            "documented": len(_documented),
            "missing": len(_missing),
            "documents": _documented,
            "missing_basis": _missing,
            "source": "reg_docs_manifest.REG_DOC_STATUS（STATUSFIELDS-001 唯一源）",
        },
        "note": note}) | _consumer_face_m1()


@router.get("/spec/{key}")
def regulation_spec(key: str, request: Request):
    """单件索引入口（配置权市场规范等挂接端点；未入册 ⟹ 503 fail-closed）。"""
    _require_session_user(request)
    try:
        entry = regulation_index_entry(key)
    except KeyError:
        raise HTTPException(404, "规范键不存在")
    if not entry["present"]:
        raise HTTPException(
            503, f"SPEC_UNAVAILABLE: {entry['name']} 未入册（docs/regulations/ 索引区未收录）"
                 "——不另存副本、不自拟正文；以创始人转交之权威件为准")
    return _nca_watermark({"simulated": True, "spec": entry,
                           "note": "引用在仓、逐字一致；⛔ 不回显正文于公开面"})

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/index/")
def empty_segment_index_f3a():
    """FINAL3-001 段A：/index/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/index/ ⛔为空（FINAL3-001 段A）")


