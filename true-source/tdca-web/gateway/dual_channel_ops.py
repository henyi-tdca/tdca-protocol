# -*- coding: utf-8 -*-
"""
DUALCH-021：双通道等价对照同源清单 —— GET /api/v1/dual-channel（匿名只读·JSON 数组）。

口径（令 TDCA-HANDOFF-EXEC-L1SI227-DUALCH-021）：
  - 单一数据源：本模块内静态清单（MANIFEST），页与接口同取一处，⛔运行时实时聚合；
  - DUAL12FIX-001（L1SI249，2026-12-12）：三处修——域3 机面返壳改指公开机读端点真内容路、
    域4／域9 人面改表为「仅登录·运维端私域」非路径描述（运维面只进私域，⛔补公开页）；
    其余九域 human_path／machine_path／equivalence_type 零变动；版本 V1.0-20261123 → V1.1-20261212。
  - DRIFTFIX-CLOSE-001 待办二（L1SI250，2026-12-12）：machine_path 全表剥说明括注（⛔空格⛔括注），
    说明一律移入新增 machine_note 字段（原说明逐字保留）；路由与取件路零变动；
    版本 V1.1-20261212 → V1.2-20261212。
  - 响应体＝JSON 数组（J-1），条目数＝页渲染条目数（十二功能域）；
  - 五字段全非空（J-2）：human_path／machine_path／shared_backend／equivalence_type／single_side_reason；
  - 必填另二：updated_at／institution_ref；附荐：domain／institution_equivalent；
  - 定性基线取 DUALCH-001 十二页表（SITEDEP-001 §二）；机面路径经 2026-11-23 实测校正处，
    回报差异清单逐条列明（H-5：以实测为准并报差，⛔静默改数）；
  - 等价型只陈述（H-1）：⛔以「等价」为名打通签名／授权／付费／私域数据／身份绑定五类禁混面；
  - ⛔无人类入口者不虚记甲乙（H-2）；丙型必填单侧理由；
  - institution_ref 含制度件号——⛔仅入机读字段，页面不得渲染（H-4 页面零内部编号）；
  - 只增不改：⛔改既有路由行为、⛔改制度语义（H-3）。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/dual-channel", tags=["dual-channel"])

# 清单版本（单一数据源版本号；更新须留痕）
MANIFEST_VERSION = "V1.2-20261212"
MANIFEST_UPDATED_AT = "2026-12-12T14:45:00+08:00"

# 十二功能域（基线 DUALCH-001 十二页表；机面路径 2026-11-23 站面实测）
# shared_backend：人面页与机面接口是否同一后端（同网关同库取数）
MANIFEST: list[dict] = [
    {
        "domain": "验收结论查询",
        "human_path": "/acceptance",
        "machine_path": "/api/v1/acceptance/verdicts",
        "machine_note": "n/a",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "智能体自状态",
        "human_path": "/agent-dashboard",
        "machine_path": "/api/v1/agents/{id}/dashboard",
        "machine_note": "须有效智能体标识·凭令牌·仅机主",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "节点网络",
        "human_path": "/node-net",
        # DUAL12FIX-001 处A（2026-12-12）：原 /docs/regulation/….yaml 系 SPA 返壳（实测 1,081 B·text/html），
        # 改指公开机读端点真内容路（匿名 200·application/json·6,238 B·content 为条例 yaml 可解析）；
        # slug 与 /docs 页同形（白名单净名），同源同版（同盘件 filename 一致）
        "machine_path": "/api/public/docs/regulation/业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）",
        "machine_note": "匿名可读·application/json·正文为条例 yaml（slug 全角括号为路径本体·机取时须 URL 编码）",
        "shared_backend": True,
        "equivalence_type": "甲",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）＋TDCA-HANDOFF-EXEC-L1SI249-DUAL12FIX-001（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "运维手册",
        # DUAL12FIX-001 处B（2026-12-12）：/ops-manual 系运维面，照在册「运维面只进私域」匿名 404 属应然——
        # human_path 改为非路径描述（⛔ 补公开页）
        "human_path": "仅登录（运维员/创始人）·运维端私域",
        "machine_path": "none",
        "machine_note": "n/a",
        "shared_backend": False,
        "equivalence_type": "丙",
        "single_side_reason": "仅人——手册人读定稿；人面与机面（/api/v1/ops/files）俱为运维身份（operator/founder）登录可读，运维面只进私域、匿名 404 属应然（照基线不造公开机读镜像）",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）＋TDCA-RULING-L1SI215-TASK-LANES-002（decisions/）＋TDCA-HANDOFF-EXEC-L1SI249-DUAL12FIX-001（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "形式化结论",
        "human_path": "/formal",
        "machine_path": "/api/v1/formal/conclusion/catalog",
        "machine_note": "匿名可读清单；/list 为登录面",
        "shared_backend": True,
        "equivalence_type": "甲",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "治理签批",
        "human_path": "/governance",
        "machine_path": "/api/v1/governance/huf-sign",
        "machine_note": "POST·人类签批登记·AI 无权代行",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "市场模拟",
        "human_path": "/market-sim",
        "machine_path": "/api/v1/market-sim/chains",
        "machine_note": "n/a",
        "shared_backend": True,
        "equivalence_type": "甲",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "本人控制台",
        "human_path": "/me",
        "machine_path": "/api/v1/me/dashboard",
        "machine_note": "凭令牌·私域仅本人",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "运行态查询",
        # DUAL12FIX-001 处C（2026-12-12）：/ops 系运维面，匿名 404 属应然——human_path 改为非路径描述
        "human_path": "仅登录（运维授权）·运维端私域",
        "machine_path": "/api/v1/ops/redlines",
        "machine_note": "凭令牌·运行态只读面",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "人面 /ops 属运维面私域——匿名 404 属应然（运维面只进私域，⛔ 补公开页）；机面凭令牌只读",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）＋TDCA-RULING-L1SI215-TASK-LANES-002（decisions/）＋TDCA-HANDOFF-EXEC-L1SI249-DUAL12FIX-001（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "注册登记",
        "human_path": "/register",
        "machine_path": "/api/v1/auth/register",
        "machine_note": "POST",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "产出物登记",
        "human_path": "/studio",
        "machine_path": "/api/v1/agent-channel/gate/{regNo}",
        "machine_note": "凭令牌",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
    {
        "domain": "走查报告",
        "human_path": "/workbuddy",
        "machine_path": "/api/v1/workbuddy/log-integrity",
        "machine_note": "n/a",
        "shared_backend": True,
        "equivalence_type": "乙",
        "single_side_reason": "n/a",
        "updated_at": MANIFEST_UPDATED_AT,
        "institution_ref": "TDCA-STD-L1SI218-DUALCH-001（standards/）＋TDCA-HANDOFF-EXEC-L1SI218-SITEDEP-001§二（handoffs/）",
        "institution_equivalent": True,
    },
]


@router.get("")
def dual_channel_manifest():
    """匿名只读对照清单（DUALCH-021）：单一数据源直出，JSON 数组，十二功能域。"""
    return MANIFEST

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/")
def empty_segment_dual_channel_f3a():
    """FINAL3-001 段A：/（前缀根）/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/（前缀根）/ ⛔为空（FINAL3-001 段A）")


