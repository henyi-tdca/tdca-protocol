# -*- coding: utf-8 -*-
"""
GATEOPEN2-001（L1SI261，依 TDCA-HANDOFF-EXEC-L1SI261-GATEOPEN2-001 令）：
空段同根型（蔓延三族 execute／acceptance／delivery）——**全局**中间件。

在册定性（照 TDCA-WITNESS-EXEC-L1SI254-GATEOPENW-001 §三／§四，⛔ 本件新裁）：
  - ghost:true＋200 系公开查路由对未登记号之在册刻意语义（匿名可查为设计）⟹ ⛔ 缺陷本身；
  - 真缺陷＝空段请求被静默改写（starlette redirect_slashes 307 去尾斜杠）并因此落到
    公开查——问题在「路径被改写·调用者不知」，⛔ 在「鉴权被绕过」（⛔ 称 fail-open）；
  - 蔓延三族＝同一全局机制（空段重定向）之多处显现 ⛔ 三处独立缺陷
    ⟹ **全局处理空段**（本件），⛔ 逐端点钉码（DFACE-001 乙案逐段路由保留在册，
    本件先于路由命中，彼等对本族空段变体转为冗余、不删）。

口径：
  - 范围：仅 /api/v1/agent-channel 前缀（三族所在根；⛔ 他前缀——S-4 同类他端点停手报）；
  - 触发：前缀后路径含空段（尾斜杠形 /<seg>/ 或双斜杠 // 形）；
  - 只钉**深度一层固定段**之空段变体（钉词表＝GATE400-001 在册全集 ＋ 本令三族
    acceptance／delivery；单一真源惰性引自 agent_channel_ops._GHOST_PIN_WORDS）；
  - 动态登记号尾斜杠（/SAR-…/ → 307→公开查）为在册既有正常行为，**保留不动**
    （DFACE-001 A-3 判据 2）——故本件按「首段∈钉词表」放行动态段，⛔ 全域无差 400；
  - 所择明码＝**400**「段不合法」（令 §三-3 二择一之甲；⛔ 401——非鉴权语义）；
  - 全方法生效（GET 之外，POST /execute/ 等空段变体同断静默改写）。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

_PREFIX = "/api/v1/agent-channel"

_FIXED_CACHE: frozenset | None = None
# 本令三族之 acceptance／delivery：其裸词幽灵 200 为在册公开查语义（⛔ 改），
# 本件只钉其「空段变体」（尾斜杠／双斜杠形被静默改写落公开查之缺陷本体）。
_EXTRA_FIXED = ("acceptance", "delivery")


def _fixed_segments() -> frozenset:
    """钉词表单一真源：GATE400-001 在册全集（惰性引用，⛔ 本地第二套清单 S-1 纪律）。"""
    global _FIXED_CACHE
    if _FIXED_CACHE is None:
        from agent_channel_ops import _GHOST_PIN_WORDS  # 惰性：避 app.py 装配序耦合
        _FIXED_CACHE = frozenset(_GHOST_PIN_WORDS) | frozenset(_EXTRA_FIXED)
    return _FIXED_CACHE


class AgentChannelEmptySegmentMiddleware(BaseHTTPMiddleware):
    """GATEOPEN2-001：agent-channel 前缀固定段空段全局钉 400（⛔ 静默 307 改写落公开查）。"""

    async def dispatch(self, request: Request, call_next) -> JSONResponse:  # noqa: ANN001
        path = request.url.path
        if path.startswith(_PREFIX):
            rest = path[len(_PREFIX):]
            if rest and (rest.endswith("/") or "//" in rest):
                first = next((s for s in rest.split("/") if s), "")
                if first in _fixed_segments():
                    return JSONResponse(
                        status_code=400,
                        content={"detail":
                                 f"路径空段（段不合法）：{request.url.path} 含空段，"
                                 f"已按 GATEOPEN2-001 明示拒绝（⛔ 静默改写；"
                                 f"合法登记号查询见 /api/v1/agent-channel/{{reg_no}}）"})
        return await call_next(request)
