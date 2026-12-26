# -*- coding: utf-8 -*-
"""
TDCA 统一 API 网关（前端可用性缺口修复）
聚合 5 个 FastAPI 子应用（D-2 / CSCP / Workbuddy / Translator / P3 Cross-Scene），
mount 到语义前缀——前端经单一 BASE 访问全部数据源（CP-1~6）。

路由映射:
  /nsfl/*            → D-2 并集引擎（preflight/check，CP-1）
  /api/*             → CSCP 网关（handshake/list·detail·status + nca/chain，CP-2/4/5）
  /workflow/*        → P5 Workbuddy（status，CP-6）
  /translator/*      → W4 翻译器市场（match）
  /cross-scene/*     → W3 跨场景沙盒
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

# 跨项目路径注入（与各子应用保持一致）
_ROOT = Path(__file__).resolve().parents[1]
for _sub in ("tdca-d2-union", "tdca-cscp", "tdca-workbuddy",
             "tdca-translator-market", "tdca-cross-scene"):
    _p = _ROOT / _sub
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# noqa 理由（E402×6）：sys.path 前置手术完成后方可导入（L1SI211-CI-SHADOW-001 遮蔽规避，导入序即语义，上移将破）
from fastapi import FastAPI  # noqa: E402

from nsfl_union.api import app as d2_app  # noqa: E402
from cscp_gateway.gateway import app as cscp_app  # noqa: E402
from workbuddy.api import app as wb_app  # noqa: E402
from translator_market.api import app as tm_app  # noqa: E402

# L1SI211-CI-SHADOW-001：四子应用导入链会在 sys.path 头部累计插入数十条路径，
# CI 全量 PYTHONPATH（set 序，父级含 tools/cross-scene 同名包）把本五目录推到
# 遮蔽位之后，致 cross_scene 命中无 p3_api 的同名包（收集期 49 模块全红，实证）。
# 用前重置顶：移除后插 0，确保自用包先于 PYTHONPATH 命中。不改导入语义与端点契约。
for _sub in ("tdca-d2-union", "tdca-cscp", "tdca-workbuddy",
             "tdca-translator-market", "tdca-cross-scene"):
    _p = _ROOT / _sub
    if _p.is_dir():
        _s = str(_p)
        if _s in sys.path:
            sys.path.remove(_s)
        sys.path.insert(0, _s)

from cross_scene.p3_api import app as p3_app  # noqa: E402

# B-3: 统一后端体系——纳入 tdca-bridge（原 :8080）端点，前端统一走 gateway :8100
# bridge 端点带 /api 前缀（/api/search /api/edu/* /api/agents /api/health 等），include_router 保留原路径
_BRIDGE_DIR = _ROOT / "tdca-bridge"
if _BRIDGE_DIR.is_dir() and str(_BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(_BRIDGE_DIR))

@asynccontextmanager
async def _lifespan(_app):
    # NCA-ATOMIC 辅改 B：服务启动即对现有 prev_nca 计数打内存基线快照
    # （告警「只报新增」基线差口径；不入库、不建表；快照失败首写惰性回退）
    from api_v1 import init_nca_fork_baseline
    init_nca_fork_baseline()
    # T-037 任务 C：超期升档扫掠（服务内定时，⛔ 不入请求径；写口只许置永久）
    import asyncio
    from agent_channel_ops import _prs_sweep_loop
    _sweep_task = asyncio.create_task(_prs_sweep_loop())
    try:
        yield
    finally:
        _sweep_task.cancel()


app = FastAPI(title="TDCA Unified API Gateway", version="V1.0",
              description="5CC 阶段 1 统一网关：聚合 D-2 / CSCP / Workbuddy / Translator / P3 + bridge",
              lifespan=_lifespan)

# L1SI153-ERROR-CODE-001 段一：拒绝类响应统一挂码（全局 handler 仅增设 code 字段；
# ⛔ 不改状态码/文案/判定分支；归簇见 error_codes.py）
from fastapi.exceptions import RequestValidationError  # noqa: E402
from starlette.exceptions import HTTPException as _StarletteHTTPException  # noqa: E402
from error_codes import (tdca_http_exception_handler,  # noqa: E402
                         tdca_validation_exception_handler)
app.add_exception_handler(_StarletteHTTPException, tdca_http_exception_handler)
app.add_exception_handler(RequestValidationError, tdca_validation_exception_handler)

# bridge 挂载必须在 app 创建之后（修复：原位置在 app 定义前，NameError 被 except 静默吞掉导致 bridge 全 404）
try:
    from main import app as bridge_app  # tdca-bridge（惰性引擎：RAG 缺失时端点 503 不崩溃）
    app.include_router(bridge_app.router)
except Exception:  # pragma: no cover — bridge 不可用时网关其余路由不受影响
    bridge_app = None

# B-4: 网关鉴权（默认宽松，TDCA_GATEWAY_AUTH=1 启用——写操作/治理路径须 TDCA-CRT token）
from auth import TDCAGatewayAuthMiddleware  # noqa: E402
app.add_middleware(TDCAGatewayAuthMiddleware)

# CACHECOND-001（L1SI260）：匿名只读公开面缓存口径＋条件请求（ETag/304）。
# 后注册者在 Starlette 栈外层——只读头逻辑，先于鉴权无碍（公开 GET 本就豁免）。
from public_cache_middleware import PublicCacheMiddleware  # noqa: E402
app.add_middleware(PublicCacheMiddleware)

# GATEOPEN2-001（L1SI261）：空段同根型（execute/acceptance/delivery）全局中间件——
# 固定段空段变体（尾斜杠/双斜杠）明示 400，⛔ 静默 307 改写落公开查；动态登记号
# 尾斜杠（/SAR-…/ → 公开查）在册语义保留。范围仅 agent-channel 前缀（S-4 他端点另报）。
from empty_segment_middleware import AgentChannelEmptySegmentMiddleware  # noqa: E402
app.add_middleware(AgentChannelEmptySegmentMiddleware)

# B-5: WebSocket 实时端点（前端实时观测通道：handshake/tax_mou/notifier/audit）
from ws_events import router as ws_router  # noqa: E402
app.include_router(ws_router)

# A 类: API 面包装层（/api/v1/*，纯 Python FROZEN 库薄包装——首页/税收/市场/沙盒/学院/审计/治理/通知机/集群）
from api_v1 import router as api_v1_router  # noqa: E402
app.include_router(api_v1_router)
from me_ops import router as me_ops_router  # noqa: E402
app.include_router(me_ops_router)

# L1SI214-CONSOLE-A2-001: 任免私域管理员（/api/v1/me/privilege-admin/appoint|revoke——
# 两把锁：本人真身＋权属 owner_ref；越他域一律 404 同码；域内授权关系落在册面板件，
# 留痕调既有 audit_privilege_admin_change 落既有 nca_chain；⛔ 第二套私域体系、⛔ 角色枚举）
from me_privilege_admin_ops import router as me_privilege_admin_router  # noqa: E402
app.include_router(me_privilege_admin_router)

# A-12: P1 WorkBuddy 上站（/api/v1/workbuddy/*——会话鉴权 + DB 持久化 + NCA 落链；不改 FROZEN 子应用）
from workbuddy_ops import router as workbuddy_ops_router  # noqa: E402
app.include_router(workbuddy_ops_router)

# A-13: P2 集群编排 + 准入闸门（/api/v1/cluster/*——授权件四要件机验 + 配置类调用闸门 + 谱系账本）
from cluster_ops import router as cluster_ops_router  # noqa: E402
app.include_router(cluster_ops_router)

# A-14: P3 形式化与实验线结论入站（/api/v1/formal/*——只做结论面；入站 ≠ 入主仓 ≠ 对外）
from formal_ops import router as formal_ops_router  # noqa: E402
app.include_router(formal_ops_router)

# A-15: P4 工具货架（/api/v1/toolshelf/*——工具/模板目录；配置类须过准入闸门）
from toolshelf_ops import router as toolshelf_ops_router  # noqa: E402
app.include_router(toolshelf_ops_router)

# A-16: P5 CI 手动触发入口（/api/v1/ci/*——lake build＋core-go＋网关回归；绿灯徽章入 P3 页面）
from ci_ops import router as ci_ops_router  # noqa: E402
app.include_router(ci_ops_router)

# A-17: P6 模拟外部锚与版权事件（/api/v1/anchor/*——三锚 SIMULATED 硬标注；权属登记事件落 NCA 链）
from anchor_ops import router as anchor_ops_router  # noqa: E402
app.include_router(anchor_ops_router)

# DUALCH-021：双通道等价对照同源清单（/api/v1/dual-channel——匿名只读 JSON 数组；单一数据源直出）
from dual_channel_ops import router as dual_channel_ops_router  # noqa: E402
app.include_router(dual_channel_ops_router)

# B1-001：三态可读面（/api/v1/three-state/{negative-space|sandbox|positive-space}——匿名只读；
# 单一数据源 three_state_data.py；负空间十五格/沙盒四维/正空间认读对存证；令 TDCA-HANDOFF-EXEC-L1SI228-B1-001）
from three_state_ops import router as three_state_ops_router  # noqa: E402
app.include_router(three_state_ops_router)

# SITESTATE-002 D 段：站点状态面三态只读端点（/api/v1/state/{asset|event|anchor}——匿名只读；
# ⭐ 端点登记凭据 TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002 §二之三（在册不另建仓内端点表）⭐；
# space 推导与三态映射照该件 §二，fail-closed 503 照 DESIGN-L1SI237-STATEFACE-001 §二之三）
from state_ops import router as state_ops_router  # noqa: E402
app.include_router(state_ops_router)

# AUDIT-ANCHOR-001：账本锚点内部面（/api/v1/audit/anchors*——⛔ 对外暴露：仅当内部环境显式置旗才挂载；
# 规格 TDCA-SPEC-AUDIT-ANCHOR-001 V1.0-FROZEN-INTERNAL；生产实例不置旗 ⟹ 路由不存在（404），非 401 泄露存在性）
import os as _os  # noqa: E402
if _os.environ.get("TDCA_AUDIT_ANCHOR_INTERNAL") == "1":
    from ledger_anchor_ops import router as audit_anchor_router  # noqa: E402
    app.include_router(audit_anchor_router)

# VERIFYFACE-001 项1（L1SI250，2026-12-12）：NCA 公开查询/复算入口（只读；匿名可用）
from nca_public_ops import router as nca_public_router  # noqa: E402
app.include_router(nca_public_router)

# CHAINPUB-002（L1SI252，2026-12-13）：智库治理链公开面只读 API（跨链不同源，⛔ 与站侧 NCA 读口合并）
from chain_public_ops import router as chain_public_router  # noqa: E402
app.include_router(chain_public_router)

# 制度基线运行态观测：只读投影端点（匿名只读白名单字段；状态由数据实时算得）
from governance_baseline_ops import router as governance_baseline_router  # noqa: E402
app.include_router(governance_baseline_router)

# A-18: P7 站点运维端（/api/v1/ops/*——红线八项分类器；触碰升 DCD；上线 NCA 存证＋对账可回滚）
from ops_ops import router as ops_ops_router  # noqa: E402
app.include_router(ops_ops_router)

# 乙案 P2: 运维每日日志（/api/v1/ops/logs/*——V-1~V-8 服务端校验；红点+连续未填入 P7 工单池；CSV 导出）
from ops_logs_ops import router as ops_logs_ops_router  # noqa: E402
app.include_router(ops_logs_ops_router)

# L1SI218-OPSACCEPT-001-001 验收记录私域面（运维栏目机面：全量列表；登录或机面 O-1 授权）[在役热修件·仓未收·DEPLOY-001保留]
from ops_acceptance_records_ops import router as ops_acceptance_records_router  # noqa: E402
app.include_router(ops_acceptance_records_router)


# 手册接口化（INACCOUNT-DEPLOY 块 2）: /api/v1/ops/files/*——在册七件按角色出件；
# 撤 /ops/files/ 静态门后唯一取件口（白名单防穿越；md→text/markdown；容器内只读挂载）
from ops_files_ops import router as ops_files_ops_router  # noqa: E402
from fuse_bcast_ops import router as fuse_bcast_router  # noqa: E402
app.include_router(ops_files_ops_router)
app.include_router(fuse_bcast_router)

# A-19: P8a 权属登记管理（/api/v1/ownership/*——登记／变更／注销／查询；四条不公开负空间 fail-closed）
from ownership_ops import router as ownership_ops_router  # noqa: E402
app.include_router(ownership_ops_router)

# A-20: P9 规范索引区（/api/v1/regulations/*——只列名目与索引入口；版本读件内不硬编码）
from regulations_ops import router as regulations_ops_router  # noqa: E402
app.include_router(regulations_ops_router)

# A-21: P9 配置权市场沙盒最小链（/api/v1/market-sim/*——发布→准入→撮合→结算；SIMULATED＋NCA 留痕）
from market_sim_ops import router as market_sim_ops_router  # noqa: E402
app.include_router(market_sim_ops_router)

# A-22: 内容区文库（/api/v1/library/*——whitepapers/papers/cop-library 只读面；family 闭集；登录 DID）
from library_ops import router as library_ops_router  # noqa: E402
app.include_router(library_ops_router)

# GENESIS-007: 内部权属登记（建设期）公域匿名只读面（/api/public/registrations/*；三组字+双向两行；四条扫描）
from registrations_public_ops import router as registrations_public_ops_router  # noqa: E402
app.include_router(registrations_public_ops_router)

# A-23: 公告栏（/api/v1/announcements/*——对外公告区；公开读；发布须 operator/founder 且经创始人明示；NCA 存证）
from announcements_ops import router as announcements_ops_router  # noqa: E402
app.include_router(announcements_ops_router)

# B-7 线索池（UXWRITE-B7KICK-001，判据照 POOL-001）：公开提交口（低门槛可收·每条必带
# 「未认定」·端内限流 10/分 200/日）＋公开条数面＋运维面（认定/软清/五要素留痕）。
# 与 B-5 模拟写端点隔离（/lab 零留存不入池）；池 ≠ 链，升链须另件。
from clue_pool_ops import router as clue_pool_router  # noqa: E402
app.include_router(clue_pool_router)
from clue_pool_ops import ops_router as clue_pool_ops_router  # noqa: E402
app.include_router(clue_pool_ops_router)

# A-24: P8b 授权登记管理（/api/v1/authorization/*——登记／变更／注销／查询／操作＋公开查四字段；
# 四要件缺一即拒；四条不公开负空间 fail-closed；签名须本人、智能体不代持代填）
from authorization_ops import router as authorization_ops_router  # noqa: E402
app.include_router(authorization_ops_router)

# L1SI193-B1-001: C1 授权配置面板（/api/v1/authorization/draft|sign|revoke＋GET /{auth_id} 公开读；
# 五操作八字段四要件·本人签署·五态机·可靠性九项；与 P8b 分立并存，⛔ 不改其逻辑与文案；
# 本件挂载须在 authorization_ops 之后——GET /{auth_id} 兜底不得抢既有字面路由）
from authorization_panel_ops import router as authorization_panel_router  # noqa: E402
app.include_router(authorization_panel_router)

# L1SI195-B1-001: C2 交付清单（/api/v1/delivery/manifest|items|confirm＋GET /{delivery_id} 公开读；
# 逐件哈希必填·auth_id 闸·四态机·可靠性九项；存储＝/data/delivery JSON 仓（⛔ 不改库表 S-3）；
# ⛔ 不含部署）
from delivery_ops import router as delivery_ops_router  # noqa: E402
app.include_router(delivery_ops_router)

# L1SI195-B1-001: C3 验收记录（/api/v1/acceptance/standard|verdict|rectify＋GET /{acceptance_id} 公开读；
# 标准事前登记·逐条结论须对应事前标准·整改复判·passed 只显「可结算」（⛔ 接结算 S-4）；
# 存储＝/data/acceptance JSON 仓；⛔ 不含部署）
# L1SI218-ACCTABLE-001（乙路·账不动）：验收结论三支端点——公示四字段（匿名）／
# 私域全列（会话或O-1）／登记口（谁判谁登·key guard fail-closed）
# ROUTEORDER-001：必须先于 acceptance_ops 注册——其 /{acceptance_id} 动态段会吞 /verdicts
from verdicts_ops import public_router as verdicts_public_router  # noqa: E402
from verdicts_ops import ops_router as verdicts_ops_router  # noqa: E402
app.include_router(verdicts_public_router)
app.include_router(verdicts_ops_router)

from acceptance_ops import router as acceptance_ops_router  # noqa: E402
app.include_router(acceptance_ops_router)

from delegation_pub_ops import router as delegation_pub_router  # noqa: E402
app.include_router(delegation_pub_router)

# HUMANWRITE A 档：人类签署／裁决与本人确认共用私域骨架（独立私有库；不动 P0-2 条件卡与授权实现）
from human_sign_ops import router as human_sign_router  # noqa: E402
app.include_router(human_sign_router)


# A-25: 配置权市场「管理」面（/api/v1/market-admin/*——挂出／查询／状态变更／下架；
# 先有成件＋四要件合取闸门（例外仅沙盒演练）；限权属登记人本人；下架不溯及授权件；
# 公开面四字段；每操作落 NCA＋事件双留痕）
from market_admin_ops import router as market_admin_ops_router  # noqa: E402
app.include_router(market_admin_ops_router)

# A-26: 智能体通道 批1 身份与登记（/api/v1/agent-channel/*——登记即创建·未登记显幽灵态；
# 主体/执行体二分；登记号为智能体侧标识（⛔ 非 TDID）；fail-closed 六步总闸；
# 凭据只存指纹·人类会话内签发·锚无效不发令牌；草案五表只读不动）
from agent_channel_ops import router as agent_channel_ops_router  # noqa: E402
app.include_router(agent_channel_ops_router)

# A-28: 智能体通道 对外补齐 B（L1SI166-CHANNEL-GAP-001 项 B——转正令牌：与身份凭据族
# 物理分离（独立表/独立 SPT- 前缀）；只存 sha256 指纹；签发即轮换·吊销即时；
# 人类会话内签发＋沙盒签批四要件（人/时/物/意）＋出盒判据达标；⛔ 名称不得用「执行令牌」）
from agent_channel_promo_ops import router as agent_channel_promo_router  # noqa: E402
app.include_router(agent_channel_promo_router)

# STATUSPANE-001：状态面「协作交付」只读端点（纯增面；值源＝台账件
# gateway/data/collab_deliveries.json，由智库侧登记器生成后交付，执行侧⛔自建⛔自填值）
from collab_ops import router as collab_ops_router  # noqa: E402
app.include_router(collab_ops_router)

# A-29: 智能体通道 对外补齐 C（L1SI166-CHANNEL-GAP-001 项 C——效用保金：四态事件账
# paid/frozen/confiscated/refunded；有效额＝Σ押付−Σ没收−Σ退还，冻结单列不减；没收权在
# founder 人类裁决且入保险金池；金额 MOU 折算；进沙盒须先押付有效保金——fail-closed 闸
# 读配置 TDCA_UTILITY_DEPOSIT_MIN_MOU，缺省即关闭；与六步硬序同向叠加、⛔ 不造旁路）
from agent_channel_deposit_ops import router as agent_channel_deposit_router  # noqa: E402
app.include_router(agent_channel_deposit_router)

# A-30: 智能体通道 对外补齐 D（L1SI166-CHANNEL-GAP-001 项 D——履约保证保险挂接：
# 保单登记＋转正前置 fail-closed［无有效保单拒转正］＋漏洞损失申报入口落 NCA
# ［状态 INSURED 照在册保险规则］；⛔ 不改 channel_type，转正只作事件记录）
from agent_channel_insurance_ops import router as agent_channel_insurance_router  # noqa: E402
app.include_router(agent_channel_insurance_router)

# A-27: 公开只读制度件取得面（丙案 · L1SI151-PUBLIC-ROUTE-001——/api/public/docs/* 匿名只读
# 已入站公开件；只读容器件单一事实源；fail-closed；旧 /api/site/docs 为同一实现之别名）
from public_docs_ops import router as public_docs_router  # noqa: E402
app.include_router(public_docs_router)
from public_docs_ops import alias_router as public_docs_alias_router  # noqa: E402
app.include_router(public_docs_alias_router)

# 合规检查对外公开只读查询面（CCHKAPP-OUT-001：规则清单／单条规则／检查结果与报告口径；
# 匿名只读＋公开面在册限流；正式免责句与「检查不等于裁定」；不开在线检查提交）
from public_cchk_ops import router as public_cchk_router  # noqa: E402
app.include_router(public_cchk_router)

# A-?: 知识图谱公开只读面（L1SI211-KG-SITE-001——/kg/v1/* 静态包四件直取＋
# /api/v1/kg/* nodes/node/subgraph/edges 四条只读接口；匿名可读⛔登录墙；
# 件即容器只读文件单一事实源；容器无 PyYAML 故依赖-free 解析；⛔改包内内容）
from kg_ops import router as kg_ops_router  # noqa: E402
app.include_router(kg_ops_router)

# A-29: 批3「门与闸」A块·缔约审核（L1SI176-B3-GATE-001——/api/site/join/list 评审只读队列；
# 审核身份双通道 fail-closed；⛔ 不返回凭据值；前端契约冻结照 /review 页现状）
from join_ops import router as join_ops_router  # noqa: E402
app.include_router(join_ops_router)

# A-28: 存证公开自查入口 M1″（/api/v1/selfcheck/*——只读匿名白名单十字段；rec_hash 可真验；
# 031 令：⛔ 不含部署、⛔ 不出 actor 原值、⛔ 不做列表接口防枚举、限流 60/分/IP）
from selfcheck_ops import router as selfcheck_ops_router  # noqa: E402
app.include_router(selfcheck_ops_router)

# include_router 保留各子应用原路径（避免 mount 前缀叠加），前端仅需切换 BASE
app.include_router(d2_app.router)        # /nsfl/preflight/check（CP-1）
app.include_router(cscp_app.router)      # /handshake/* + /nca/chain（CP-2/4/5）
app.include_router(wb_app.router)        # /workflow/*（CP-6）
app.include_router(tm_app.router)        # /translator/*
app.include_router(p3_app.router)        # /cross-scene/*


@app.get("/health")
def health() -> dict:
    routes = ["/nsfl", "/handshake", "/workflow", "/translator", "/cross-scene"]
    if bridge_app is not None:
        routes.append("/api（bridge：search/edu/agents/health）")
    return {"status": "OK", "gateway": "TDCA-Unified-API-V1.0",
            "routes": routes,
            # FACE-FIX-001 F-4：本端点为存活探针、未达 M-1 标准信封，自陈过渡态
            "conformance": "pending-migration"}


# =====================================================================
# M4 一体化部署：前端 dist 静态托管 + SPA 回退（同源，免 CORS）
# 环境变量 TDCA_STATIC_DIR 指定 dist 目录；缺省自动探测 ../tdca-frontend/dist
# 目录不存在则不挂载（纯 API 模式，向后兼容既有 46 测试）
# =====================================================================
class _SPAStaticFiles(__import__("starlette.staticfiles", fromlist=["StaticFiles"]).StaticFiles):
    """SPA 回退：未命中文件且非 API 路径 → 回退 index.html（前端 15 路由客户端分发）。"""

    async def get_response(self, path: str, scope):  # noqa: ANN001
        from starlette.exceptions import HTTPException as StarletteHTTPException
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                # ⭐ API 面不兜底：未命中即 404（GSEQ-5372／5374）
                if str(scope.get("path", "")).startswith("/api"):
                    raise
                return await super().get_response("index.html", scope)
            raise


def _mount_frontend() -> None:
    import os as _os
    static_dir = _os.environ.get("TDCA_STATIC_DIR", "")
    if not static_dir:
        candidate = _Path(__file__).resolve().parent.parent / "tdca-frontend" / "dist"
        static_dir = str(candidate) if candidate.is_dir() else ""
    if static_dir and _Path(static_dir).is_dir():
        app.mount("/", _SPAStaticFiles(directory=static_dir, html=True), name="frontend")


# A-30: 「用」组 U-1 素材上传（L1SI181-USE-U1-001——POST /api/v1/use/upload 单文件直传
# ＋GET /use/upload/{id} 回读；登录归属、哈希防重幂等、十类受理五类拒收（人话理由）、
# 逐件留痕落链；⛔ 匿名不可传、⛔ 无 multipart 新依赖（直读报文）、⛔ 不含文件正文入库）
from upload_ops import router as upload_ops_router  # noqa: E402
app.include_router(upload_ops_router)


# L1SI235-DEPS-ALIGN-001 复跑挂载（DDL-ALIGN-002 块A 前置·-674 三件套之第 3 件）：
# tdca-site API 面（/api/site/*——缔约双通道/计量/积分/周讯/名录/docs 族）。
# 码与 nsfl_config 由 compose 只读挂载注入 /app/tdca-site/gateway；idempotency_ops
# 的 fp 版已在 main 树（!6xx 合并）。挂载缺失时不拖垮主网关（同 bridge 范式）。
_SITE_GATEWAY_DIR = "/app/tdca-site/gateway"
if _os.path.isdir(_SITE_GATEWAY_DIR) and _SITE_GATEWAY_DIR not in sys.path:
    sys.path.insert(0, _SITE_GATEWAY_DIR)

try:
    from tdca_site_routes import router as site_router  # noqa: E402
    app.include_router(site_router, prefix="/api/site")
except Exception:  # pragma: no cover — site 挂载缺失时网关其余路由不受影响
    site_router = None

try:
    from pathlib import Path as _Path
    _mount_frontend()
except Exception:
    pass  # 静态托管为可选增强，失败不阻塞 API 服务
