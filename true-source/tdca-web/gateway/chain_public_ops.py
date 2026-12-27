# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# CHAINPUB-002（L1SI252，2026-12-13）：智库治理链公开面——只读；匿名可用；
# ⛔ 改公开件内容/字段（站点侧只搬运，逐字节）；⛔ 与站侧存证链读口合并（跨链不同源）。
# =============================================================================
"""智库治理链公开面（CHAINPUB-002 段B，可选只读 API）。

GET /api/v1/audit/chain-public —— 直返公开静态件同内容（meta＋records）；
支持 since／until 按 gseq 过滤（数值段，含界）；⛔ 自造分页协议、⛔ 改字段名。

数据源：容器只读挂载 OPS_FILES_DIR/audit/chain-public.json（站点侧 ⛔ 二次加工；
版本辨识一律以 meta.records_digest_sha256 为准，文件 sha256_16 仅验传输完整性）。
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException  # noqa: E402

from api_v1 import _consumer_face_m1, _nca_watermark  # noqa: E402

router = APIRouter(prefix="/api/v1/audit", tags=["audit-chain-public"])

_GSEQ_NUM = re.compile(r"GSEQ-(\d+)")


def _load() -> dict:
    base = Path(os.environ.get("OPS_FILES_DIR", "/var/lib/tdca-ops-files"))
    p = base / "audit" / "chain-public.json"
    try:
        return json.loads(p.read_bytes())
    except FileNotFoundError:
        raise HTTPException(404, "公开面件不在位（未发布或路径异常）")
    except ValueError:
        raise HTTPException(500, "公开面件解析失败（⛔ 在线修复，报运维）")


def _gseq_num(v: str) -> int | None:
    m = _GSEQ_NUM.match((v or "").strip())
    return int(m.group(1)) if m else None


@router.get("/chain-public")
def chain_public(since: str | None = None, until: str | None = None):
    """智库治理链公开面（匿名只读）：件号、链字段与逐件哈希；since/until 按 gseq 过滤。"""
    doc = _load()
    lo = _gseq_num(since) if since else None
    hi = _gseq_num(until) if until else None
    if (since and lo is None) or (until and hi is None):
        raise HTTPException(400, "since/until 须为 GSEQ-数字 形（如 GSEQ-2936）")
    records = doc.get("records", [])
    if lo is None and hi is None:
        body = doc
    else:
        rows = [r for r in records
                if (lambda n: n is not None and (lo is None or n >= lo) and (hi is None or n <= hi))(
                    _gseq_num(r.get("gseq", "")))]
        meta = dict(doc.get("meta", {}))
        meta["records"] = len(rows)
        body = {"meta": meta, "records": rows}
    return _nca_watermark(body, nature="real") | _consumer_face_m1()
