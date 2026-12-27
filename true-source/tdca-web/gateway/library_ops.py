# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: 内容区文库（/api/v1/library/*）
# 约束矩阵: 站点入站令·甲（whitepapers/papers 批 1 入站）＋乙（cop-library 说明件
#           与代表性子库）——内容区只读面；以在册仓库为唯一权威源，本站只作内部阅读索引
# 口径: 只读（无写端点）；family 闭集机验（whitepaper/paper/terms/kg/cop-library/laws/law-notes）；
#       登录 DID 会话鉴权（与 P3~P9 各面一致）；docs 表缺失即 503 fail-closed
# 匿名放行: TDCA-RULING-SITE-COP-LIB-OPEN-001（2026-10-21，创始人取甲）——
#           仅 cop-library 一族三端点匿名只读；其余族仍须会话；⛔ 不改 _require_session_user 本体
# 匿名放行追加: LAWINGEST-001（2026-10-23，批C-C2）——laws/law-notes 两族并入匿名只读
#           （法律原文属公域材料；适用说明标「本侧解读·非官方意见」）；制度族（regulation）
#           归 /api/site/docs 维持原口径不变，⛔ 借机改动
# 匿名放行追加: ANON-READ-001（2026-11-08，依 TDCA-RULING-PUBLIC-CORPUS-055·治理件库·
#           decisions——「对外公开制度不需要注册可见」取甲）——制度族正文匿名只读：
#           白名单＝/api/public/docs 在册 49 件（slug＋sha256_16 逐件固定，⛔ 泛化）；
#           件即容器只读文件 docs/regulations/（与 public_docs_ops 同一事实源，⛔ 另建副本）；
#           fail-closed：白名单外／哈希不符／非 GET／路径穿越一律拒绝；⛔ 改 _require_session_user 本体
# 匿名放行追加: CONTENT-LIVE-ALL-001（2026-11-10，TDCA-HANDOFF-EXEC-L1SI206-CONTENT-LIVE-ALL-001
#           §二取甲＋L1SI189 在册裁定）——whitepaper/paper 两族并入匿名只读（六族）；两族源件
#           已过在册净名批与 S-2 复扫（凭据／自然人 0；4 处 NCA/GSEQ 为论文正文概念引用非工作件号）
# 族名两写追加: FAMNAME-011（2026-11-23，TDCA-HANDOFF-EXEC-L1SI227-FAMNAME-011 窄令放行）——
#           别名 301 层仅 #1~#5 五对（regulations/helps/coplib/ops-guide/term → 主名）；
#           #6/#7 未放行另案；⛔ 动存储 family 值、⛔ 动 _FAMILIES/_OPEN_FAMILIES 闭集、
#           ⛔ 入 /families 响应（⛔ 留双入口）
# 族名两写追加: FAMNAME-013（2026-11-23，创始人「同意」取乙案＋标准 V1.1 主名归单数）——
#           #6 papers→paper、#7 whitepapers→whitepaper 复名别名 301 补入（站上主名未变，
#           存储与前端 ⛔ 动，只补两条跳转）；本令取代 FAMNAME-011 之「#6/#7 不放行」结论
# =============================================================================
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import text

from api_v1 import _consumer_face_m1, _nca_watermark, _require_session_user  # noqa: E402
from db import get_session  # noqa: E402
# P0P1-001 B块（L1SI246，2026-12-09）：adapt 族角标与逐件面同一事实源——
# _PUBLIC_DOCS["adapt"]（/api/public/docs/adapt 白名单，18 件），⛔ 端点层自写第二套清单（S-7 先例）
from public_docs_ops import _PUBLIC_DOCS as _PUBLIC_DOCS_SRC  # noqa: E402
# EXTRULESFAM-001（L1SI257，2026-12-16，依 TDCA-HANDOFF-EXEC-L1SI257-EXTRULESFAM-001 段B）：
# ext-rules 族单件读路径与显示 slug→文件名映射同源取自 public_docs_ops（同一事实源，
# ⛔ 端点层自写第二套清单/读径 S-7）；_read_doc 白名单＋路径穿越 fail-closed。
from public_docs_ops import _FAMILY_SLUGS as _PUB_FAMILY_SLUGS  # noqa: E402
from public_docs_ops import _read_doc as _pub_doc_read  # noqa: E402
# TWO-001 B-1：脱敏单一真源——一处定义、多处调用（library 与 toolshelf 两处公开面同扫）
from public_sanitize import CATALOG_SENSITIVE as _CATALOG_SENSITIVE  # noqa: E402

router = APIRouter(prefix="/api/v1/library", tags=["library"])

# family 闭集：LIB-DOCS-SCOPE-001 新口径——知识库＝理论/白皮书/文献/术语/知识图谱/思维协议产物；
# regulation（制度类）归文档库 /api/site/docs（两闭集各自定义 ⛔ 不互取，零重叠）；
# terms/kg 新族位零行只建位 ⛔ 不造数据
# ANON-READ-001：制度族（regulation）正文匿名只读面（依 TDCA-RULING-PUBLIC-CORPUS-055·
# 治理件库·decisions——「对外公开制度不需要注册可见」取甲）。
# 白名单＝/api/public/docs 在册公开清单 regulation 49 件（2026-11-08 实测固化：
# slug＋sha256_16 逐件固定，⛔ 以族目录通配代替逐件；同日 NET-001 净面纳回后匿名面 49 件）；
# 件即容器只读文件
# docs/regulations/（与 public_docs_ops 同一事实源，⛔ 另建库表副本、⛔ 双源各算）。
# fail-closed：白名单外 slug／文件哈希与固化值不符／非 GET／路径穿越——一律 404 或 403。
_REG_DIR = Path("/docs/regulations")
# SINGSRC-001（2026-12-02，依 TDCA-HANDOFF-EXEC-L1SI239-SINGSRC-001）：制度族两面清单
# 改由唯一源 reg_docs_manifest.REG_DOCS 同一处派生（本面＝文件名→固化 sha256_16，
# 固化哈希亦出自本源，⛔再各写一套）；批次依据注释已随件迁入源件；件名与内容零改动。
# 对账断言：tests/test_reg_corpus_singsrc.py（两面件数差须 0，异即构建失败）。
from reg_docs_manifest import REG_DOCS as _REG_DOCS_SRC  # noqa: E402
# NOTICEFAM-001（GSEQ-9943）：源层分类派生——制度族 86／notice 5（唯一源内派生，
# ⛔ 端点层各自再算）；两族读路径同一目录 /docs/regulations（另编非撤除·⛔ 移文件）。
from reg_docs_manifest import REGULATION_DOCS as _REGULATION_DOCS_SRC  # noqa: E402
from reg_docs_manifest import NOTICE_DOCS as _NOTICE_DOCS_SRC  # noqa: E402
# SITE3-001 事1＋AMEND-2（GSEQ-9930）：明列非制度件取源层共享表 REG_LIST_EXCLUDED
# （唯一源件内定义，含两视图口径同表与「不在源层」之由；⛔ 端点层自写排除 S-7）。
from reg_docs_manifest import REG_LIST_EXCLUDED as _REG_LIST_EXCLUDED_SRC  # noqa: E402

# 制度族白名单（NOTICEFAM-001 起＝REGULATION_DOCS 86 件）；notice 族白名单（5 件）——
# 两族同源同目录，class 分类在源件，本面只派生（⛔ 端点层自写分类 S-7）。
_REG_WHITELIST = {_fname: _sha for _fname, _sha in _REGULATION_DOCS_SRC}
_NOTICE_WHITELIST = {_fname: _sha for _fname, _sha in _NOTICE_DOCS_SRC}
# 制度族视图之排除键（READMETOP-001：README 已撤出 REG_DOCS，本键现为空元组；
# 结构保留随源表，⛔ 端点层自写排除 S-7）
_REG_LIST_EXCLUDED: tuple[str, ...] = tuple(_fname for _fname, _why in _REG_LIST_EXCLUDED_SRC)
# READMETOP-001-AMEND-1（GSEQ-9938·彻底撤）：读路径单源＝_REG_WHITELIST——
# 曾试「可读不列表＋并集」被本件撤销（撤即撤净·⛔ 为保可读再造第三张表 U-1）：
# README 读端点随 404（/api/v1/library/regulation/README 与旧 .md URL 同），文件本体仍在。


# ── SITETRIO-001 S-3（GSEQ-9149，2026-11-26）：族内 slug 形制——对外 slug 去 .md 后缀 ──
# 白名单键（文件名＋固化哈希）不动：_reg_read 仍以文件名现算哈希 fail-closed 读原文；
# 仅对外呈现之 slug/title 去扩展名（IDXURL-001，L1SI243：与公开面 public_docs_ops._display_slug
# 同口径——.md/.yaml 皆去；白名单键不动，存储值不动，读出面派生）。
# 旧 slug（带扩展名）→ 新 slug 之 301 见 library_detail（照 _FAMILY_ALIASES 先例：路由面跳转非内容响应）。
def _reg_display_slug(fname: str) -> str:
    """文件名 → 对外 slug：去 .md/.yaml 后缀（IDXURL-001 同一口径；⛔ 动白名单键）。"""
    for _e in (".md", ".yaml"):
        if fname.endswith(_e):
            return fname[: -len(_e)]
    return fname


_REG_DISPLAY: dict[str, str] = {}  # 对外 slug（去 .md）→ 白名单文件名（制度族）
for _fname in _REG_WHITELIST:
    _dslug = _reg_display_slug(_fname)
    if _dslug in _REG_DISPLAY:
        raise RuntimeError(f"SITETRIO-001 S-3: 去 .md 后 slug 冲突 {_dslug!r}（fail-closed，⛔ 静默覆盖）")
    _REG_DISPLAY[_dslug] = _fname
# NOTICEFAM-001：notice 族同款 slug 表（两族间查重，fail-closed）
_NOTICE_DISPLAY: dict[str, str] = {}
for _fname in _NOTICE_WHITELIST:
    _dslug = _reg_display_slug(_fname)
    if _dslug in _NOTICE_DISPLAY or _dslug in _REG_DISPLAY:
        raise RuntimeError(f"NOTICEFAM-001: notice slug 冲突 {_dslug!r}（fail-closed，⛔ 静默覆盖）")
    _NOTICE_DISPLAY[_dslug] = _fname

# NOTICEFAM-001（L1SI242，GSEQ-9943 创始人「一并处置」）：原 SITE3-001 §1.2 登记件
# 中五件（签批记录／相遇公开说明 中（TDCA-RELEASE-ENCOUNTER-001）·英·机读／NSFL 协作通知）
# 另编 notice 族——
# 源层分类（reg_docs_manifest.REG_CLASS_NOTICE）已在源件标注，本面按分类派生；
# ⛔ 移文件（仍在 docs/regulations/）、⛔ 改五件正文、⛔ 按「相遇」字样批量
# （§1.2 五件制度本体：场景线相遇专章对外版／PUB-CORPUS-059／STD 机读版／
# 流程环节卡相遇／PUB-CORPUS-084——一律留制度族）。


def _reg_read(slug: str, whitelist: dict[str, str] | None = None):
    """制度族/notice 族白名单读路径（同一物理目录、各用各的白名单）：
    仅白名单 slug；文件现算哈希须与固化值一致（fail-closed）。
    （READMETOP-001-AMEND-1·彻底撤：README 不在白名单，其读端点 404——单源无例外。）"""
    wl = _REG_WHITELIST if whitelist is None else whitelist
    if (not slug or "/" in slug or "\\" in slug or ".." in slug
            or slug not in wl):
        raise HTTPException(404, "DOC_NOT_FOUND: 件不存在或未入站")
    path = _REG_DIR / slug
    try:
        body = path.read_bytes()
    except OSError:
        raise HTTPException(404, "DOC_NOT_FOUND: 件不存在或未入站")
    digest = hashlib.sha256(body).hexdigest().upper()[:16]
    if digest != wl[slug]:
        raise HTTPException(404, "DOC_NOT_FOUND: 件不存在或未入站")
    return body.decode("utf-8", "replace")


_FAMILIES: dict[str, str] = {
    "whitepaper": "白皮书（理论／白皮书）",
    "paper": "文献（papers）",
    "terms": "术语（terms）",
    "kg": "知识图谱（kg）",
    "cop-library": "思维协议产物（cop-library）",
    "laws": "法律原文（laws）",
    "law-notes": "适用说明（law-notes）",
    # ANON-READ-001（依 TDCA-RULING-PUBLIC-CORPUS-055·治理件库·decisions——
    # 「对外公开制度不需要注册可见」取甲）：制度族入闭集，匿名只读面见下
    "regulation": "制度（regulation）",
    # NOTICEFAM-001（L1SI242，GSEQ-9943·创始人「一并处置」）：notice（说明与通知）
    # 族入闭集——五件非制度件源层另编（reg_docs_manifest.REG_CLASS_NOTICE），
    # 文件仍在 docs/regulations/、读路径同 regulation（另编非撤除）；
    # FAMNAME-011/013「⛔ 动闭集」之禁由本令明示覆盖（新令优先）
    "notice": "说明与通知（notice）",
    # SITE2-LIBOPEN-001（L1SI213，依 TDCA-WITNESS-L1SI213-SITE2-G2-001 §四取「改」）：
    # help/ops-guides 两族入资料库闭集（名与索引族名一致：帮助／操作指引）
    "help": "帮助",
    "ops-guides": "操作指引",
    # P0P1-001 B块（L1SI246，2026-12-09，依 TDCA-HANDOFF-EXEC-L1SI246-P0P1-001 §一.B＋
    # 依据链 TDCA-HANDOFF-EXEC-L1SI234-ADAPTPUB-001 §一「接入适配包」族立族——
    # 逐件面 /api/public/docs/adapt 匿名可返 18 件，族全集端点缺列本族）：
    # 「接入适配包」族入闭集（仅增一键，⛔ 动他族；文件态族不走 docs 表，count 见 library_families 派生）
    "adapt": "接入适配包（adapt）",
    # EXTRULESFAM-001（L1SI257，2026-12-16，依 TDCA-HANDOFF-EXEC-L1SI257-EXTRULESFAM-001 段A
    # ＋TDCA-RULING-L1SI246-EXTRULES-001 §三「十一族→十二族」连带）：「外部法规与政策」族入闭集——
    # 文件态族（不走 docs 表，源＝/api/public/docs/ext-rules 同一白名单），count 见 library_families 派生
    "ext-rules": "外部法规与政策",
}

_SEL_LIST = text("SELECT slug, title, synced_at, LENGTH(body_md) AS body_chars"
                 " FROM docs WHERE family = :family ORDER BY slug")
_SEL_LIST_ACT = text("SELECT slug, title, synced_at, LENGTH(body_md) AS body_chars"
                     " FROM docs WHERE family = :family AND status = 'active' ORDER BY slug")
_SEL_DETAIL = text("SELECT slug, title, body_md, source_path, data_nature, synced_at"
                   " FROM docs WHERE family = :family AND slug = :slug")
_SEL_DETAIL_ACT = text("SELECT slug, title, body_md, source_path, data_nature, synced_at, status"
                       " FROM docs WHERE family = :family AND slug = :slug AND status = 'active'")
_SEL_DETAIL_ANY = text("SELECT slug, title, body_md, source_path, data_nature, synced_at, status"
                       " FROM docs WHERE family = :family AND slug = :slug")
_SEL_COUNTS = text("SELECT family, COUNT(*) AS n FROM docs GROUP BY family")
_SEL_COUNTS_ACT = text("SELECT family, COUNT(*) AS n FROM docs WHERE status = 'active'"
                       " GROUP BY family")
_SEL_PAPER_CATALOG = text("SELECT slug, title, body_md, synced_at FROM docs"
                          " WHERE family = 'paper' ORDER BY slug")
_SEL_PAPER_CATALOG_ACT = text("SELECT slug, title, body_md, synced_at FROM docs"
                              " WHERE family = 'paper' AND status = 'active' ORDER BY slug")

# OPS-003 A-2（2026-11-28，依 TDCA-HANDOFF-EXEC-L1SI232-OPS-003）：status 列读面过滤——
# 默认仅 status='active'；显式 ?include_retired=1 方返退役行（⛔ 默认开退役面）。
def _want_retired(request: Request) -> bool:
    return request.query_params.get("include_retired") == "1"

# L1SI175-B1 S1-4：匿名摘要面脱敏——正则本体已并入单一真源 public_sanitize
# （TWO-001 B-1/B-2：凭据八形态＋内部编号族两族同扫），此处仅保留别名与长度口径
_SUMMARY_LEN = 200


def _first_prose_paragraph(body_md: str) -> str:
    """取正文首个说明性段落：跳过 Markdown 标题/引用块记号线/分隔线/代码围栏，截 200 字。"""
    for block in re.split(r"\n\s*\n", body_md or ""):
        lines = []
        for ln in block.splitlines():
            s = ln.strip()
            if not s or s.startswith(("#", "---", "```")):
                continue
            s = re.sub(r"^>\s?", "", s).strip()   # 去引用块记号
            if s:
                lines.append(s)
        if lines:
            return " ".join(lines)[:_SUMMARY_LEN]
    return ""


@router.get("/paper/catalog")
def paper_catalog(request: Request):
    """纸族匿名目录＋摘要（L1SI175-B1 S1-4）。

    匿名只返 slug/title/摘要（正文首段截 200 字）；正文端点 /paper/{slug} 仍 401 不动；
    摘要或标题命中脱敏正则者 fail-closed（摘要置 null 标「待核定」，标题命中整件不列）。"""
    try:
        with get_session() as s:
            rows = s.execute(_SEL_PAPER_CATALOG_ACT if not _want_retired(request)
                             else _SEL_PAPER_CATALOG).all()
    except Exception:
        raise HTTPException(503, "LIBRARY_FAIL_CLOSED: 内容库不可用（docs 表缺失或损坏）")
    items = []
    for r in rows:
        if _CATALOG_SENSITIVE.search(r.title or ""):
            continue
        summary = _first_prose_paragraph(r.body_md or "")
        if _CATALOG_SENSITIVE.search(summary):
            items.append({"slug": r.slug, "title": r.title,
                          "summary": None, "summary_note": "摘要待核定"})
        else:
            items.append({"slug": r.slug, "title": r.title, "summary": summary})
    return _nca_watermark(
        {"family": "paper", "count": len(items), "items": items,
         "note": "文献族公开目录＋摘要（正文须登录；摘要不构成全文替代）"},
        nature="real")


# COP-LIB-OPEN-001 + TERMS-OPEN-001：匿名放行两族（2026-10-21 并入同轮）
# LAWINGEST-001（批C-C2）：追加 laws/law-notes 两族匿名只读（法律原文属公域材料）
# CONTENT-LIVE-001（2026-11-10，依 TDCA-HANDOFF-EXEC-L1SI206-CONTENT-LIVE-ALL-001 §二取甲
#           ＋在册 L1SI189「论文与白皮书须可见」＋GSEQ-3694/3695 四族入站放行口径）：
#           追加 whitepaper/paper 两族匿名只读（目录＋正文同 cop-library 口径：只读、
#           ⛔ 下载原件若在册另有约束则照旧）；weekly 无此族端点（不存在悬空 401 待处置项）
# SITE2-LIBOPEN-001（L1SI213）：追加 help/ops-guides 两族匿名只读（与既有六族同列；
# docs 表 help 5／ops-guides 17 行已在位，公开面经 /api/public/docs 同族同件）
# TITLE-FAMILY-FIX-001（L1SI224，GSEQ-8823）：追加 regulation 入匿名开放面（族索引可见
#           = 本令目标；族内件目/正文仍走本文件 regulation 专属分支——件目白名单 86 件（OPS-003 B-3 后；此前 49 件）、
#           正文 _reg_read 白名单＋sha256 固化 fail-closed——不随本追加改变）
_OPEN_FAMILIES = ("cop-library", "terms", "laws", "law-notes", "whitepaper", "paper",
                  "help", "ops-guides", "regulation",
                  # NOTICEFAM-001（GSEQ-9943）：notice 族随源层另编开放匿名只读
                  #（同 regulation 先例·读路径 fail-closed 同 _reg_read）
                  "notice",
                  # P0P1-001 B块（L1SI246，2026-12-09）：adapt 族并入匿名开放面——
                  # 依据同闭集注释；逐件面 /api/public/docs/adapt 本即匿名，族索引同档开放
                  "adapt",
                  # EXTRULESFAM-001（L1SI257，2026-12-16）：ext-rules 族并入匿名开放面——
                  # 逐件面 /api/public/docs/ext-rules 本即匿名（EXT2INGEST-001 起），族索引同档开放
                  "ext-rules")

# FAMNAME-011（L1SI227，2026-11-23，依 TDCA-HANDOFF-EXEC-L1SI227-FAMNAME-011 窄令放行）：
# 族名两写·别名 301 层——仅 #1~#5 五对（#6 paper/papers、#7 whitepaper/whitepapers
# 未放行，另呈创始人裁；⛔ 动存储 family 值、⛔ 动 _FAMILIES 闭集、⛔ 入 _OPEN_FAMILIES、
# ⛔ 入 /families 响应——别名仅作路由面跳转落主名，⛔ 留双入口）。
# 判位：别名判定须在 _session_or_open 与 regulation 专属分支之前——匿名别名 URL
# 一律 301（不经鉴权：301 为路由面跳转非内容响应），落点保留子路径与 query。
# FAMNAME-013（L1SI227，2026-11-23，依 TDCA-HANDOFF-EXEC-L1SI227-FAMNAME-013）：
# 复名别名跳转——#6 papers→paper、#7 whitepapers→whitepaper 补入（创始人「同意」取乙案；
# 标准 V1.1 主名归单数，站上主名未变，存储与前端 ⛔ 动，只补两条别名 301）。
_FAMILY_ALIASES = {
    "regulations": "regulation",
    "helps": "help",
    "coplib": "cop-library",
    "ops-guide": "ops-guides",
    "term": "terms",
    "papers": "paper",
    "whitepapers": "whitepaper",
}


def _alias_redirect(family: str, tail: str, query: str):
    """别名→主名 301（FAMNAME-011）；非别名返 None。tail 为子路径（含前导 / 或空串）。"""
    main = _FAMILY_ALIASES.get(family)
    if main is None:
        return None
    qs = f"?{query}" if query else ""
    return RedirectResponse(f"/api/v1/library/{main}{tail}{qs}", status_code=301)


def _session_or_open(request: Request, family: str = "") -> None:
    """会话要求分派：_OPEN_FAMILIES 九族（cop-library/terms/laws/law-notes/whitepaper/paper
    ／help/ops-guides／regulation）匿名放行；其余（含未点名）照旧会话鉴权。
    ⛔ 不改 _require_session_user 本体（不动其签名与行为），仅在本族分支不调用之。"""
    if family in _OPEN_FAMILIES:
        return
    _require_session_user(request)


def _counts(include_retired: bool = False) -> dict[str, int]:
    try:
        with get_session() as s:
            rows = s.execute(_SEL_COUNTS if include_retired else _SEL_COUNTS_ACT).all()
    except Exception:
        raise HTTPException(503, "LIBRARY_FAIL_CLOSED: 内容库不可用（docs 表缺失或损坏）")
    return {r.family: r.n for r in rows}


def _check_family(family: str) -> None:
    if family not in _FAMILIES:
        raise HTTPException(404, f"FAMILY_UNKNOWN: family 须为 {' / '.join(_FAMILIES)}")


@router.get("/families")
def library_families(request: Request):
    """文库族列表。匿名仅返 _OPEN_FAMILIES 十二族（⛔ 泄他族名）；
    会话通过则返全闭集（回归照旧）。"""
    try:
        _require_session_user(request)
        authed = True
    except HTTPException:
        authed = False
    counts = _counts(include_retired=_want_retired(request))
    # NOTICEFAM-001（GSEQ-9943）部署复测实证：docs 表按存储 family 计数，notice 族五件
    # 存储 family 未动（⛔动存储值），DB 无 notice 行致族清单角标 0（页签 0 与件目 5 矛盾）。
    # 角标口径改为源层分类唯一源：notice＝len(_NOTICE_WHITELIST)（5·件目同源派生）。
    counts = dict(counts)
    counts["notice"] = len(_NOTICE_WHITELIST)
    # TAILCLEAN-001 项2（L1SI242，GSEQ-9949）：regulation 角标同 notice 先例改源层
    # 分类唯一源——件目派生＝len(_REG_WHITELIST)−len(_REG_LIST_EXCLUDED)（同 library_list
    # 派生式，badge≡件目数逐族成立）；DB 无 regulation 行（⛔动存储值），docs 表计数恒 0 不可用。
    counts["regulation"] = len([_s for _s in _REG_WHITELIST if _s not in _REG_LIST_EXCLUDED])
    # P0P1-001 B块（L1SI246，2026-12-09）：adapt 角标＝逐件面白名单件数（18·同一事实源派生，
    # 与 notice/regulation 源层派生同一先例）；DB 无 adapt 行（文件态族），docs 表计数不可用
    counts["adapt"] = len(_PUBLIC_DOCS_SRC["adapt"])
    # EXTRULESFAM-001（L1SI257，2026-12-16，依 TDCA-HANDOFF-EXEC-L1SI257-EXTRULESFAM-001 段A）：
    # ext-rules 角标＝逐件面 /api/public/docs/ext-rules 白名单件数（DIDINGEST-001 后 12·
    # 同一事实源派生，与 adapt/notice/regulation 同一先例）；DB 无 ext-rules 行（文件态族）
    counts["ext-rules"] = len(_PUBLIC_DOCS_SRC["ext-rules"])
    if not authed:
        items = [{"family": f, "name": _FAMILIES[f],
                  "count": counts.get(f, 0)} for f in _OPEN_FAMILIES]
        return _nca_watermark(
            {"items": items, "total": len(items),
             "note": "匿名只读面：cop-library＋terms＋laws＋law-notes＋whitepaper＋paper "
                                     "＋help＋ops-guides＋regulation＋notice＋adapt＋ext-rules 十二族开放（COP-LIB-OPEN-001／TERMS-OPEN-001／LAWINGEST-001／"
                                     "CONTENT-LIVE-ALL-001 案甲／TITLE-FAMILY-FIX-001／NOTICEFAM-001／P0P1-001 B块／"
                                     "EXTRULESFAM-001 段A）。"
                                     "分母口径：各族 count＝族全集（含未入站件）；"
                                     "已入站公开件口径另见 GET /api/site/docs/help（TEXTFIX-001）"},
            nature="real") | _consumer_face_m1()
    items = [{"family": k, "name": v, "count": counts.get(k, 0)} for k, v in _FAMILIES.items()]
    # API-SHAPE F-3 兼容期：新增 data.items/data.total 统一形态，旧键 families 保留 ≥1 版
    return _nca_watermark({"families": items, "items": items, "total": len(items),
                           "note": "内容区只读面；以在册仓库为唯一权威源"},
                          nature="real") | _consumer_face_m1()


# EXTFIX-001 二之四（2026-12-01）：weekly 定态＝随 site 面一并退役（410 带说明）。
# 此前本族无此路由，匿名 GET 落入 /{family} 鉴权墙返无说明 401（悬空）；
# /api/site/weekly 已 410 先例（LIB-DOCS-SCOPE-001 D-2：周报呈现归并公告栏）。
# 注册序须在 /{family} 之前（FastAPI 按注册序匹配）。
@router.get("/weekly")
def library_weekly_retired():
    raise HTTPException(
        410, "weekly 已退役：周报呈现已归并公告栏（LIB-DOCS-SCOPE-001 D-2）；同 GET /api/site/weekly")


@router.get("/{family}")
def library_list(family: str, request: Request):
    """族内件目（slug/title/synced_at；正文经 /{slug} 读取）。_OPEN_FAMILIES 九族匿名可读。

    ANON-READ-001（依 TDCA-RULING-PUBLIC-CORPUS-055·治理件库·decisions——「对外公开
    制度不需要注册可见」取甲）：制度族匿名可读，件目即白名单 86 件（slug 固定；
    2026-11-08 暂剔一件（WITNESS-ANONREAD-S2-001）后 NET-001 净面纳回，49→48→49）。"""
    redir = _alias_redirect(family, "", request.url.query)
    if redir is not None:
        return redir
    if family == "regulation":
        # SITETRIO-001 S-3：slug/title 去 .md 后缀呈现（白名单键不动）
        # SITE3-001 事1：件目＝REG_DOCS 全量 − _REG_LIST_EXCLUDED（明列非制度件）；
        # READMETOP-001（GSEQ-9936 创始人裁定撤出）：README 已自 REG_DOCS 撤出、
        # 排除表清零；NOTICEFAM-001（GSEQ-9943）：五件非制度件源层另编 notice 族，
        # 件目＝REGULATION_DOCS 86 − 0 ＝ 86（class:regulation 派生·⛔ 端点层自剔）；
        # 闭环结算六部随 SINGSRC-001 入源即在列。
        items = [{"slug": _reg_display_slug(slug), "title": _reg_display_slug(slug),
                  "synced_at": None, "has_content": True}
                 for slug in sorted(_REG_WHITELIST)
                 if slug not in _REG_LIST_EXCLUDED]
        return _nca_watermark(
            {"family": "regulation", "name": _FAMILIES["regulation"], "count": len(items),
             "items": items,
             "note": f"制度族匿名只读面（ANON-READ-001）：件目派生自 REG_DOCS 源层分类 "
                     f"（class:regulation·{len(items)}·NOTICEFAM-001 五件另编 notice 族）−源层共享表 "
                     f"REG_LIST_EXCLUDED 明列非制度件（现 {len(_REG_LIST_EXCLUDED)} 件）＝{len(items)}；"
                     f"正文经 /regulation/{{slug}} 读取"},
            nature="real") | _consumer_face_m1()
    if family == "notice":
        # NOTICEFAM-001（GSEQ-9943）：notice 族匿名只读面——五件非制度件（签批记录／
        # 相遇公开说明 中·英·机读／NSFL 协作通知）源层分类另编；文件仍在 docs/regulations/、
        # 读路径同 regulation（另编非撤除·⛔ 移文件）；slug 同样去 .md 呈现。
        items = [{"slug": _reg_display_slug(slug), "title": _reg_display_slug(slug),
                  "synced_at": None, "has_content": True}
                 for slug in sorted(_NOTICE_WHITELIST)]
        return _nca_watermark(
            {"family": "notice", "name": _FAMILIES["notice"], "count": len(items),
             "items": items,
             "note": "notice 族匿名只读面（NOTICEFAM-001·GSEQ-9943）：件目派生自 "
                     "REG_DOCS 源层分类（class:notice·5）＝5；正文经 /notice/{slug} 读取"},
            nature="real") | _consumer_face_m1()
    if family == "ext-rules":
        # EXTRULESFAM-001（L1SI257，2026-12-16，依 TDCA-HANDOFF-EXEC-L1SI257-EXTRULESFAM-001 段B）：
        # ext-rules 族匿名件目——派生自 /api/public/docs/ext-rules 同一白名单
        # （_PUBLIC_DOCS_SRC·DIDINGEST-001 后 12 件；⛔ 端点层自写第二套清单 S-7）；
        # slug 去扩展名（IDXURL-001 同口径，复用 _reg_display_slug）。
        items = [{"slug": _reg_display_slug(fname), "title": _reg_display_slug(fname),
                  "synced_at": None, "has_content": True}
                 for fname in sorted(_PUBLIC_DOCS_SRC["ext-rules"])]
        return _nca_watermark(
            {"family": "ext-rules", "name": _FAMILIES["ext-rules"], "count": len(items),
             "items": items,
             "note": "ext-rules 族匿名只读面（EXTRULESFAM-001 段B）：件目派生自 "
                     "/api/public/docs/ext-rules 在册公开清单（同一白名单·12）；"
                     "正文经 /ext-rules/{slug} 读取"},
            nature="real") | _consumer_face_m1()
    if family == "adapt":
        # ADAPTLIST-001（L1SI257，2026-12-17，依 TDCA-HANDOFF-EXEC-L1SI257-ADAPTLIST-001 段A）：
        # adapt 文件态族匿名件目——派生自 /api/public/docs/adapt 同一白名单
        # （_PUBLIC_DOCS_SRC·18 件；⛔ 端点层自写第二套清单 S-7）；
        # slug 口径与 docs 面 _display_slug 同（仅去 .md/.yaml，.json 不动，TAILCLEAN-001 项1）。
        items = [{"slug": _reg_display_slug(fname), "title": _reg_display_slug(fname),
                  "synced_at": None, "has_content": True}
                 for fname in sorted(_PUBLIC_DOCS_SRC["adapt"])]
        return _nca_watermark(
            {"family": "adapt", "name": _FAMILIES["adapt"], "count": len(items),
             "items": items,
             "note": "adapt 族匿名只读面（ADAPTLIST-001 段A）：件目派生自 "
                     "/api/public/docs/adapt 在册公开清单（同一白名单·18）；"
                     "文件态族·无退役行·?include_retired=1 与默认同；"
                     "正文经 /adapt/{slug} 读取"},
            nature="real") | _consumer_face_m1()
    _session_or_open(request, family)
    _check_family(family)
    try:
        with get_session() as s:
            rows = s.execute(_SEL_LIST_ACT if not _want_retired(request)
                             else _SEL_LIST, {"family": family}).all()
    except Exception:
        raise HTTPException(503, "LIBRARY_FAIL_CLOSED: 内容库不可用（docs 表缺失或损坏）")
    return _nca_watermark(
        {"family": family, "name": _FAMILIES[family],
         "items": [{"slug": r.slug, "title": r.title, "synced_at": r.synced_at,
                    "has_content": bool(r.body_chars and r.body_chars > 0)} for r in rows],
         "note": "status 过滤（OPS-003 A-2）：默认仅 active；?include_retired=1 方含退役行"},
        nature="real") | _consumer_face_m1()


@router.get("/{family}/{slug}")
def library_detail(family: str, slug: str, request: Request):
    """单件正文（body_md 原文直出；不复制不改写；权威源在册）。_OPEN_FAMILIES 九族匿名可读。

    ANON-READ-001（依 TDCA-RULING-PUBLIC-CORPUS-055·治理件库·decisions——「对外公开
    制度不需要注册可见」取甲）：制度族白名单 86 件匿名可读正文（fail-closed 见 _reg_read；OPS-003 B-3 扩自 49）。"""
    redir = _alias_redirect(family, f"/{slug}", request.url.query)
    if redir is not None:
        return redir
    if family == "regulation":
        # SITETRIO-001 S-3：旧 slug（带 .md，白名单键形）→ 新 slug 301（旧 URL 保可用；
        # 照 _FAMILY_ALIASES 先例：301 为路由面跳转非内容响应，落点保留 query）。
        if slug.endswith(".md") and slug in _REG_WHITELIST:
            qs = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(f"/api/v1/library/regulation/{_reg_display_slug(slug)}{qs}",
                                    status_code=301)
        body_md = _reg_read(_REG_DISPLAY.get(slug, slug))
        return _nca_watermark(
            {"family": "regulation", "slug": slug, "title": slug, "body_md": body_md,
             "source_path": f"docs/regulations/{_REG_DISPLAY.get(slug, slug)}", "synced_at": None,
             "note": "本站为内部阅读面；⛔ 不复制正文另存、⛔ 不改一字；权威源以在册仓库为准"},
            nature="real") | _consumer_face_m1()
    if family == "notice":
        # NOTICEFAM-001（GSEQ-9943）：旧 slug（带扩展名）→ 新 slug 301（同 regulation 先例；
        # IDXURL-001：.md/.yaml 两形态皆 301，落点＝读出面派生显示 slug）
        if slug in _NOTICE_WHITELIST and slug != _reg_display_slug(slug):
            qs = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(f"/api/v1/library/notice/{_reg_display_slug(slug)}{qs}",
                                    status_code=301)
        fname = _NOTICE_DISPLAY.get(slug, slug)
        body_md = _reg_read(fname, whitelist=_NOTICE_WHITELIST)
        return _nca_watermark(
            {"family": "notice", "slug": slug, "title": slug, "body_md": body_md,
             "source_path": f"docs/regulations/{fname}", "synced_at": None,
             "note": "notice 族（NOTICEFAM-001）；本站为内部阅读面；"
                     "⛔ 不复制正文另存、⛔ 不改一字；权威源以在册仓库为准"},
            nature="real") | _consumer_face_m1()
    if family == "adapt":
        # ADAPTLIST-001 段B（2026-12-19，补段A之漏：段A（L1SI257，2026-12-17）只并了件目端点，
        # 单件直读分支缺如——实测 /api/v1/library/adapt/{slug} 18/18 404（DOC_NOT_FOUND，
        # 前端「正文加载失败：http error」根因）；镜像 EXTRULESFAM-001 段B——
        # 显示 slug→文件名映射与读径同源取自 public_docs_ops（同一事实源，
        # ⛔ 端点层自写第二套清单/读径 S-7）；_read_doc 白名单＋路径穿越 fail-closed；
        # 旧 slug（带扩展名）→ 新 slug 301（regulation/notice/ext-rules 先例）。
        _wl_names = _PUBLIC_DOCS_SRC["adapt"]
        if slug in _wl_names and slug != _reg_display_slug(slug):
            qs = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(f"/api/v1/library/adapt/{_reg_display_slug(slug)}{qs}",
                                    status_code=301)
        fname = _PUB_FAMILY_SLUGS.get("adapt", {}).get(slug, slug)
        got = _pub_doc_read(fname, "adapt")
        if got is None:
            # 统一 404：白名单外／读不到（fail-closed，与 public_docs_ops 同语义）
            raise HTTPException(404, "DOC_NOT_FOUND: 件不存在或未入站")
        _raw, _sha = got
        return _nca_watermark(
            {"family": "adapt", "slug": slug, "title": slug,
             "body_md": _raw.decode("utf-8", "replace"),
             "source_path": f"docs/adapt/{fname}", "synced_at": None,
             "note": "adapt 族（ADAPTLIST-001 段B）；本站为内部阅读面；"
                     "⛔ 不复制正文另存、⛔ 不改一字；权威源以在册仓库为准"},
            nature="real") | _consumer_face_m1()
    if family == "ext-rules":
        # EXTRULESFAM-001（L1SI257，2026-12-16，依 TDCA-HANDOFF-EXEC-L1SI257-EXTRULESFAM-001 段B）：
        # 单件正文直读容器件——显示 slug→白名单文件名映射与读径同源取自 public_docs_ops
        # （_read_doc 白名单＋路径穿越 fail-closed；⛔ 端点层自写读径 S-7）；
        # 旧 slug（带扩展名）→ 新 slug 301（regulation/notice 先例）。
        _wl_names = _PUBLIC_DOCS_SRC["ext-rules"]
        if slug in _wl_names and slug != _reg_display_slug(slug):
            qs = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(f"/api/v1/library/ext-rules/{_reg_display_slug(slug)}{qs}",
                                    status_code=301)
        fname = _PUB_FAMILY_SLUGS.get("ext-rules", {}).get(slug, slug)
        got = _pub_doc_read(fname, "ext-rules")
        if got is None:
            # 统一 404：白名单外／读不到（fail-closed，与 public_docs_ops 同语义）
            raise HTTPException(404, "DOC_NOT_FOUND: 件不存在或未入站")
        _raw, _sha = got
        return _nca_watermark(
            {"family": "ext-rules", "slug": slug, "title": slug,
             "body_md": _raw.decode("utf-8", "replace"),
             "source_path": f"docs/ext-rules/{fname}", "synced_at": None,
             "note": "ext-rules 族（EXTRULESFAM-001 段B）；本站为内部阅读面；"
                     "⛔ 不复制正文另存、⛔ 不改一字；权威源以在册仓库为准"},
            nature="real") | _consumer_face_m1()
    _session_or_open(request, family)
    _check_family(family)
    try:
        with get_session() as s:
            row = s.execute(_SEL_DETAIL_ACT if not _want_retired(request)
                            else _SEL_DETAIL_ANY,
                            {"family": family, "slug": slug}).first()
            if row is None and not _want_retired(request):
                # ENDFIX-001（L1SI244，依 TDCA-RULING-L1SI244-SITEFAMILY-001＋核证单 MAIL5-001 §六）：
                # 退役件带会话直读一律 410（⛔ 返正文）——OPS-003 A-3-4「退役行默认仍可直读」口径作废；
                # 显式 ?retired=1（运维面有意读取）不受影响。判定在 try 外（try 只兜库异常）。
                row = s.execute(_SEL_DETAIL_ANY,
                                {"family": family, "slug": slug}).first()
                _retired_fallback = False
    except Exception:
        raise HTTPException(503, "LIBRARY_FAIL_CLOSED: 内容库不可用（docs 表缺失或损坏）")
    # ENDFIX-001（L1SI244）：默认直读命中退役行 → 410（判定在 try 外，免被 503 兜底吞掉；
    # ?retired=1 运维面有意读取不受影响）。
    if (row is not None and not _want_retired(request)
            and getattr(row, "status", "active") == "retired"):
        raise HTTPException(410, "DOC_RETIRED: 本件已退役（退出公域呈现面）；等效入口见 status=active 之新名版")
    if row is None:
        raise HTTPException(404, "DOC_NOT_FOUND: 件不存在或未入站")
    note = "本站为内部阅读面；⛔ 不复制正文另存、⛔ 不改一字；权威源以在册仓库为准"
    if getattr(row, "status", "active") == "retired":
        note = ("本件 status=retired（已由新名版替代，默认列表不列）；"
                "等效入口见 status=active 之新名版。" + note)
    return _nca_watermark(
        {"family": family, "slug": row.slug, "title": row.title, "body_md": row.body_md,
         "source_path": row.source_path, "synced_at": row.synced_at,
         "note": note},
        nature=row.data_nature if row.data_nature in ("real", "simulated") else "real") | _consumer_face_m1()


# ANON-READ-001 写方法守卫：制度族匿名只读，写方法一律 403（fail-closed）；
# 其余族保持原状（405 Method Not Allowed，Allow: GET——与未定义方法时同状态）。
_WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")


def _write_guard(family: str):
    if family in ("regulation", "notice"):
        raise HTTPException(403, "REGULATION_READ_ONLY: 制度族与 notice 族匿名只读，写方法一律拒绝")
    raise HTTPException(405, "METHOD_NOT_ALLOWED: 该族只定义 GET", headers={"Allow": "GET"})


@router.api_route("/{family}/{slug}", methods=_WRITE_METHODS)
def library_detail_write_guard(family: str, slug: str, request: Request):
    _write_guard(family)


@router.api_route("/{family}", methods=_WRITE_METHODS)
def library_list_write_guard(family: str, request: Request):
    _write_guard(family)


# =====================================================================
# DFACE-001 段A 批收：族名空段钉 400（乙案逐端点精确路由；实测 2026-12-14）
# 背景：/paper/ 之空段变体原被 redirect_slashes 307 折入 /{family} 捕获（family="paper"）
# → 200 返回 paper 族列表（站机实测）；「/paper/ 空段 400」与「族不存在 404/401」可区分。
# families/weekly 等其余固定段折入各自精确路由（同资源 307），列回报清单⛔本批不动。
# 新增路由纳入机制：凡新增可被 /{family} 捕获折入之固定单段名，其 /<name>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/paper/")
def empty_segment_paper():
    """DFACE-001：/paper/ 空段钉 400（原 307→/{family} 返回 paper 族列表 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/paper/ ⛔为空（DFACE-001）")

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/families/")
def empty_segment_families_f3a():
    """FINAL3-001 段A：/families/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/families/ ⛔为空（FINAL3-001 段A）")


@router.get("/weekly/")
def empty_segment_weekly_f3a():
    """FINAL3-001 段A：/weekly/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 410）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/weekly/ ⛔为空（FINAL3-001 段A）")


@router.get("/paper/catalog/")
def empty_segment_paper_catalog_f3a():
    """FINAL3-001 段A：/paper/catalog/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/paper/catalog/ ⛔为空（FINAL3-001 段A）")


