# -*- coding: utf-8 -*-
"""
CACHECOND-001（L1SI260，依 TDCA-HANDOFF-EXEC-L1SI260-CACHECOND-001 令）：
站点匿名只读公开接口——显式缓存口径 ＋ 条件请求中间件（ETag／Cache-Control／304）。

范围（逐端点清单，与令 §二一致；⛔ 涉写面 ⛔ 涉会话面一律不匹配）：
  - GET /api/v1/announcements/list
  - GET /api/v1/library/families（匿名十二族分面；双模分面 → Vary: Authorization）
  - GET /api/v1/library/paper/catalog
  - GET /api/v1/library/{open_family} 与 /{open_family}/{slug}
    （open_family 单一真源＝library_ops._OPEN_FAMILIES，惰性引用，
    ⛔ 本地第二套清单——同令 §四 S-1 先例纪律）
  - GET /api/v1/market-admin/public/listings 与 /public/listings/{listing_id}

口径：
  - Cache-Control: public, max-age=60, must-revalidate（短 TTL＋必重验证；
    ⛔ 长 TTL 令中间层长期返旧——令硬约束 2；时长可用 TDCA_PUBLIC_CACHE_MAX_AGE 拨）
  - ETag：内容派生——响应 JSON 去生成时字段 ts（既有 _nca_watermark 信封逐秒
    漂移键）后规范化序列化之 sha256 前 32 位强比较。数据未变则 304 跨请求
    稳定成立；ts 漂移不击穿条件请求。
  - If-None-Match（弱比较 W/ 与 * 通配）→ 未变更回 304（携 ETag＋Cache-Control）。
  - ⛔ 不设 Last-Modified：本面无可靠资源修改时刻可派生，强设即伪口径；
    「时点头可读」由响应体既有 ts 字段承担（令表项 4「既有 ts 字段保持」）。
  - 只加响应头与条件请求逻辑：⛔ 动业务字段／返回结构；仅 200 成功响应挂头
    （400/401/404/410、301 别名跳转、写面一律不碰）；⛔ 关 X-Robots-Tag
    既有口径（本中间件不涉及该头，照守）。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import hashlib
import json
import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

_MAX_AGE = int(os.environ.get("TDCA_PUBLIC_CACHE_MAX_AGE", "60"))
_CACHE_CONTROL = f"public, max-age={_MAX_AGE}, must-revalidate"

# 精确公开路径（静态口径：内容不随会话分面）
_EXACT_STATIC = (
    "/api/v1/announcements/list",
    "/api/v1/library/paper/catalog",
)

# 双模分面（匿名／会话两个内容变体）——必须 Vary: Authorization 防共享缓存串包
_VARY_AUTH_EXACT = (
    "/api/v1/library/families",
)

_LIB_PREFIX = "/api/v1/library/"
_MKT_PUBLIC = "/api/v1/market-admin/public/listings"

_OPEN_FAMILIES_CACHE: tuple | None = None


def _open_families() -> tuple:
    """匿名开放族闭集单一真源（library_ops._OPEN_FAMILIES，惰性引用并缓存）。"""
    global _OPEN_FAMILIES_CACHE
    if _OPEN_FAMILIES_CACHE is None:
        from library_ops import _OPEN_FAMILIES  # 惰性：避 app.py 装配序耦合
        _OPEN_FAMILIES_CACHE = tuple(_OPEN_FAMILIES)
    return _OPEN_FAMILIES_CACHE


def _policy(path: str) -> str | None:
    """路由 → 缓存口径：'static' / 'vary-auth' / None（不挂头）。

    只匹配匿名只读公开面；闭族／weekly（410）／尾斜杠空段（400）／写面
    一律 None——那些路径的响应本就不进本中间件挂头分支。
    """
    if path in _EXACT_STATIC:
        return "static"
    if path in _VARY_AUTH_EXACT:
        return "vary-auth"
    if path.startswith(_LIB_PREFIX):
        segs = path[len(_LIB_PREFIX):].split("/")
        if len(segs) in (1, 2) and all(segs) and segs[0] in _open_families():
            return "static"
        return None
    if path == _MKT_PUBLIC:
        return "static"
    if path.startswith(_MKT_PUBLIC + "/"):
        tail = path[len(_MKT_PUBLIC) + 1:]
        return "static" if tail and "/" not in tail else None
    return None


def _etag_for(body: bytes) -> str:
    """内容派生 ETag：JSON 体去生成时字段 ts 后规范化序列化哈希（强比较本体）。"""
    canon = body
    try:
        obj = json.loads(body)
    except Exception:
        obj = None
    if isinstance(obj, dict) and "ts" in obj:
        obj.pop("ts")  # 生成时字段：非数据时点，剔之使「数据未变→304」跨请求稳定
        canon = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return '"' + hashlib.sha256(canon).hexdigest()[:32] + '"'


def _if_none_match_hit(header_value: str, etag: str) -> bool:
    """If-None-Match 弱比较（RFC 9110 §13.1.2）：W/ 前缀与 * 通配。"""
    core = etag.strip('"')
    for raw in header_value.split(","):
        t = raw.strip()
        if not t:
            continue
        if t == "*":
            return True
        if t.startswith(("W/", "w/")):
            t = t[2:].strip()
        if t.strip('"') == core:
            return True
    return False


class PublicCacheMiddleware(BaseHTTPMiddleware):
    """CACHECOND-001 公开只读面缓存口径＋条件请求（仅 200 GET 公开路径挂头）。"""

    async def dispatch(self, request: Request, call_next) -> Response:  # noqa: ANN001
        if request.method != "GET":
            return await call_next(request)
        policy = _policy(request.url.path)
        if policy is None:
            return await call_next(request)
        response = await call_next(request)
        if response.status_code != 200:
            return response
        body = b"".join([chunk async for chunk in response.body_iterator])
        etag = _etag_for(body)
        headers = dict(response.headers)
        headers["Cache-Control"] = _CACHE_CONTROL
        headers["ETag"] = etag
        if policy == "vary-auth":
            prev = response.headers.get("vary")
            headers["Vary"] = f"{prev}, Authorization" if prev else "Authorization"
        inm = request.headers.get("if-none-match", "")
        if inm and _if_none_match_hit(inm, etag):
            r304 = {"ETag": etag, "Cache-Control": _CACHE_CONTROL}
            if policy == "vary-auth":
                r304["Vary"] = headers["Vary"]
            return Response(status_code=304, headers=r304)
        return Response(content=body, status_code=200, headers=headers,
                        media_type=response.media_type,
                        background=response.background)
