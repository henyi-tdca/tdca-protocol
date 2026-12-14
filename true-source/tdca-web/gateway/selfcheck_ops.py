# -*- coding: utf-8 -*-
"""
A-24 存证公开自查入口 M1″（L1SI154-031）：/api/v1/selfcheck/* —— 只读、匿名、白名单构造。

口径（031 令 · M1″ 第三版，取代已作废之 M1／M1′）：
  - 判据 1 存在性：查到 ⟹ 台账内；查不到 ⟹ 统一 404（同码同文）；
  - 判据 2 未被改写（单行级）：返回 rec_hash，第三方按公开口径重算本行 ⟹ 一致；
  - 判据 3 台账级一致：返回当日锚 anchor_digest 与 row_count，第三方对公开锚件复算 ⟹ 一致；
  - ⛔ 不返回：actor 原值（自然人标识一律不出）／handshake_id／chain_id／side／凭据／内部编号／负空间词面；
    第三方重算所需 actor 以脱敏值 actor_hash=sha256(actor) 前 8 位（小写十六进制）供给；
  - ⛔ 不做列表接口（防枚举）；限流 60 次/分/IP（内存滑窗，超限 429）；
  - 页面标注（031 令 §四 · 原文，不得省）见 _PAGE_DISCLAIMER；
  - 只读：⛔ 不含部署、⛔ 不含对外宣称（不得写「存证已可对外验证」）、⛔ 零凭据入件。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path, PurePosixPath

from fastapi import APIRouter, HTTPException, Request

from api_v1 import _consumer_face_m1, _nca_watermark  # noqa: E402  （公开口径，单一事实源；FACE-FIX-001 M-1 三键）
from db import get_session  # noqa: E402
from db import models as M  # noqa: E402

router = APIRouter(prefix="/api/v1/selfcheck", tags=["selfcheck"])

# 031 令 §四 标注原文（⛔ 不得省）
_PAGE_DISCLAIMER = ("本查询可证：该条记录存在于台账，且其内容与写入时一致；"
                    "台账当日形态与公开锚一致。历史各日是否被改写，"
                    "取决于每日锚是否连续可核。")

_RECHASH_SPEC = ("rec_hash = sha256('nca_id|prev_nca|action|actor|artifact_path|"
                 "sha256_8|handshake_id|data_provenance|ts') → 十六进制大写前 16 位"
                 "（空值按空串计；actor 计入哈希但不出原值，以 actor_hash 脱敏供给）")
_ANCHOR_SPEC = ("anchor_digest = sha256('date|row_count|sorted(leaf_hashes).join(\",\")')"
                " → 十六进制大写前 16 位（口径写死在当日锚件 canonicalization 字段）")

_RATE_PER_MIN = 60
_RATE_WINDOW_S = 60
_buckets: dict[str, list[float]] = {}


def _rate_limit(request: Request) -> None:
    """内存滑窗限流（60/分/IP，超限 429）。单实例口径，⛔ 不冒充分布式限流。"""
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    win = _buckets.setdefault(ip, [])
    while win and now - win[0] > _RATE_WINDOW_S:
        win.pop(0)
    if len(win) >= _RATE_PER_MIN:
        raise HTTPException(429, "RATE_LIMITED: 自查入口限流 60 次/分/IP，请稍后再试")
    win.append(now)


def _actor_hash(actor: str | None) -> str:
    """actor 脱敏值：sha256(actor) 前 8 位（小写十六进制）——⛔ 不出原值。"""
    return hashlib.sha256((actor or "").encode("utf-8")).hexdigest()[:8]


def _artifact_filename(artifact_path: str | None) -> str:
    """只给文件名，⛔ 不给目录（031 令字段 4）。"""
    if not artifact_path:
        return ""
    p = artifact_path.replace("\\", "/")
    return PurePosixPath(p).name


def _artifact_checksum(artifact_path: str | None) -> str:
    """件名脱敏（035-A2 令 · 只动呈现层）：不回台账件名原值，
    回 sha256(件名 UTF-8) 前 16 位大写——人可对原值自验，响应不留原值。"""
    name = _artifact_filename(artifact_path)
    if not name:
        return ""
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:16].upper()


def _artifact_ext(artifact_path: str | None) -> str:
    """非敏感项：扩展名（小写、无点）；无扩展名则空串（035-A2 令 §三 A-2 许给）。

    AMEND-1 收紧：返回值须匹配 ^[a-z0-9]{1,5}$，否则回空串——
    路径内嵌 ':sha1'／'rtbase=' 等内部标记时不得外泄任何子串。"""
    name = _artifact_filename(artifact_path)
    if "." not in name:
        return ""
    ext = name.rsplit(".", 1)[-1].lower()
    if len(ext) > 5 or not ext.isalnum() or not ext.isascii():
        return ""
    return ext


def _load_public_ids() -> set[str]:
    """AMEND-2：显式公开清单 → 集合。清单缺失／为空／不可读 ⟹ 空集（fail-closed 全拒）。

    极简行解析（清单形状固定：version/generated_from/ids/count），⛔ 不引第三方依赖；
    路径：env TDCA_SELFCHECK_MANIFEST 显式覆盖（只读该路径），
    缺省 gateway/docs/PUBLIC-SELFCHECK-MANIFEST.yaml。"""
    env = os.environ.get("TDCA_SELFCHECK_MANIFEST", "").strip()
    cands = [Path(env)] if env else [
        Path(__file__).resolve().parent / "docs" / "PUBLIC-SELFCHECK-MANIFEST.yaml"]
    ids: set[str] = set()
    for c in cands:
        try:
            text = c.read_text(encoding="utf-8")
        except OSError:
            continue
        in_ids = False
        for line in text.splitlines():
            if not in_ids:
                if line.strip() == "ids:":
                    in_ids = True
                continue
            s = line.strip()
            if s.startswith("- "):
                ids.add(s[2:].strip().strip("'\""))
            elif s == "" or s.startswith("#"):
                continue
            else:
                break
        break  # 取第一份可读清单
    return ids


# 服务启动即加载（模块级）；运行期测试可用可变集合替换
_PUBLIC_IDS: set[str] = _load_public_ids()


def _anchor_dir() -> Path:
    """当日锚目录：env TDCA_ANCHOR_DIR 优先；缺省探测容器/仓内常位。"""
    env = os.environ.get("TDCA_ANCHOR_DIR", "").strip()
    cands = [Path(env)] if env else []
    cands += [Path("/data/anchors"),
              Path(__file__).resolve().parents[3] / "anchors",
              Path(__file__).resolve().parent / "anchors"]
    for c in cands:
        if c.is_dir():
            return c
    return cands[0]


def _latest_anchor() -> dict | None:
    """取当日（最新一份）锚件；无锚件 ⟹ None（fail-closed，不编造）。"""
    d = _anchor_dir()
    files = sorted(d.glob("anchor-*.json")) if d.is_dir() else []
    if not files:
        return None
    try:
        return json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@router.get("/spec")
def selfcheck_spec():
    """ATTEST-SCRUB-001：白名单公开规格——只列检查项名称与公开结论。
    ⛔ 内部重算构成（含永不出字段，公开亦不可复算）、内部字段名、内部路径不公开；
    返回字段白名单（第三方核对着字段清单即可）。"""
    return _nca_watermark({
        "entry": {"record": "GET /api/v1/selfcheck/nca/{nca_id}",
                  "anchor": "GET /api/v1/selfcheck/anchor"},
        "checks": [
            {"name": "存在性自查", "entry": "GET /api/v1/selfcheck/nca/{nca_id}",
             "conclusion": "公开清单内记录可查；不存在与清单外返回统一口径，不可区分"},
            {"name": "单行一致性自查", "entry": "GET /api/v1/selfcheck/nca/{nca_id}",
             "conclusion": "响应供公开哈希字段核对；自然人标识以指纹供给，原值不出"},
            {"name": "台账级一致自查", "entry": "GET /api/v1/selfcheck/anchor",
             "conclusion": "当日锚可用时可核；锚不可用如实 503，不编造"},
        ],
        "returned_fields": ["nca_id", "action", "ts",
                            "artifact_filename_sha256_16", "artifact_ext", "sha256_8",
                            "rec_hash", "prev_hash", "detached", "detach_reason",
                            "actor_hash"],
        "not_returned": ["自然人标识原值", "凭据", "内部编号", "台账件名原值",
                         "白名单外字段（默认不返回）"],
        "rate_limit": f"{_RATE_PER_MIN}/min/IP（内存滑窗，单实例口径）",
        "page_disclaimer": _PAGE_DISCLAIMER,
        "note": ("本规格只列检查项与公开结论（ATTEST-SCRUB-001）；"
                 "内部重算构成含永不出字段，公开亦不可复算，故不公开"),
    }) | _consumer_face_m1()  # FACE-FIX-001 F-3


@router.get("/nca/{nca_id}")
def selfcheck_nca(nca_id: str, request: Request):
    """单行自查：白名单十字段；不存在或不在公开清单 ⟹ 同一分支统一 404
    （AMEND-2：清单外与不存在同码同文，不可区分；清单空 ⟹ 全拒）。"""
    _rate_limit(request)
    with get_session() as s:
        row = s.get(M.NcaChain, nca_id)
        if row is None or nca_id not in _PUBLIC_IDS:
            raise HTTPException(404, "NOT_FOUND: 该 nca_id 不存在于台账（统一 404）")
        payload = {  # ⛔ 白名单构造：不取全量再过滤
            "nca_id": row.nca_id,
            "action": row.action,
            "ts": row.ts,
            "artifact_filename_sha256_16": _artifact_checksum(row.artifact_path),
            "artifact_ext": _artifact_ext(row.artifact_path),
            "sha256_8": row.sha256_8 or "",   # 如实标注：artifact_path 之哈希，非记录哈希
            "rec_hash": row.rec_hash or "",
            "prev_hash": row.prev_hash if row.prev_hash not in (None, "") else
                         ("MISSING" if row.detached == 1 else ""),
            "detached": int(row.detached or 0),
            "detach_reason": row.detach_reason or "",
            "actor_hash": _actor_hash(row.actor),
        }
    return _nca_watermark({
        "record": payload,
        "rec_hash_spec": _RECHASH_SPEC,
        "sha256_8_note": "sha256_8 系 artifact_path 之哈希，非记录哈希（如实标注）",
        "artifact_filename_note": ("台账件名原值不入响应；artifact_filename_sha256_16 = "
                                   "sha256(件名 UTF-8) 前 16 位大写（035-A2 令脱敏）"),
        "page_disclaimer": _PAGE_DISCLAIMER,
        "note": "只读自查；⛔ 响应不含 actor 原值/凭据/内部编号/台账件名原值；"
                "⛔ 不构成对外证明（存证对外可验证性之宣称，另候明示）",
    })


@router.get("/anchor")
def selfcheck_anchor(request: Request):
    """当日锚摘要：anchor_digest 与 row_count；第三方对公开锚件复算 ⟹ 判据 3。
    无锚件 ⟹ 503 fail-closed（如实报，不编造、不冒充）。"""
    _rate_limit(request)
    anchor = _latest_anchor()
    if anchor is None:
        raise HTTPException(
            503, "ANCHOR_UNAVAILABLE: 当日锚件未生成或不可达——台账级一致暂不可核"
                 "（fail-closed，不编造；锚件落盘后自动可核）")
    return _nca_watermark({
        "anchor": {
            "date": anchor.get("date", ""),
            "row_count": anchor.get("row_count"),
            "anchor_digest": anchor.get("anchor_digest", ""),
            "leaf_count": anchor.get("leaf_count"),
            "detached_count": anchor.get("detached_count"),
            "detached_digest": anchor.get("detached_digest", ""),
            "schema_version": anchor.get("schema_version"),
        },
        "anchor_digest_spec": _ANCHOR_SPEC,
        "canonicalization": anchor.get(
            "canonicalization",
            "见锚件内 canonicalization 字段（口径写死，第三方可独立复算）"),
        "page_disclaimer": _PAGE_DISCLAIMER,
        "note": "判据 3：台账当日形态与公开锚一致 ⟸ 第三方复算 anchor_digest；"
                "历史各日须靠每日锚连续累积",
    })

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/spec/")
def empty_segment_spec_f3a():
    """FINAL3-001 段A：/spec/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/spec/ ⛔为空（FINAL3-001 段A）")


