# -*- coding: utf-8 -*-
"""
公开只读制度件取得面（丙案 · L1SI151-PUBLIC-ROUTE-001）。

口径（入站判据 P-1~P-5之前置 · TDCA-RULING-SITE-INGEST-DEFINITION-001）：
  - 入站＝公网可取得件：本面即「可发现（P-1）＋可取得（P-2）」之公开承载面；
  - 匿名只读：仅 GET；写方法一律不开放（未定义即 405 fail-closed）；
  - 只列已入站公开件：以在册公开清单为准（regulation 53 · whitepapers 2 · papers 28 · L1SI154-010 扩面＋L1SI201-PAPER-WL-BACKFILL-001 回灌），
    ⛔ 未入站件不出现、⛔ 乙类存证件永不出现（fail-closed：越界取件 404，
    ⛔ 不借 404/200 之差泄露在仓与否之外的信息——统一 404）；
  - 单一事实源：件即容器内只读文件（docs/regulations/），sha256 由文件现算，
    ⛔ 不另建库表副本、⛔ 不双源各算；
  - 不带私域：⛔ 内部编号（件内若残留编号属内容本身，照实返回——入站核验另扫）、
    ⛔ 运维字段、⛔ 他人数据、⛔ 计量与额度；
  - 限流：60 次/分/IP（滑动窗口，防枚举）；
  - 别名：旧 /api/site/docs/* 指向同一实现（⛔ 不双实现），仅为前端不改。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import hashlib
import os
import re
import threading
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from error_codes import with_code  # L1SI153 段一：拒绝体仅增设 code 字段
from reg_docs_manifest import REG_DOCS as _REG_DOCS_SRC  # SINGSRC-001 唯一源
# NOTICEFAM-001（GSEQ-9943）：源层分类派生——制度族取 class:regulation（86）、
# notice 族取 class:notice（5），唯一源内派生（⛔ 端点层各自再算）。
from reg_docs_manifest import REGULATION_DOCS as _REGULATION_DOCS_SRC
from reg_docs_manifest import NOTICE_DOCS as _NOTICE_DOCS_SRC
from reg_docs_manifest import REG_DOC_STATUS as _REG_DOC_STATUS_SRC  # STATUSFIELDS-001 生效态唯一源
from api_v1 import _consumer_face_m1  # noqa: E402

router = APIRouter(prefix="/api/public", tags=["public-docs"])
# 别名路由：与主路由同一实现（同一处理函数），仅为前端不改（施工令 §二）
alias_router = APIRouter(prefix="/api/site", tags=["public-docs-alias"])

# ---------------------------------------------------------------------
# 在册公开清单（regulation 53／whitepapers 2／papers 28 · L1SI154-010 扩面 + L1SI154-028 九件 + L1SI155-INGEST-002 十六件 + L1SI164-NCA 三件 + L1SI180-TERMS-004/005 三件 + L1SI181-REG-NODE-ACCESS-PUB-001 节点条例两件 + L1SI193-PAPER-001 三件）
# 原「乙类 2 件（签批记录／生效注记）不得列入」经 L1SI180-TERMS-001 入站批 2 改写零命中、TERMS-004 放行、TERMS-005 甲案（创始人逐字）解除；
# 更新本清单须另有在册依据（入站批次放行件），⛔ 不得随代码静默扩面。
# ---------------------------------------------------------------------
_FAMILY = "regulation"  # 默认族：裸 /api/public/docs 兼容行为（仍列 regulation）
# L1SI154-010：多族承载——族 → 容器内目录（/docs/<dir>，只读挂载）
_FAMILY_DIRS = {"regulation": "regulations", "whitepapers": "whitepapers", "papers": "papers", "cop-library": "cop-library", "help": "help",
    # L1SI192-OPSGUIDE-003 步3①（依据链：SPEC-L1SI192-OPSGUIDE-001 §三「族名与源目录一对一」→ HANDOFF-EXEC-L1SI192-OPSGUIDE-003 §二 步3；非静默扩面）：
    # 「操作指引」族立族——源目录 docs/ops-guides/；放行令明示仅此一族
    "ops-guides": "ops-guides",
    # TDCA-HANDOFF-EXEC-L1SI234-ADAPTPUB-001 §一（依据链：TDCA-RULING-L1SI234-FOURITEM-001 第2项按丙
    # ＋创始人本框逐字「挂到站上供人自助下载——放在所有权市场栏目，作为入口接入只读文件」；非静默扩面）：
    # 「接入适配包」族立族——源目录 docs/adapt/（18 件对外净名版，人读 6＋机读 12）
    "adapt": "adapt",
    # NOTICEFAM-001（L1SI242，GSEQ-9943）：「说明与通知」族立族——源目录仍为
    # docs/regulations/（另编非撤除·五件 physically 未移；⛔ 移文件 A-1）
    "notice": "regulations",
    # LAWFACE-001-AMEND-1（L1SI245，2026-12-08，依 TDCA-HANDOFF-EXEC-L1SI245-LAWFACE-001
    # ＋AMEND-1 V1.1·来处 TDCA-RULING-L1SI245-PUBFACE-SCOPE-002「术语与法律本就要公开」）：
    # 「法律原文」「适用说明」「术语」三族本面立族——源目录 docs/laws、docs/law-notes、
    # docs/terms；库面已匿名开放之三族同件同字节对齐（laws 3／law-notes 5／terms 1）。
    "laws": "laws",
    "law-notes": "law-notes",
    "terms": "terms",
    # EXT2INGEST-001（2026-12-09，依智库侧补投件「EXT2INGEST-原文素材-两件」
    # ＋执行侧 -886 停手报解除停手；非静默扩面，依据链如上）：
    # 「外部规则」族立族——源目录 docs/ext-rules/（甲＝指导性案例三件裁判要点摘录·⛔完整文书；
    # 乙＝工信厅信管函〔2026〕459号通知全文）；净名入册·⛔解读·⛔内部编号
    "ext-rules": "ext-rules"}
# FAMALIAS-001-AMEND-1（L1SI245，2026-12-08，依 TDCA-HANDOFF-EXEC-L1SI245-FAMALIAS-001-AMEND-1 V1.2 §S-0）：
# 路由层别名仅保留乙类授权两写（whitepaper/paper）；regulations 别名随 S-0 回滚撤除
# （前令「regulations/weekly 候选族」作废——库中无此两族，智库自造变体不实现）；
# laws/law-notes 两族随 S-0 回滚撤除（属丙类未判，只报事实不实施）。
_FAMILY_ROUTE_ALIASES = {"whitepaper": "whitepapers", "paper": "papers"}
_PUBLIC_DOCS = {
    # L1SI188-NAV-FIX-003 项3（依据链：RULING-L1SI188-SITE-NAV-001「整组按推荐」→ NAV-FIX-001 → -003；非静默扩面）：
    # 「帮助」族立族一件——文字逐字搬自前端 /help 页（三条路＋联系块空栏口径），⛔ 未新写内容；件在 docs/help/
    "help": (
    "TDCA-HELP-PATHS-001-帮助·三条路与联系方式指引（同源-help页文字）.md",
    # ENDFIX-002（L1SI244，2026-12-06；依据链：RULING-L1SI244-SITEFAMILY-001「三件保留·不改族不改slug」
    # → HANDOFF-EXEC-L1SI244-ENDFIX-002 §一「取①归位：git mv 移入 docs/help/·⛔复制·slug 与族名皆不变·先入仓再入站」；
    # 件经 !696 git mv 归位（合并提交 515e391f）＋DB source_path 已同步 tdca-protocol/docs/help/…；非静默扩面）：
    # 「帮助」族收编三件——IDENTITY-WORKBUDDY／缔约注册协议（人读版·中/英），件在 docs/help/
    "IDENTITY-WORKBUDDY.md",
    "TDCA-REGISTER-CONTRACT-001-zh.md",
    "TDCA-REGISTER-CONTRACT-001-en.md",
    ),
    # L1SI192-OPSGUIDE-003 步3②（依据 HANDOFF-EXEC-L1SI192-OPSGUIDE-003 §一 白名单件名逐字写死；⛔手打）：
    # 「操作指引」族首批三件——对外版（去会话号），件在 docs/ops-guides/；放行令明示仅此三件
    # L1SI193-OPSGUIDE-002 AMEND-1 §三：批 2 四件追加（逐字取该件 §二 末列，顺序 04→07；依据位注释同前例）
    "ops-guides": (
    "TDCA-OPS-01-授权配置.md",
    "TDCA-OPS-02-结算计税.md",
    "TDCA-OPS-03-注册缔约.md",
    "TDCA-OPS-04-发现.md",
    "TDCA-OPS-05-相遇.md",
    "TDCA-OPS-06-握手.md",
    "TDCA-OPS-07-谈判.md",
    # L1SI193-OPSGUIDE-003 §四（依据位注释同前例；件名逐字取该件 §一 仓内落点列，顺序 08→11）
    "TDCA-OPS-08-签约.md",
    "TDCA-OPS-09-试错.md",
    "TDCA-OPS-10-验证.md",
    "TDCA-OPS-11-履约准备.md",
    # L1SI193-OPSGUIDE-004 §四（依据位注释同前例；件名逐字取该件 §一 仓内落点列，顺序 12→15）
    "TDCA-OPS-12-交付.md",
    "TDCA-OPS-13-验收.md",
    "TDCA-OPS-14-履约.md",
    "TDCA-OPS-15-结算分配.md",
    # L1SI193-OPSGUIDE-005 §二 段C（末批；件名逐字取该件 §一 仓内落点列，顺序 16→17）
    "TDCA-OPS-16-信用及遗产管理.md",
    "TDCA-OPS-17-争议裁决.md",
    ),
    # SINGSRC-001（2026-12-02）：本面改由唯一源 reg_docs_manifest.REG_DOCS 派生
    # （件名序＝源序，与库面同一事实源，⛔再各写一套）；上方沿革注释保留；
    # 对账断言见 tests/test_reg_corpus_singsrc.py（两族各自件数差须 0，异即构建失败）。
    # NOTICEFAM-001（GSEQ-9943）：regulation 改由源层分类 REGULATION_DOCS 派生
    #（86·五件非制度件另编 notice 族）；notice 族同批立（5·文件仍在 docs/regulations/）。
    "regulation": tuple(_fname for _fname, _sha in _REGULATION_DOCS_SRC),
    "notice": tuple(_fname for _fname, _sha in _NOTICE_DOCS_SRC),
    # L1SI154-010：白皮书 2 件全量（已全量扫六类内部编号零命中）
    # WPPUB-002（AMEND-1·硬序步1）：净版《多智能体可信协作网络运维白皮书（建设版）》入册
    # （TDCA-WP-L1SI243-AGENTOPS-003·V1.0-PUBLISH·对外自检器 0 命中·逐字节取自净版 sha256
    # 96baa78667ce11eb…5707205f90681；对外题取净名·⛔ 件号入题）
    "whitepapers": (
    "TDCA-AI-GOVERNANCE-WP-001.md",
    "TDCA-COG-WP-001.md",
    "TDCA-WP-L1SI243-AGENTOPS-003.md",
    ),
    # L1SI201-PAPER-WL-BACKFILL-001 §四：对外论文 27 件（顶层 25 ＋子目录 2；README/.gitattributes 元数据件不入；evidence/ 默认排除；# 基线勘误：本令出具时仓面已被在册批次先行对齐至 23（§三 #1~#10 早已在册且与站同源），实差仅 #11~#14 四件；23→27）：
    "papers": (
    "TDCA-FUNCTION-WP-002-APPX-G-附录G-制度大模型与制度孪生函数化登记.md",
    "TDCA-FUNCTION-WP-002-函数白皮书.md",
    "TDCA-MATH-WP-REV-001-数学基础白皮书修订本.md",
    "TDCA-MONOGRAPH-COP-001.md",
    "TDCA-MONOGRAPH-IT-001.md",
    "TDCA-PAPER-ENGINEERING-PHILOSOPHY-001-工程哲学-English-V1.0.md",
    "TDCA-PAPER-ENGINEERING-PHILOSOPHY-001-工程哲学-中文版-V1.0.md",
    "TDCA-PAPER-FUNCTIONAL-LM-001.md",
    "TDCA-PAPER-PHILOSOPHY-001-制度哲学-English-V1.0.md",
    "TDCA-PAPER-PHILOSOPHY-001-制度哲学-中文版-V1.0.md",
    "TDCA-WP-MATERIALISM-001.md",
    "TDCA-paper-CN.md",
    "TDCA-paper-EN.md",
    # L1SI193-PAPER-001 §四（三件对外净版入册；落点名逐字取令面 §一；13→16）：
    "TDCA-MONOGRAPH-AGENT-001-智能体协作范式跃迁-对外净版（零星号禁符内部编号·与内部稿同源）.md",
    "TDCA-MONOGRAPH-COP-002-思维协议的运用-对外净版（零星号禁符内部编号·与内部稿同源）.md",
    "TDCA-REPORT-U-RUN-FINAL-002-效用线注入实验报告-对外净版（零星号禁符内部编号·与内部稿同源）.md",
    # L1SI196-PAPER-SITE-001 §二（欠账补齐：站上 11-05 已在架两件回写入册，使仓站同源；16→18；⛔视为扩面）：
    "TDCA-TOPIC-AGENT-CREATION-001-智能体创建论专题报告-V1.2-PUBLIC.md",
    "TDCA-TOPIC-PARADIGM-001-主流智能体构建范式六分法-V1.2-PUBLIC.md",
    "TDCA-MONOGRAPH-SANDBOX-001-沙盒正反化合机制.md",
    "TDCA-MONOGRAPH-DC-001-REV-1-数字人民币智能体协作-修订版.md",
    "TDCA-TREATISE-026-REV-002-复核修正版.md",
    # DOCNAME-001（L1SI225）：甲类 A3 超长整改——中文尾段精简，件号版本保留，内容字节未动
    "tdca-paper-realtime-001/TDCA-PAPER-REALTIME-001-V1.3-PUBLISH-快慢系统制度均衡.md",
    # L1SI200-PAPER-ANCHOR-SITE-001 §二（ANCHOR-001 上站：仓内已在（sha256_16=CEA8F1D8D30D84C3·25,900B）站上未列直取404；带子路径前缀＝realtime 先例同款；22→23）：
    # DOCNAME-001（L1SI225）：甲类 A3 超长整改——中文尾段精简，件号版本保留，内容字节未动
    "tdca-proposal-anchor-001/TDCA-PROPOSAL-ANCHOR-001-V1.4-PUBLISH-断言锚点与判例层机制.md",
    # L1SI201-PAPER-WL-BACKFILL-001 §三 #11~#14（论文次批四件以站为准回灌入册；逐件哈希已验：8092/68B1039C7FECD177·20059/22036CA28E610359·24174/130A67131538EE2C·6122/77F9A89714919EAF；23→27）：
    "TDCA-FUNCTION-WP-002-APPX-E-附录E-公理化基础-PUBLISH.md",
    "TDCA-PROTOCOL-CCP-001-V1.0-13章补落版-PUBLISH.md",
    "TTRN-001-PUBLISH.md",
    "TDCA-RESEARCH-FULLCYCLE-EXPLICITERM-001-全周期管理×解释项替换研究件-PUBLISH.md",
    # TDCA-HANDOFF-EXEC-L1SI218-PRACHAND-001（建设期实践文献入站·在册依据本件；净版入仓 01c97af0·站机 docs/papers/ 同置；27→28）：
    "从盲推到逆推-一次校验器变更的完整工程闭环.md",
    # 乙组·论文证据7件（docs/papers/evidence/·站上已呈现白名单未列＝名单滞后）：
    "evidence/E1_cross_model_consistency.md",
    "evidence/E2_meter_verifiability.md",
    "evidence/E3_tax_anchor.md",
    "evidence/E4_dual_layer_interception.md",
    "evidence/E5_external_anchor_vb.md",
    "evidence/E6_model_independence.md",
    "evidence/EVIDENCE-INDEX.md",
    # 三篇工作论文净名入站（V1.0，2026-12-29）：papers 白名单 35→38（令面交办入站）
    "TDCA跨主体多智能体可信协作-理论与工程实现-V1.0.md",
    "场景效用、错配类型与专家准入定价-V1.0.md",
    "TDCA跨主体专家协作的经济学命题与工程边界-V1.0.md",
    ),
    # L1SI170-COPLIB-001/002/005：cop-library 族 56 件（只 md·白名单制·⛔整目录）
    # 首批 31 件（COPLIB-001，01/02/03 系 A2 新版）＋ 批 2 之 25 件（COPLIB-005 判定表未标「不放」者）
    # ⛔ 放六件（内部编号，待改另批）：simulations/README、MCP-LIVE-TEST-REPORT、
    #    REAL-SUNZI-3PHASE×2、REAL-SUNZI-COLLAB、SUNZI-COLLAB-REPORT
    "cop-library": (
    # DOCNAME-001（L1SI225，GSEQ 在令；甲类 A1 真病整改，先下架→定名→重上架，内容字节未动）：
    # README/OPENING/OPENING-LEDGER 三件裸通用名改可识别名（哪族·什么）
    "cop-library-族索引说明.md",
    "cop-library-开源说明-OPENING.md",
    # L1SI180-TERMS-004/005 甲案上站一件（入站批 2 · 未入册⟹幂等补入 · 磁盘已与 main 树逐字节符）
    "cop-library-开放台账-OPENING-LEDGER.md",
    "COP-MANIFEST-2026-09-13.md",
    "tdca_core/README.md",
    "simulations/multilateral_search_match/README.md",
    "engineering-three/01-试验思维协议.md",
    "engineering-three/02-灰度管理思维协议.md",
    "engineering-three/03-可靠性设计思维协议.md",
    "engineering-three/04-智能体安全管理化合协议.md",
    "engineering-three/05-工程三×场景×TDCA-双层化合协议.md",
    "hundred_schools/README.md",
    "hundred_schools/COMPOSITION-REPORT-道德经_可审计决策.md",
    "hundred_schools/daodejing/COMPOSITION-REPORT-第36章_可审计决策.md",
    "hundred_schools/daxue/COMPOSITION-REPORT-第03目_可审计决策.md",
    "hundred_schools/lunyu/COMPOSITION-REPORT-第12篇_可审计决策.md",
    "hundred_schools/sunzi/sunzi_real/计篇_战略蒸馏.md",
    "hundred_schools/sunzi/sunzi_real/计篇_训诂校勘.md",
    "compositions/COMPOSITION-REPORT.md",
    "compositions/COMPOSITION-REPORT-囚徒困境_最后通牒博弈.md",
    "compositions/COMPOSITION-REPORT-囚徒困境_机制设计.md",
    "compositions/COMPOSITION-REPORT-囚徒困境_认知涌现.md",
    "compositions/COMPOSITION-REPORT-围魏救赵_囚徒困境.md",
    "compositions/COMPOSITION-REPORT-围魏救赵_斗鸡博弈.md",
    "compositions/COMPOSITION-REPORT-场景思维协议_囚徒困境.md",
    "compositions/COMPOSITION-REPORT-场景画布_囚徒困境.md",
    "compositions/COMPOSITION-REPORT-数据治理_机制设计.md",
    "compositions/COMPOSITION-REPORT-机制设计_场景思维协议.md",
    "compositions/COMPOSITION-REPORT-生命周期适配_走为上.md",
    "compositions/COMPOSITION-REPORT-走为上_囚徒困境.md",
    "compositions/COMPOSITION-REPORT-走为上_猎鹿博弈.md",
    # 批 2（25 件，COPLIB-005）
    "simulations/multilateral_search_match/MCP-LIVE-AB-UTILITY-REPORT.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-LOCAL8.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-A.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-AB.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-B.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-BASE.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-FALLBACK.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-LIVE.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-LIVE-SW.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-MCP-NAMED.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-REAL-A.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-REAL-BASE.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-REAL-SINGLE.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-REAL-SINGLE-BASE.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-RESULT.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-SCALE200.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-SCALE200-MC.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-SCALE600.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-V2.md",
    "simulations/multilateral_search_match/SEARCH-MATCH-V3.md",
    # UNLIST-RESTORE-001（L1SI185）：待改名五件改名后重上（去 REAL-/-HONEST/TEST，统一 SIM- 前缀；正文一字节未动）
    "simulations/multilateral_search_match/SIM-MCP-LIVE-REPORT.md",
    "simulations/multilateral_search_match/SIM-SUNZI-3PHASE-REPORT.md",
    "simulations/multilateral_search_match/SIM-SUNZI-3PHASE-REPORT-CHECK.md",
    "simulations/multilateral_search_match/SIM-SUNZI-COLLAB-REPORT.md",
    "simulations/multilateral_search_match/SIM-SUNZI-COLLAB-REPORT-BASE.md",
    "simulations/positivesum_negotiation/POSITIVE-SUM-RESULT.md",
    "simulations/positivesum_negotiation/SIMULATION-TRACE.md",
    "simulations/zou_wei_shang_transformation/BUSINESS-TRANSFORMATION-PLAN.md",
    "simulations/zou_wei_shang_transformation/SIMULATION-TRACE.md",
    # 六件去编号改写后放行（L1SI170-COPLIB-008，承 007 硬排除解除）
    "simulations/README.md",
    # 批 L1SI177-B123-RECOMMEND 块乙：素材库双版试点 14 件——只列「-PUB」对外版
    # （原件带 COP-ID/base_protocol 注册号不入册；对外版已剥件首元数据头＋补 data_nature+来源句）
    # 收口（L1SI177-B4-FOLLOWUP 块乙）：缓办两件撤条——emissary/谈判者-特使-001-COP-PUB、麦肯锡思维协议-PUB
    # 正文残余注册号（特使 dispatch 图谱 SCEN-COP×7／麦肯锡基协议号×1）已中性化改写，⛔ 未删文件，
    # 留仓待智库核过改写件后另令入站；现网白名单 74→72。
    # TAIL-CLEAN-001 块C（2026-10-28）：另令已至，两件回收入站——字节实测 3839/2993 与令面相符、
    # 禁区复扫零命中（承智库核）；本批 72→74、全族 287→289。⛔ 不动既有条、⛔ 不动台账；现网待部署。
    "mechanism_design/第01机制-机制设计-PUB.yaml",
    "games/第01博弈-囚徒困境-PUB.yaml",
    "games/第02博弈-猎鹿博弈-PUB.yaml",
    "games/第03博弈-斗鸡博弈-PUB.yaml",
    "games/第04博弈-最后通牒博弈-PUB.yaml",
    "scenario/第01场景-场景思维协议-PUB.yaml",
    "scenario/第02场景-场景画布-PUB.yaml",
    "scenario/第03场景-认知涌现-PUB.yaml",
    "scenario/第04场景-嵌套法则-PUB.yaml",
    "scenario/第05场景-生命周期适配-PUB.yaml",
    "scenario/第06场景-数据治理-PUB.yaml",
    "scenario/第07场景-认知模型衔接-PUB.yaml",
    "emissary/谈判者-特使-001-COP-PUB.yaml",
    "麦肯锡思维协议-PUB.yaml",
    # 批 L1SI177-COPLIB-BCBATCH-001 双版令——只列「-PUB」对外版（原件不入册；停手 1 件见台账）
    # 批 B（65 件）：剥注册号头＋补 data_nature/来源句
    "microeconomics/第01条-供给与需求·均衡-PUB.yaml",
    "microeconomics/第02条-需求弹性-PUB.yaml",
    "microeconomics/第03条-消费者选择·效用最大化-PUB.yaml",
    "microeconomics/第04条-收入与替代效应-PUB.yaml",
    "microeconomics/第05条-生产者理论·成本-PUB.yaml",
    "microeconomics/第06条-完全竞争-PUB.yaml",
    "microeconomics/第07条-垄断-PUB.yaml",
    "microeconomics/第08条-寡头·策略互动-PUB.yaml",
    "microeconomics/第09条-垄断竞争-PUB.yaml",
    "microeconomics/第10条-一般均衡与福利-PUB.yaml",
    "microeconomics/第11条-外部性·科斯-PUB.yaml",
    "microeconomics/第12条-公共品与信息不对称-PUB.yaml",
    "marxism/第01条-物质第一性-PUB.yaml",
    "marxism/第02条-对立统一规律-PUB.yaml",
    "marxism/第03条-质量互变规律-PUB.yaml",
    "marxism/第04条-否定之否定-PUB.yaml",
    "marxism/第05条-普遍联系-PUB.yaml",
    "marxism/第06条-永恒发展-PUB.yaml",
    "marxism/第07条-矛盾普遍性-PUB.yaml",
    "marxism/第08条-矛盾特殊性-PUB.yaml",
    "marxism/第09条-主要矛盾与矛盾主要方面-PUB.yaml",
    "marxism/第10条-同一性与斗争性-PUB.yaml",
    "marxism/第11条-对抗在矛盾中的地位-PUB.yaml",
    "marxism/第12条-实践第一-PUB.yaml",
    "marxism/第13条-认识辩证运动-PUB.yaml",
    "marxism/第14条-实事求是-PUB.yaml",
    "marxism/第15条-真理相对绝对-PUB.yaml",
    "stratagems/第01计-瞒天过海-PUB.yaml",
    "stratagems/第02计-围魏救赵-PUB.yaml",
    "stratagems/第03计-借刀杀人-PUB.yaml",
    "stratagems/第04计-以逸待劳-PUB.yaml",
    "stratagems/第05计-趁火打劫-PUB.yaml",
    "stratagems/第06计-声东击西-PUB.yaml",
    "stratagems/第07计-无中生有-PUB.yaml",
    "stratagems/第08计-暗度陈仓-PUB.yaml",
    "stratagems/第09计-隔岸观火-PUB.yaml",
    "stratagems/第10计-笑里藏刀-PUB.yaml",
    "stratagems/第11计-李代桃僵-PUB.yaml",
    "stratagems/第12计-顺手牵羊-PUB.yaml",
    "stratagems/第13计-打草惊蛇-PUB.yaml",
    "stratagems/第14计-借尸还魂-PUB.yaml",
    "stratagems/第15计-调虎离山-PUB.yaml",
    "stratagems/第16计-欲擒故纵-PUB.yaml",
    "stratagems/第17计-抛砖引玉-PUB.yaml",
    "stratagems/第18计-擒贼擒王-PUB.yaml",
    "stratagems/第19计-釜底抽薪-PUB.yaml",
    "stratagems/第20计-浑水摸鱼-PUB.yaml",
    "stratagems/第21计-金蝉脱壳-PUB.yaml",
    "stratagems/第22计-关门捉贼-PUB.yaml",
    "stratagems/第23计-远交近攻-PUB.yaml",
    "stratagems/第24计-假道伐虢-PUB.yaml",
    "stratagems/第25计-偷梁换柱-PUB.yaml",
    "stratagems/第26计-指桑骂槐-PUB.yaml",
    "stratagems/第27计-假痴不癫-PUB.yaml",
    "stratagems/第28计-上屋抽梯-PUB.yaml",
    "stratagems/第29计-树上开花-PUB.yaml",
    "stratagems/第30计-反客为主-PUB.yaml",
    "stratagems/第31计-美人计-PUB.yaml",
    "stratagems/第32计-空城计-PUB.yaml",
    "stratagems/第33计-反间计-PUB.yaml",
    "stratagems/第34计-苦肉计-PUB.yaml",
    "stratagems/第35计-连环计-PUB.yaml",
    "stratagems/第36计-走为上-PUB.yaml",
    "stratagems/bindings/打草惊蛇-场景A-侦查试探-PUB.yaml",
    "stratagems/bindings/打草惊蛇-场景B-暴露警示-PUB.yaml",
    # 批 C（150 件）：剥注册号头＋补 data_nature/来源句
    "chengyu/第01条-完璧归赵-PUB.yaml",
    "chengyu/第02条-负荆请罪-PUB.yaml",
    "chengyu/第03条-纸上谈兵-PUB.yaml",
    "chengyu/第04条-卧薪尝胆-PUB.yaml",
    "chengyu/第05条-草木皆兵-PUB.yaml",
    "chengyu/第06条-破釜沉舟-PUB.yaml",
    "chengyu/第07条-暗度陈仓-PUB.yaml",
    "chengyu/第08条-退避三舍-PUB.yaml",
    "chengyu/第09条-一鸣惊人-PUB.yaml",
    "chengyu/第10条-唇亡齿寒-PUB.yaml",
    "chengyu/第11条-塞翁失马-PUB.yaml",
    "chengyu/第12条-守株待兔-PUB.yaml",
    "chengyu/第13条-刻舟求剑-PUB.yaml",
    "chengyu/第14条-掩耳盗铃-PUB.yaml",
    "chengyu/第15条-画蛇添足-PUB.yaml",
    "chengyu/第16条-盲人摸象-PUB.yaml",
    "chengyu/第17条-杯弓蛇影-PUB.yaml",
    "chengyu/第18条-庖丁解牛-PUB.yaml",
    "chengyu/第19条-邯郸学步-PUB.yaml",
    "chengyu/第20条-井底之蛙-PUB.yaml",
    "chengyu/第21条-一诺千金-PUB.yaml",
    "chengyu/第22条-滥竽充数-PUB.yaml",
    "chengyu/第23条-愚公移山-PUB.yaml",
    "chengyu/第24条-精卫填海-PUB.yaml",
    "chengyu/第25条-闻鸡起舞-PUB.yaml",
    "chengyu/第26条-三顾茅庐-PUB.yaml",
    "chengyu/第27条-萧规曹随-PUB.yaml",
    "chengyu/第28条-指鹿为马-PUB.yaml",
    "chengyu/第29条-朝三暮四-PUB.yaml",
    "chengyu/第30条-防微杜渐-PUB.yaml",
    "chengyu/第31条-田忌赛马-PUB.yaml",
    "chengyu/第32条-鹬蚌相争-PUB.yaml",
    "chengyu/第33条-合纵连横-PUB.yaml",
    "chengyu/第34条-远交近攻-PUB.yaml",
    "chengyu/第35条-假道伐虢-PUB.yaml",
    "chengyu/第36条-围魏救赵-PUB.yaml",
    "chengyu/第37条-杯酒释兵权-PUB.yaml",
    "chengyu/第38条-徙木立信-PUB.yaml",
    "chengyu/第39条-纲举目张-PUB.yaml",
    "chengyu/第40条-居安思危-PUB.yaml",
    "chengyu/第41条-知己知彼-PUB.yaml",
    "chengyu/第42条-物极必反-PUB.yaml",
    "chengyu/第43条-相反相成-PUB.yaml",
    "chengyu/第44条-否极泰来-PUB.yaml",
    "chengyu/第45条-举一反三-PUB.yaml",
    "chengyu/第46条-格物致知-PUB.yaml",
    "chengyu/第47条-买椟还珠-PUB.yaml",
    "chengyu/第48条-奇货可居-PUB.yaml",
    "chengyu/第49条-因地制宜-PUB.yaml",
    "chengyu/第50条-开源节流-PUB.yaml",
    "chengyu/第51条-量入为出-PUB.yaml",
    "chengyu/第52条-集思广益-PUB.yaml",
    "chengyu/第53条-三思而行-PUB.yaml",
    "chengyu/第54条-曲突徙薪-PUB.yaml",
    "chengyu/第55条-叶公好龙-PUB.yaml",
    "chengyu/第56条-自相矛盾-PUB.yaml",
    "chengyu/第57条-画龙点睛-PUB.yaml",
    "chengyu/第58条-对症下药-PUB.yaml",
    "chengyu/第59条-釜底抽薪-PUB.yaml",
    "chengyu/第60条-水能载舟-PUB.yaml",
    "chengyu/2026-08-28/第61条-背水一战-PUB.yaml",
    "chengyu/2026-08-28/第62条-四面楚歌-PUB.yaml",
    "chengyu/2026-08-28/第63条-一鼓作气-PUB.yaml",
    "chengyu/2026-08-28/第64条-兵贵神速-PUB.yaml",
    "chengyu/2026-08-28/第65条-运筹帷幄-PUB.yaml",
    "chengyu/2026-08-28/第66条-螳螂捕蝉-PUB.yaml",
    "chengyu/2026-08-28/第67条-哀兵必胜-PUB.yaml",
    "chengyu/2026-08-28/第68条-攻心为上-PUB.yaml",
    "chengyu/2026-08-28/第69条-打草惊蛇-PUB.yaml",
    "chengyu/2026-08-28/第70条-先发制人-PUB.yaml",
    "chengyu/2026-08-28/第71条-亡羊补牢-PUB.yaml",
    "chengyu/2026-08-28/第72条-拔苗助长-PUB.yaml",
    "chengyu/2026-08-28/第73条-缘木求鱼-PUB.yaml",
    "chengyu/2026-08-28/第74条-对牛弹琴-PUB.yaml",
    "chengyu/2026-08-28/第75条-东施效颦-PUB.yaml",
    "chengyu/2026-08-28/第76条-疑邻盗斧-PUB.yaml",
    "chengyu/2026-08-28/第77条-郑人买履-PUB.yaml",
    "chengyu/2026-08-28/第78条-抱薪救火-PUB.yaml",
    "chengyu/2026-08-28/第79条-南辕北辙-PUB.yaml",
    "chengyu/2026-08-28/第80条-夜郎自大-PUB.yaml",
    "chengyu/2026-08-28/第81条-望梅止渴-PUB.yaml",
    "chengyu/2026-08-28/第82条-论功行赏-PUB.yaml",
    "chengyu/2026-08-28/第83条-任人唯贤-PUB.yaml",
    "chengyu/2026-08-28/第84条-兼听则明-PUB.yaml",
    "chengyu/2026-08-28/第85条-约法三章-PUB.yaml",
    "chengyu/2026-08-28/第86条-休养生息-PUB.yaml",
    "chengyu/2026-08-28/第87条-水滴石穿-PUB.yaml",
    "chengyu/2026-08-28/第88条-惩前毖后-PUB.yaml",
    "chengyu/2026-08-28/第89条-三省吾身-PUB.yaml",
    "chengyu/2026-08-28/第90条-竭泽而渔-PUB.yaml",
    "chengyu/2026-08-28/第91条-金蝉脱壳-PUB.yaml",
    "chengyu/2026-08-28/第92条-欲擒故纵-PUB.yaml",
    "chengyu/2026-08-28/第93条-调虎离山-PUB.yaml",
    "chengyu/2026-08-28/第94条-借刀杀人-PUB.yaml",
    "chengyu/2026-08-28/第95条-空城计-PUB.yaml",
    "chengyu/2026-08-28/第96条-苦肉计-PUB.yaml",
    "chengyu/2026-08-28/第97条-连环计-PUB.yaml",
    "chengyu/2026-08-28/第98条-擒贼擒王-PUB.yaml",
    "chengyu/2026-08-28/第99条-李代桃僵-PUB.yaml",
    "chengyu/2026-08-28/第100条-假痴不癫-PUB.yaml",
    "chengyu/2026-08-28/第101条-管中窥豹-PUB.yaml",
    "chengyu/2026-08-28/第102条-温故知新-PUB.yaml",
    "chengyu/2026-08-28/第103条-循序渐进-PUB.yaml",
    "chengyu/2026-08-28/第104条-因势利导-PUB.yaml",
    "chengyu/2026-08-28/第105条-触类旁通-PUB.yaml",
    "chengyu/2026-08-28/第106条-舍本逐末-PUB.yaml",
    "chengyu/2026-08-28/第107条-饮鸩止渴-PUB.yaml",
    "chengyu/2026-08-28/第108条-杯水车薪-PUB.yaml",
    "chengyu/2026-08-28/第109条-削足适履-PUB.yaml",
    "chengyu/2026-08-28/第110条-讳疾忌医-PUB.yaml",
    "chengyu/2026-08-28/第111条-赏罚分明-PUB.yaml",
    "chengyu/2026-08-28/第112条-集腋成裘-PUB.yaml",
    "chengyu/2026-08-28/第113条-广开言路-PUB.yaml",
    "chengyu/2026-08-28/第114条-有备无患-PUB.yaml",
    "chengyu/2026-08-28/第115条-正本清源-PUB.yaml",
    "chengyu/2026-08-28/第116条-从善如流-PUB.yaml",
    "chengyu/2026-08-28/第117条-精兵简政-PUB.yaml",
    "chengyu/2026-08-28/第118条-令行禁止-PUB.yaml",
    "chengyu/2026-08-28/第119条-过犹不及-PUB.yaml",
    "chengyu/2026-08-28/第120条-解铃系铃-PUB.yaml",
    "chengyu/2026-08-28/第121条-上屋抽梯-PUB.yaml",
    "chengyu/2026-08-28/第122条-关门捉贼-PUB.yaml",
    "chengyu/2026-08-28/第123条-偷梁换柱-PUB.yaml",
    "chengyu/2026-08-28/第124条-指桑骂槐-PUB.yaml",
    "chengyu/2026-08-28/第125条-反客为主-PUB.yaml",
    "chengyu/2026-08-28/第126条-树上开花-PUB.yaml",
    "chengyu/2026-08-28/第127条-以逸待劳-PUB.yaml",
    "chengyu/2026-08-28/第128条-隔岸观火-PUB.yaml",
    "chengyu/2026-08-28/第129条-走为上-PUB.yaml",
    "chengyu/2026-08-28/第130条-反间计-PUB.yaml",
    "chengyu/2026-08-28/第131条-一叶障目-PUB.yaml",
    "chengyu/2026-08-28/第132条-积羽沉舟-PUB.yaml",
    "chengyu/2026-08-28/第133条-见微知著-PUB.yaml",
    "chengyu/2026-08-28/第134条-数往知来-PUB.yaml",
    "chengyu/2026-08-28/第135条-画虎类犬-PUB.yaml",
    "chengyu/2026-08-28/第136条-胶柱鼓瑟-PUB.yaml",
    "chengyu/2026-08-28/第137条-抱残守缺-PUB.yaml",
    "chengyu/2026-08-28/第138条-审时度势-PUB.yaml",
    "chengyu/2026-08-28/第139条-权衡轻重-PUB.yaml",
    "chengyu/2026-08-28/第140条-推陈出新-PUB.yaml",
    "chengyu/2026-08-28/第141条-循名责实-PUB.yaml",
    "chengyu/2026-08-28/第142条-各得其所-PUB.yaml",
    "chengyu/2026-08-28/第143条-量才录用-PUB.yaml",
    "chengyu/2026-08-28/第144条-举直错枉-PUB.yaml",
    "chengyu/2026-08-28/第145条-张弛有度-PUB.yaml",
    "chengyu/2026-08-28/第146条-群策群力-PUB.yaml",
    "chengyu/2026-08-28/第147条-同舟共济-PUB.yaml",
    "chengyu/2026-08-28/第148条-约定俗成-PUB.yaml",
    "chengyu/2026-08-28/第149条-移风易俗-PUB.yaml",
    "chengyu/2026-08-28/第150条-有教无类-PUB.yaml",
            # ⭐ L1SI212-ICHING：周易六十四卦思维协议对外净版 64 件（子路径 iching/·净版已剥内部链号）
            "iching/第01卦-乾.yaml",
            "iching/第02卦-坤.yaml",
            "iching/第03卦-屯.yaml",
            "iching/第04卦-蒙.yaml",
            "iching/第05卦-需.yaml",
            "iching/第06卦-讼.yaml",
            "iching/第07卦-师.yaml",
            "iching/第08卦-比.yaml",
            "iching/第09卦-小畜.yaml",
            "iching/第10卦-履.yaml",
            "iching/第11卦-泰.yaml",
            "iching/第12卦-否.yaml",
            "iching/第13卦-同人.yaml",
            "iching/第14卦-大有.yaml",
            "iching/第15卦-谦.yaml",
            "iching/第16卦-豫.yaml",
            "iching/第17卦-随.yaml",
            "iching/第18卦-蛊.yaml",
            "iching/第19卦-临.yaml",
            "iching/第20卦-观.yaml",
            "iching/第21卦-噬嗑.yaml",
            "iching/第22卦-贲.yaml",
            "iching/第23卦-剥.yaml",
            "iching/第24卦-复.yaml",
            "iching/第25卦-无妄.yaml",
            "iching/第26卦-大畜.yaml",
            "iching/第27卦-颐.yaml",
            "iching/第28卦-大过.yaml",
            "iching/第29卦-坎.yaml",
            "iching/第30卦-离.yaml",
            "iching/第31卦-咸.yaml",
            "iching/第32卦-恒.yaml",
            "iching/第33卦-遯.yaml",
            "iching/第34卦-大壮.yaml",
            "iching/第35卦-晋.yaml",
            "iching/第36卦-明夷.yaml",
            "iching/第37卦-家人.yaml",
            "iching/第38卦-睽.yaml",
            "iching/第39卦-蹇.yaml",
            "iching/第40卦-解.yaml",
            "iching/第41卦-损.yaml",
            "iching/第42卦-益.yaml",
            "iching/第43卦-夬.yaml",
            "iching/第44卦-姤.yaml",
            "iching/第45卦-萃.yaml",
            "iching/第46卦-升.yaml",
            "iching/第47卦-困.yaml",
            "iching/第48卦-井.yaml",
            "iching/第49卦-革.yaml",
            "iching/第50卦-鼎.yaml",
            "iching/第51卦-震.yaml",
            "iching/第52卦-艮.yaml",
            "iching/第53卦-渐.yaml",
            "iching/第54卦-归妹.yaml",
            "iching/第55卦-丰.yaml",
            "iching/第56卦-旅.yaml",
            "iching/第57卦-巽.yaml",
            "iching/第58卦-兑.yaml",
            "iching/第59卦-涣.yaml",
            "iching/第60卦-节.yaml",
            "iching/第61卦-中孚.yaml",
            "iching/第62卦-小过.yaml",
            "iching/第63卦-既济.yaml",
            "iching/第64卦-未济.yaml",
    # COPLIB-INGEST-001（L1SI220·2026-11-19）：素材库入站批 534 件（清单 sha256_16=F6AA2A90D50B6989·去重后 534·与既有 354 零重复）
    # DOCNAME-001（L1SI225）：甲类 A3 超长整改——对照案例名精简，件号主体保留，内容字节未动
    "case-studies/TDCA-CASE-MULTIAGENT-ORCHESTRATION-001-多智能体协作编排对照案例.md",
    "chengyu/2026-08-28/第100条-假痴不癫.yaml",
    "chengyu/2026-08-28/第101条-管中窥豹.yaml",
    "chengyu/2026-08-28/第102条-温故知新.yaml",
    "chengyu/2026-08-28/第103条-循序渐进.yaml",
    "chengyu/2026-08-28/第104条-因势利导.yaml",
    "chengyu/2026-08-28/第105条-触类旁通.yaml",
    "chengyu/2026-08-28/第106条-舍本逐末.yaml",
    "chengyu/2026-08-28/第107条-饮鸩止渴.yaml",
    "chengyu/2026-08-28/第108条-杯水车薪.yaml",
    "chengyu/2026-08-28/第109条-削足适履.yaml",
    "chengyu/2026-08-28/第110条-讳疾忌医.yaml",
    "chengyu/2026-08-28/第111条-赏罚分明.yaml",
    "chengyu/2026-08-28/第112条-集腋成裘.yaml",
    "chengyu/2026-08-28/第113条-广开言路.yaml",
    "chengyu/2026-08-28/第114条-有备无患.yaml",
    "chengyu/2026-08-28/第115条-正本清源.yaml",
    "chengyu/2026-08-28/第116条-从善如流.yaml",
    "chengyu/2026-08-28/第117条-精兵简政.yaml",
    "chengyu/2026-08-28/第118条-令行禁止.yaml",
    "chengyu/2026-08-28/第119条-过犹不及.yaml",
    "chengyu/2026-08-28/第120条-解铃系铃.yaml",
    "chengyu/2026-08-28/第121条-上屋抽梯.yaml",
    "chengyu/2026-08-28/第122条-关门捉贼.yaml",
    "chengyu/2026-08-28/第123条-偷梁换柱.yaml",
    "chengyu/2026-08-28/第124条-指桑骂槐.yaml",
    "chengyu/2026-08-28/第125条-反客为主.yaml",
    "chengyu/2026-08-28/第126条-树上开花.yaml",
    "chengyu/2026-08-28/第127条-以逸待劳.yaml",
    "chengyu/2026-08-28/第128条-隔岸观火.yaml",
    "chengyu/2026-08-28/第129条-走为上.yaml",
    "chengyu/2026-08-28/第130条-反间计.yaml",
    "chengyu/2026-08-28/第131条-一叶障目.yaml",
    "chengyu/2026-08-28/第132条-积羽沉舟.yaml",
    "chengyu/2026-08-28/第133条-见微知著.yaml",
    "chengyu/2026-08-28/第134条-数往知来.yaml",
    "chengyu/2026-08-28/第135条-画虎类犬.yaml",
    "chengyu/2026-08-28/第136条-胶柱鼓瑟.yaml",
    "chengyu/2026-08-28/第137条-抱残守缺.yaml",
    "chengyu/2026-08-28/第138条-审时度势.yaml",
    "chengyu/2026-08-28/第139条-权衡轻重.yaml",
    "chengyu/2026-08-28/第140条-推陈出新.yaml",
    "chengyu/2026-08-28/第141条-循名责实.yaml",
    "chengyu/2026-08-28/第142条-各得其所.yaml",
    "chengyu/2026-08-28/第143条-量才录用.yaml",
    "chengyu/2026-08-28/第144条-举直错枉.yaml",
    "chengyu/2026-08-28/第145条-张弛有度.yaml",
    "chengyu/2026-08-28/第146条-群策群力.yaml",
    "chengyu/2026-08-28/第147条-同舟共济.yaml",
    "chengyu/2026-08-28/第148条-约定俗成.yaml",
    "chengyu/2026-08-28/第149条-移风易俗.yaml",
    "chengyu/2026-08-28/第150条-有教无类.yaml",
    "chengyu/2026-08-28/第61条-背水一战.yaml",
    "chengyu/2026-08-28/第62条-四面楚歌.yaml",
    "chengyu/2026-08-28/第63条-一鼓作气.yaml",
    "chengyu/2026-08-28/第64条-兵贵神速.yaml",
    "chengyu/2026-08-28/第65条-运筹帷幄.yaml",
    "chengyu/2026-08-28/第66条-螳螂捕蝉.yaml",
    "chengyu/2026-08-28/第67条-哀兵必胜.yaml",
    "chengyu/2026-08-28/第68条-攻心为上.yaml",
    "chengyu/2026-08-28/第69条-打草惊蛇.yaml",
    "chengyu/2026-08-28/第70条-先发制人.yaml",
    "chengyu/2026-08-28/第71条-亡羊补牢.yaml",
    "chengyu/2026-08-28/第72条-拔苗助长.yaml",
    "chengyu/2026-08-28/第73条-缘木求鱼.yaml",
    "chengyu/2026-08-28/第74条-对牛弹琴.yaml",
    "chengyu/2026-08-28/第75条-东施效颦.yaml",
    "chengyu/2026-08-28/第76条-疑邻盗斧.yaml",
    "chengyu/2026-08-28/第77条-郑人买履.yaml",
    "chengyu/2026-08-28/第78条-抱薪救火.yaml",
    "chengyu/2026-08-28/第79条-南辕北辙.yaml",
    "chengyu/2026-08-28/第80条-夜郎自大.yaml",
    "chengyu/2026-08-28/第81条-望梅止渴.yaml",
    "chengyu/2026-08-28/第82条-论功行赏.yaml",
    "chengyu/2026-08-28/第83条-任人唯贤.yaml",
    "chengyu/2026-08-28/第84条-兼听则明.yaml",
    "chengyu/2026-08-28/第85条-约法三章.yaml",
    "chengyu/2026-08-28/第86条-休养生息.yaml",
    "chengyu/2026-08-28/第87条-水滴石穿.yaml",
    "chengyu/2026-08-28/第88条-惩前毖后.yaml",
    "chengyu/2026-08-28/第89条-三省吾身.yaml",
    "chengyu/2026-08-28/第90条-竭泽而渔.yaml",
    "chengyu/2026-08-28/第91条-金蝉脱壳.yaml",
    "chengyu/2026-08-28/第92条-欲擒故纵.yaml",
    "chengyu/2026-08-28/第93条-调虎离山.yaml",
    "chengyu/2026-08-28/第94条-借刀杀人.yaml",
    "chengyu/2026-08-28/第95条-空城计.yaml",
    "chengyu/2026-08-28/第96条-苦肉计.yaml",
    "chengyu/2026-08-28/第97条-连环计.yaml",
    "chengyu/2026-08-28/第98条-擒贼擒王.yaml",
    "chengyu/2026-08-28/第99条-李代桃僵.yaml",
    "chengyu/第01条-完璧归赵.yaml",
    "chengyu/第02条-负荆请罪.yaml",
    "chengyu/第03条-纸上谈兵.yaml",
    "chengyu/第04条-卧薪尝胆.yaml",
    "chengyu/第05条-草木皆兵.yaml",
    "chengyu/第06条-破釜沉舟.yaml",
    "chengyu/第07条-暗度陈仓.yaml",
    "chengyu/第08条-退避三舍.yaml",
    "chengyu/第09条-一鸣惊人.yaml",
    "chengyu/第10条-唇亡齿寒.yaml",
    "chengyu/第11条-塞翁失马.yaml",
    "chengyu/第12条-守株待兔.yaml",
    "chengyu/第13条-刻舟求剑.yaml",
    "chengyu/第14条-掩耳盗铃.yaml",
    "chengyu/第15条-画蛇添足.yaml",
    "chengyu/第16条-盲人摸象.yaml",
    "chengyu/第17条-杯弓蛇影.yaml",
    "chengyu/第18条-庖丁解牛.yaml",
    "chengyu/第19条-邯郸学步.yaml",
    "chengyu/第20条-井底之蛙.yaml",
    "chengyu/第21条-一诺千金.yaml",
    "chengyu/第22条-滥竽充数.yaml",
    "chengyu/第23条-愚公移山.yaml",
    "chengyu/第24条-精卫填海.yaml",
    "chengyu/第25条-闻鸡起舞.yaml",
    "chengyu/第26条-三顾茅庐.yaml",
    "chengyu/第27条-萧规曹随.yaml",
    "chengyu/第28条-指鹿为马.yaml",
    "chengyu/第29条-朝三暮四.yaml",
    "chengyu/第30条-防微杜渐.yaml",
    "chengyu/第31条-田忌赛马.yaml",
    "chengyu/第32条-鹬蚌相争.yaml",
    "chengyu/第33条-合纵连横.yaml",
    "chengyu/第34条-远交近攻.yaml",
    "chengyu/第35条-假道伐虢.yaml",
    "chengyu/第36条-围魏救赵.yaml",
    "chengyu/第37条-杯酒释兵权.yaml",
    "chengyu/第38条-徙木立信.yaml",
    "chengyu/第39条-纲举目张.yaml",
    "chengyu/第40条-居安思危.yaml",
    "chengyu/第41条-知己知彼.yaml",
    "chengyu/第42条-物极必反.yaml",
    "chengyu/第43条-相反相成.yaml",
    "chengyu/第44条-否极泰来.yaml",
    "chengyu/第45条-举一反三.yaml",
    "chengyu/第46条-格物致知.yaml",
    "chengyu/第47条-买椟还珠.yaml",
    "chengyu/第48条-奇货可居.yaml",
    "chengyu/第49条-因地制宜.yaml",
    "chengyu/第50条-开源节流.yaml",
    "chengyu/第51条-量入为出.yaml",
    "chengyu/第52条-集思广益.yaml",
    "chengyu/第53条-三思而行.yaml",
    "chengyu/第54条-曲突徙薪.yaml",
    "chengyu/第55条-叶公好龙.yaml",
    "chengyu/第56条-自相矛盾.yaml",
    "chengyu/第57条-画龙点睛.yaml",
    "chengyu/第58条-对症下药.yaml",
    "chengyu/第59条-釜底抽薪.yaml",
    "chengyu/第60条-水能载舟.yaml",
    "compositions/COMPOSED-一诺千金_学而.yaml",
    "compositions/COMPOSED-买椟还珠_消费者选择.yaml",
    "compositions/COMPOSED-假道伐虢_三十六计.yaml",
    "compositions/COMPOSED-合纵连横_机制设计.yaml",
    "compositions/COMPOSED-囚徒困境_最后通牒博弈.yaml",
    "compositions/COMPOSED-囚徒困境_机制设计.yaml",
    "compositions/COMPOSED-囚徒困境_认知涌现.yaml",
    "compositions/COMPOSED-因地制宜_实事求是.yaml",
    "compositions/COMPOSED-围魏救赵_囚徒困境.yaml",
    "compositions/COMPOSED-围魏救赵_斗鸡博弈.yaml",
    "compositions/COMPOSED-围魏救赵_虚实篇.yaml",
    "compositions/COMPOSED-场景思维协议_囚徒困境.yaml",
    "compositions/COMPOSED-场景画布_囚徒困境.yaml",
    "compositions/COMPOSED-塞翁失马_对立统一规律.yaml",
    "compositions/COMPOSED-奇货可居_供给需求均衡.yaml",
    "compositions/COMPOSED-居安思危_军形篇.yaml",
    "compositions/COMPOSED-庖丁解牛_道常无为.yaml",
    "compositions/COMPOSED-开源节流_生产者成本.yaml",
    "compositions/COMPOSED-徙木立信_机制设计.yaml",
    "compositions/COMPOSED-愚公移山_质量互变规律.yaml",
    "compositions/COMPOSED-掩耳盗铃_诚意.yaml",
    "compositions/COMPOSED-数据治理_机制设计.yaml",
    "compositions/COMPOSED-机制设计_场景思维协议.yaml",
    "compositions/COMPOSED-杯酒释兵权_机制设计.yaml",
    "compositions/COMPOSED-格物致知_格物.yaml",
    "compositions/COMPOSED-物极必反_否定之否定.yaml",
    "compositions/COMPOSED-生命周期适配_走为上.yaml",
    "compositions/COMPOSED-田忌赛马_猎鹿博弈.yaml",
    "compositions/COMPOSED-画蛇添足_持而盈之.yaml",
    "compositions/COMPOSED-相反相成_同一性与斗争性.yaml",
    "compositions/COMPOSED-知己知彼_谋攻篇.yaml",
    "compositions/COMPOSED-纲举目张_机制设计.yaml",
    "compositions/COMPOSED-纸上谈兵_实践第一.yaml",
    "compositions/COMPOSED-走为上_囚徒困境.yaml",
    "compositions/COMPOSED-走为上_围魏救赵.yaml",
    "compositions/COMPOSED-走为上_猎鹿博弈.yaml",
    "compositions/COMPOSED-远交近攻_三十六计.yaml",
    "compositions/COMPOSED-防微杜渐_其安易持.yaml",
    "compositions/COMPOSED-鹬蚌相争_囚徒困境.yaml",
    # SLUGNORM-001 步1（2026-12-06）：内部版退役出公域——谈判者内部编译版（净名位已归-PUB对外版）、
    # 审查请求函、二次送审函（内部流程件含内部编号）撤出公域白名单；⛔删文件（仓内留存原件）。

    "engineering-three/dependability/C1-设计预防公理.yaml",
    "engineering-three/dependability/C2-系统效能权衡.yaml",
    "engineering-three/dependability/C3-全生命周期协议.yaml",
    "engineering-three/dependability/C4-失效模式分析.yaml",
    "engineering-three/dependability/C5-容错降额设计.yaml",
    "engineering-three/dependability/C6-建模预计决策.yaml",
    "engineering-three/dependability/C7-增长验证分离.yaml",
    "engineering-three/dependability/C8-失效数据闭环.yaml",
    "engineering-three/fusion/COMPOSED-AGENTSAFETY-20260830-01.yaml",
    "engineering-three/fusion/COMPOSED-AGENTSAFETY-20260830-02.yaml",
    "engineering-three/fusion/COMPOSED-AGENTSAFETY-20260830-03.yaml",
    "engineering-three/fusion/COMPOSED-AGENTSAFETY-20260830-04.yaml",
    "engineering-three/fusion/COMPOSED-AGENTSAFETY-20260830-05.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-01.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-02.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-03.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-04.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-05.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-06.yaml",
    "engineering-three/fusion_scene/COMPOSED-SCENESAFETY-20260830-07.yaml",
    "engineering-three/fusion_tdca/COMPOSED-TDCAGATE-20260830-01.yaml",
    "engineering-three/fusion_tdca/COMPOSED-TDCAGATE-20260830-02.yaml",
    "engineering-three/fusion_tdca/COMPOSED-TDCAGATE-20260830-03.yaml",
    "engineering-three/fusion_tdca/COMPOSED-TDCAGATE-20260830-04.yaml",
    "engineering-three/grey/B1-灰度世界观.yaml",
    "engineering-three/grey/B2-白化收敛思维.yaml",
    "engineering-three/grey/B3-冲击扰动缓冲.yaml",
    "engineering-three/grey/B4-序列生成思维.yaml",
    "engineering-three/grey/B5-灰色关联分析.yaml",
    "engineering-three/grey/B6-灰色聚类评估.yaml",
    "engineering-three/grey/B7-GM建模决策.yaml",
    "engineering-three/grey/B8-灰靶决策思维.yaml",
    "engineering-three/grey/B9-滚动白化控制.yaml",
    "engineering-three/trial/A1-惟一差异原则.yaml",
    "engineering-three/trial/A2-误差控制三支柱.yaml",
    "engineering-three/trial/A3-试验生命周期四阶段.yaml",
    "engineering-three/trial/A4-设计选择决策树.yaml",
    "engineering-three/trial/A5-变异分解思维.yaml",
    "engineering-three/trial/A6-稳健性评估思维.yaml",
    "engineering-three/trial/A7-试验陷阱防御.yaml",
    "engineering-three/trial/A8-试验检查门控.yaml",
    "engineering-three/编译清单-工程三协议系列-2026-08-30.md",
    "games/第01博弈-囚徒困境.yaml",
    "games/第02博弈-猎鹿博弈.yaml",
    "games/第03博弈-斗鸡博弈.yaml",
    "games/第04博弈-最后通牒博弈.yaml",
    # DOCNAME-001（L1SI225）：甲类 A2 空格整改——半角括号改全角（空格随除），内容字节未动
    "hundred_schools/2026-08-30/第13百家-周易（五经首经·变易思维）.yaml",
    "hundred_schools/COMPOSED-道德经_可审计决策.yaml",
    "hundred_schools/daodejing/COMPOSED-第36章_可审计顺势决策.yaml",
    "hundred_schools/daodejing/daodejing_manifest.yaml",
    "hundred_schools/daodejing/第01章-道可道非常道.yaml",
    "hundred_schools/daodejing/第02章-美恶相生.yaml",
    "hundred_schools/daodejing/第03章-不尚贤.yaml",
    "hundred_schools/daodejing/第04章-道冲.yaml",
    "hundred_schools/daodejing/第05章-天地不仁.yaml",
    "hundred_schools/daodejing/第06章-谷神不死.yaml",
    "hundred_schools/daodejing/第07章-天长地久.yaml",
    "hundred_schools/daodejing/第08章-上善若水.yaml",
    "hundred_schools/daodejing/第09章-持而盈之.yaml",
    "hundred_schools/daodejing/第10章-载营魄抱一.yaml",
    "hundred_schools/daodejing/第11章-三十辐共一毂.yaml",
    "hundred_schools/daodejing/第12章-五色令人目盲.yaml",
    "hundred_schools/daodejing/第13章-宠辱若惊.yaml",
    "hundred_schools/daodejing/第14章-夷希微混一.yaml",
    "hundred_schools/daodejing/第15章-古之善为士者.yaml",
    "hundred_schools/daodejing/第16章-致虚极守静笃.yaml",
    "hundred_schools/daodejing/第17章-太上不知有之.yaml",
    "hundred_schools/daodejing/第18章-大道废有仁义.yaml",
    "hundred_schools/daodejing/第19章-绝圣弃智.yaml",
    "hundred_schools/daodejing/第20章-绝学无忧.yaml",
    "hundred_schools/daodejing/第21章-孔德之容.yaml",
    "hundred_schools/daodejing/第22章-曲则全.yaml",
    "hundred_schools/daodejing/第23章-希言自然.yaml",
    "hundred_schools/daodejing/第24章-企者不立.yaml",
    "hundred_schools/daodejing/第25章-有物混成.yaml",
    "hundred_schools/daodejing/第26章-重为轻根.yaml",
    "hundred_schools/daodejing/第27章-善行无辙迹.yaml",
    "hundred_schools/daodejing/第28章-知其雄守其雌.yaml",
    "hundred_schools/daodejing/第29章-将欲取天下.yaml",
    "hundred_schools/daodejing/第30章-以道佐人主.yaml",
    "hundred_schools/daodejing/第31章-夫兵者不祥之器.yaml",
    "hundred_schools/daodejing/第32章-道常无名.yaml",
    "hundred_schools/daodejing/第33章-知人者智.yaml",
    "hundred_schools/daodejing/第34章-大道泛兮.yaml",
    "hundred_schools/daodejing/第35章-执大象.yaml",
    "hundred_schools/daodejing/第36章-将欲歙之.yaml",
    "hundred_schools/daodejing/第37章-道常无为.yaml",
    "hundred_schools/daodejing/第38章-上德不德.yaml",
    "hundred_schools/daodejing/第39章-昔之得一者.yaml",
    "hundred_schools/daodejing/第40章-反者道之动.yaml",
    "hundred_schools/daodejing/第41章-上士闻道.yaml",
    "hundred_schools/daodejing/第42章-道生一.yaml",
    "hundred_schools/daodejing/第43章-天下之至柔.yaml",
    "hundred_schools/daodejing/第44章-名与身孰亲.yaml",
    "hundred_schools/daodejing/第45章-大成若缺.yaml",
    "hundred_schools/daodejing/第46章-天下有道.yaml",
    "hundred_schools/daodejing/第47章-不出户知天下.yaml",
    "hundred_schools/daodejing/第48章-为学日益.yaml",
    "hundred_schools/daodejing/第49章-圣人无常心.yaml",
    "hundred_schools/daodejing/第50章-出生入死.yaml",
    "hundred_schools/daodejing/第51章-道生之德畜之.yaml",
    "hundred_schools/daodejing/第52章-天下有始.yaml",
    "hundred_schools/daodejing/第53章-使我介然有知.yaml",
    "hundred_schools/daodejing/第54章-善建者不拔.yaml",
    "hundred_schools/daodejing/第55章-含德之厚.yaml",
    "hundred_schools/daodejing/第56章-知者不言.yaml",
    "hundred_schools/daodejing/第57章-以正治国.yaml",
    "hundred_schools/daodejing/第58章-其政闷闷.yaml",
    "hundred_schools/daodejing/第59章-治人事天莫若啬.yaml",
    "hundred_schools/daodejing/第60章-治大国若烹小鲜.yaml",
    "hundred_schools/daodejing/第61章-大国者下流.yaml",
    "hundred_schools/daodejing/第62章-道者万物之奥.yaml",
    "hundred_schools/daodejing/第63章-为无为.yaml",
    "hundred_schools/daodejing/第64章-其安易持.yaml",
    "hundred_schools/daodejing/第65章-古之善为道者.yaml",
    "hundred_schools/daodejing/第66章-江海百谷王.yaml",
    "hundred_schools/daodejing/第67章-我有三宝.yaml",
    "hundred_schools/daodejing/第68章-善为士者不武.yaml",
    "hundred_schools/daodejing/第69章-用兵有言.yaml",
    "hundred_schools/daodejing/第70章-吾言甚易知.yaml",
    "hundred_schools/daodejing/第71章-知不知上.yaml",
    "hundred_schools/daodejing/第72章-民不畏威.yaml",
    "hundred_schools/daodejing/第73章-勇于敢则杀.yaml",
    "hundred_schools/daodejing/第74章-民不畏死.yaml",
    "hundred_schools/daodejing/第75章-民之饥.yaml",
    "hundred_schools/daodejing/第76章-人之生也柔弱.yaml",
    "hundred_schools/daodejing/第77章-天之道.yaml",
    "hundred_schools/daodejing/第78章-天下莫柔弱于水.yaml",
    "hundred_schools/daodejing/第79章-和大怨.yaml",
    "hundred_schools/daodejing/第80章-小国寡民.yaml",
    "hundred_schools/daodejing/第81章-信言不美.yaml",
    "hundred_schools/daxue/COMPOSED-第03目_知止决策.yaml",
    "hundred_schools/daxue/daxue_manifest.yaml",
    "hundred_schools/daxue/第01目-明明德.yaml",
    "hundred_schools/daxue/第02目-亲民.yaml",
    "hundred_schools/daxue/第03目-止于至善.yaml",
    "hundred_schools/daxue/第04目-格物.yaml",
    "hundred_schools/daxue/第05目-致知.yaml",
    "hundred_schools/daxue/第06目-诚意.yaml",
    "hundred_schools/daxue/第07目-正心.yaml",
    "hundred_schools/daxue/第08目-修身.yaml",
    "hundred_schools/daxue/第09目-齐家.yaml",
    "hundred_schools/daxue/第10目-治国.yaml",
    "hundred_schools/daxue/第11目-平天下.yaml",
    "hundred_schools/fajia/fajia_manifest.yaml",
    "hundred_schools/fajia/第01条-法.yaml",
    "hundred_schools/fajia/第02条-术.yaml",
    "hundred_schools/fajia/第03条-势.yaml",
    "hundred_schools/fajia/第04条-法术势合一.yaml",
    "hundred_schools/fajia/第05条-刑名参同.yaml",
    "hundred_schools/fajia/第06条-二柄.yaml",
    "hundred_schools/fajia/第07条-明主治吏不治民.yaml",
    "hundred_schools/fajia/第08条-耕战.yaml",
    "hundred_schools/fajia/第09条-不法古不循今.yaml",
    "hundred_schools/fajia/第10条-自利人性.yaml",
    "hundred_schools/hundred_schools_manifest.yaml",
    "hundred_schools/lunyu/COMPOSED-第12篇_克己守礼决策.yaml",
    "hundred_schools/lunyu/lunyu_manifest.yaml",
    "hundred_schools/lunyu/第01篇-学而.yaml",
    "hundred_schools/lunyu/第02篇-为政.yaml",
    "hundred_schools/lunyu/第03篇-八佾.yaml",
    "hundred_schools/lunyu/第04篇-里仁.yaml",
    "hundred_schools/lunyu/第05篇-公冶长.yaml",
    "hundred_schools/lunyu/第06篇-雍也.yaml",
    "hundred_schools/lunyu/第07篇-述而.yaml",
    "hundred_schools/lunyu/第08篇-泰伯.yaml",
    "hundred_schools/lunyu/第09篇-子罕.yaml",
    "hundred_schools/lunyu/第10篇-乡党.yaml",
    "hundred_schools/lunyu/第11篇-先进.yaml",
    "hundred_schools/lunyu/第12篇-颜渊.yaml",
    "hundred_schools/lunyu/第13篇-子路.yaml",
    "hundred_schools/lunyu/第14篇-宪问.yaml",
    "hundred_schools/lunyu/第15篇-卫灵公.yaml",
    "hundred_schools/lunyu/第16篇-季氏.yaml",
    "hundred_schools/lunyu/第17篇-阳货.yaml",
    "hundred_schools/lunyu/第18篇-微子.yaml",
    "hundred_schools/lunyu/第19篇-子张.yaml",
    "hundred_schools/lunyu/第20篇-尧曰.yaml",
    "hundred_schools/mengzi/mengzi_manifest.yaml",
    "hundred_schools/mengzi/第01条-性善论.yaml",
    "hundred_schools/mengzi/第02条-四端说.yaml",
    "hundred_schools/mengzi/第03条-良知良能.yaml",
    "hundred_schools/mengzi/第04条-不忍人之心.yaml",
    "hundred_schools/mengzi/第05条-浩然之气.yaml",
    "hundred_schools/mengzi/第06条-养气知言.yaml",
    "hundred_schools/mengzi/第07条-大丈夫人格.yaml",
    "hundred_schools/mengzi/第08条-王道仁政.yaml",
    "hundred_schools/mengzi/第09条-民贵君轻.yaml",
    "hundred_schools/mengzi/第10条-义利之辨.yaml",
    "hundred_schools/mengzi/第11条-与民同乐.yaml",
    "hundred_schools/mengzi/第12条-仁政井田.yaml",
    "hundred_schools/mingjia/mingjia_manifest.yaml",
    "hundred_schools/mingjia/第01条-名实之辨.yaml",
    "hundred_schools/mingjia/第02条-指物论.yaml",
    "hundred_schools/mingjia/第03条-白马非马.yaml",
    "hundred_schools/mingjia/第04条-坚白论.yaml",
    "hundred_schools/mingjia/第05条-通变论.yaml",
    "hundred_schools/mingjia/第06条-合同异.yaml",
    "hundred_schools/mingjia/第07条-历物十事.yaml",
    "hundred_schools/mojia/mojia_manifest.yaml",
    "hundred_schools/mojia/第01条-兼爱.yaml",
    "hundred_schools/mojia/第02条-非攻.yaml",
    "hundred_schools/mojia/第03条-天志.yaml",
    "hundred_schools/mojia/第04条-明鬼.yaml",
    "hundred_schools/mojia/第05条-尚贤.yaml",
    "hundred_schools/mojia/第06条-尚同.yaml",
    "hundred_schools/mojia/第07条-节用.yaml",
    "hundred_schools/mojia/第08条-节葬.yaml",
    "hundred_schools/mojia/第09条-非乐.yaml",
    "hundred_schools/mojia/第10条-非命.yaml",
    "hundred_schools/mojia/第11条-三表法.yaml",
    "hundred_schools/sunzi/sunzi_manifest.yaml",
    "hundred_schools/sunzi/sunzi_real/第01篇-计篇-real.yaml",
    "hundred_schools/sunzi/第01篇-计篇.yaml",
    "hundred_schools/sunzi/第02篇-作战篇.yaml",
    "hundred_schools/sunzi/第03篇-谋攻篇.yaml",
    "hundred_schools/sunzi/第04篇-军形篇.yaml",
    "hundred_schools/sunzi/第05篇-兵势篇.yaml",
    "hundred_schools/sunzi/第06篇-虚实篇.yaml",
    "hundred_schools/sunzi/第07篇-军争篇.yaml",
    "hundred_schools/sunzi/第08篇-九变篇.yaml",
    "hundred_schools/sunzi/第09篇-行军篇.yaml",
    "hundred_schools/sunzi/第10篇-地形篇.yaml",
    "hundred_schools/sunzi/第11篇-九地篇.yaml",
    "hundred_schools/sunzi/第12篇-火攻篇.yaml",
    "hundred_schools/sunzi/第13篇-用间篇.yaml",
    "hundred_schools/xunzi/xunzi_manifest.yaml",
    "hundred_schools/xunzi/第01条-性恶论.yaml",
    "hundred_schools/xunzi/第02条-化性起伪.yaml",
    "hundred_schools/xunzi/第03条-解蔽.yaml",
    "hundred_schools/xunzi/第04条-劝学.yaml",
    "hundred_schools/xunzi/第05条-积善成德.yaml",
    "hundred_schools/xunzi/第06条-锲而不舍.yaml",
    "hundred_schools/xunzi/第07条-隆礼.yaml",
    "hundred_schools/xunzi/第08条-礼法并施.yaml",
    "hundred_schools/xunzi/第09条-隆礼重法.yaml",
    "hundred_schools/xunzi/第10条-制天命而用之.yaml",
    "hundred_schools/xunzi/第11条-正名.yaml",
    "hundred_schools/xunzi/第12条-群分.yaml",
    "hundred_schools/yinyangjia/yinyangjia_manifest.yaml",
    "hundred_schools/yinyangjia/第01条-五行.yaml",
    "hundred_schools/yinyangjia/第02条-相生相克.yaml",
    "hundred_schools/yinyangjia/第03条-阴阳消息.yaml",
    "hundred_schools/yinyangjia/第04条-四时.yaml",
    "hundred_schools/yinyangjia/第05条-五德终始.yaml",
    "hundred_schools/yinyangjia/第06条-大九州.yaml",
    "hundred_schools/yinyangjia/第07条-天人感应.yaml",
    "hundred_schools/zhongyong/zhongyong_manifest.yaml",
    "hundred_schools/zhongyong/第01条-天命之谓性.yaml",
    "hundred_schools/zhongyong/第02条-致中和.yaml",
    "hundred_schools/zhongyong/第03条-中庸.yaml",
    "hundred_schools/zhongyong/第04条-慎独.yaml",
    "hundred_schools/zhongyong/第05条-诚者天之道.yaml",
    "hundred_schools/zhongyong/第06条-诚明.yaml",
    "hundred_schools/zhongyong/第07条-择善固执.yaml",
    "hundred_schools/zhongyong/第08条-诚则形.yaml",
    "hundred_schools/zhongyong/第09条-时中.yaml",
    "hundred_schools/zhongyong/第10条-素位而行.yaml",
    "hundred_schools/zhongyong/第11条-至诚如神.yaml",
    "hundred_schools/zhongyong/第12条-中庸不可能.yaml",
    "hundred_schools/zhongyong/第13条-三重.yaml",
    # DOCNAME-001（L1SI225）：甲类 A2 空格整改——半角括号改全角（空格随除），内容字节未动
    "hundred_schools/第01百家-道德经（道家根本经典）.yaml",
    "marxism/COMPOSED-毛泽东思想_实事求是两结合.yaml",
    "marxism/第01条-物质第一性.yaml",
    "marxism/第02条-对立统一规律.yaml",
    "marxism/第03条-质量互变规律.yaml",
    "marxism/第04条-否定之否定.yaml",
    "marxism/第05条-普遍联系.yaml",
    "marxism/第06条-永恒发展.yaml",
    "marxism/第07条-矛盾普遍性.yaml",
    "marxism/第08条-矛盾特殊性.yaml",
    "marxism/第09条-主要矛盾与矛盾主要方面.yaml",
    "marxism/第10条-同一性与斗争性.yaml",
    "marxism/第11条-对抗在矛盾中的地位.yaml",
    "marxism/第12条-实践第一.yaml",
    "marxism/第13条-认识辩证运动.yaml",
    "marxism/第14条-实事求是.yaml",
    "marxism/第15条-真理相对绝对.yaml",
    "mechanism_design/第01机制-机制设计.yaml",
    "microeconomics/第01条-供给与需求·均衡.yaml",
    "microeconomics/第02条-需求弹性.yaml",
    "microeconomics/第03条-消费者选择·效用最大化.yaml",
    "microeconomics/第04条-收入与替代效应.yaml",
    "microeconomics/第05条-生产者理论·成本.yaml",
    "microeconomics/第06条-完全竞争.yaml",
    "microeconomics/第07条-垄断.yaml",
    "microeconomics/第08条-寡头·策略互动.yaml",
    "microeconomics/第09条-垄断竞争.yaml",
    "microeconomics/第10条-一般均衡与福利.yaml",
    "microeconomics/第11条-外部性·科斯.yaml",
    "microeconomics/第12条-公共品与信息不对称.yaml",
    "scenario/第01场景-场景思维协议.yaml",
    "scenario/第02场景-场景画布.yaml",
    "scenario/第03场景-认知涌现.yaml",
    "scenario/第04场景-嵌套法则.yaml",
    "scenario/第05场景-生命周期适配.yaml",
    "scenario/第06场景-数据治理.yaml",
    "scenario/第07场景-认知模型衔接.yaml",
    "stratagems/bindings/打草惊蛇-场景A-侦查试探.yaml",
    "stratagems/bindings/打草惊蛇-场景B-暴露警示.yaml",
    "stratagems/第01计-瞒天过海.yaml",
    "stratagems/第02计-围魏救赵.yaml",
    "stratagems/第03计-借刀杀人.yaml",
    "stratagems/第04计-以逸待劳.yaml",
    "stratagems/第05计-趁火打劫.yaml",
    "stratagems/第06计-声东击西.yaml",
    "stratagems/第07计-无中生有.yaml",
    "stratagems/第08计-暗度陈仓.yaml",
    "stratagems/第09计-隔岸观火.yaml",
    "stratagems/第10计-笑里藏刀.yaml",
    "stratagems/第11计-李代桃僵.yaml",
    "stratagems/第12计-顺手牵羊.yaml",
    "stratagems/第13计-打草惊蛇.yaml",
    "stratagems/第14计-借尸还魂.yaml",
    "stratagems/第15计-调虎离山.yaml",
    "stratagems/第16计-欲擒故纵.yaml",
    "stratagems/第17计-抛砖引玉.yaml",
    "stratagems/第18计-擒贼擒王.yaml",
    "stratagems/第19计-釜底抽薪.yaml",
    "stratagems/第20计-浑水摸鱼.yaml",
    "stratagems/第21计-金蝉脱壳.yaml",
    "stratagems/第22计-关门捉贼.yaml",
    "stratagems/第23计-远交近攻.yaml",
    "stratagems/第24计-假道伐虢.yaml",
    "stratagems/第25计-偷梁换柱.yaml",
    "stratagems/第26计-指桑骂槐.yaml",
    "stratagems/第27计-假痴不癫.yaml",
    "stratagems/第28计-上屋抽梯.yaml",
    "stratagems/第29计-树上开花.yaml",
    "stratagems/第30计-反客为主.yaml",
    "stratagems/第31计-美人计.yaml",
    "stratagems/第32计-空城计.yaml",
    "stratagems/第33计-反间计.yaml",
    "stratagems/第34计-苦肉计.yaml",
    "stratagems/第35计-连环计.yaml",
    "stratagems/第36计-走为上.yaml",
    # SLUGNORM-001 步1（2026-12-06）：tdca_core 清单（内部登记件）退役出公域白名单；⛔删文件（仓内留存）。
    "tdca_core/第01核心-生态准入与可信协作基协议.yaml",
    "tdca_core/第02核心-可审计自主决策协议.yaml",
    "tdca_core/第03核心-正和协作涌现协议.yaml",
    "麦肯锡思维协议.yaml",
    ),
    # TDCA-HANDOFF-EXEC-L1SI234-ADAPTPUB-001 §一/§二（依据位注释同前例；件名逐字取该令 §二 两表，
    # 人读六件取净名已去 D-x 前缀，机读十二件保留原名；件体逐字不动、逐件哈希以取件夹 _MANIFEST.md 为对账表；
    # 源目录 docs/adapt/ 待挂载——compose 加挂载与网关重建依该令 S-5 停手候放行，⛔ 自行改挂载/重启）
    "adapt": (
    "版权确权规则一致性清单.md",
    "登记规则对照表.md",
    "登记信息模板包.md",
    "接入方制度最小集清单.md",
    "字段级schema包.md",
    "交易信息公开范围与回传数据字典.md",
    "d1-consistency.json",
    "d2-rules.json",
    "d3-fields.json",
    "d3-example-ok.json",
    "d3-example-reject.json",
    "d5-aggregate.schema.json",
    "d5-detail.schema.json",
    "d5-registration.schema.json",
    "d5-relay.schema.json",
    "d5-trade-info.schema.json",
    "d6-public-fields.json",
    "d6-relay-dict.json",
    ),
    # LAWFACE-001-AMEND-1（同上令）：「法律原文」族三件——件名逐字取 docs/laws 现值
    # （README 元数据件不入；库面同件同字节已逐位核讫）。
    "laws": (
    "TDCA-LAW-CONST-12-18-宪法第十二条与十八条.md",
    "TDCA-LAW-COURT-AI-2026-10-法发2026-10号-涉人工智能纠纷案件意见-全文.md",
    "TDCA-LAW-TAX-ADMIN-63-66-税收征收管理法第六十三与六十六条.md",
    # 人工智能法（草案）法律原文草案入站（2027-01-02）：原文照录净面，laws 白名单 3→4
    "中华人民共和国人工智能法（草案）全文.md",
    ),
    # LAWFACE-001-AMEND-1（同上）：「适用说明」族五件——件名逐字取 docs/law-notes 现值
    # （README 元数据件不入；同上核讫）。
    "law-notes": (
    "TDCA-LAWNOTE-01-法发10号第19条3款-人工智能辅助文书之人工核实说明与担责.md",
    "TDCA-LAWNOTE-02-法发10号第12条-训练数据来源举证与审计轨迹.md",
    "TDCA-LAWNOTE-03-法发10号第13条-开源豁免三要件与发布准入.md",
    "TDCA-LAWNOTE-04-法发10号第14条-创造性贡献署名与权属.md",
    "TDCA-LAWNOTE-05-法发10号第18条-重复测试一致性与可复算判定.md",
    ),
    # LAWFACE-001-AMEND-1（同上）＋施工项 5（异审 C-1 厘清）：「术语」族一件——仅计
    # active 件 TDCA-TERMINOLOGY-REGISTRY.md（2026-12-08 由仓入站，与 10-27 yaml 快照
    # 并存、⛔ 覆盖⛔ 删）；快照留存但 ⛔ 计入 count；呈现首件即 active 件（⛔ 新旧混列）。
    "terms": (
    "TDCA-TERMINOLOGY-REGISTRY.md",
    ),
    # EXT2INGEST-001（2026-12-09，依智库侧补投件「EXT2INGEST-原文素材-两件」全文
    # ＋-886 停手报解除；非静默扩面）：「外部规则」族立族两件——净名入册、
    # 甲件为裁判要点摘录（⛔完整文书，件内已标注）、乙件为通知全文（日期两说件内双载，以落款为准）。
    "ext-rules": (
    "指导性案例三件裁判要点摘录（48号·输出数据文件格式之可保护性·49号·客观举证不能下之间接证明·279号·特有信息与界面高度近似之推定）.md",
    "工业和信息化部办公厅关于规范互联网数据中心业务计费管理工作的通知（工信厅信管函〔2026〕459号）.md",
    # EXTRULES-INGEST-001（2026-12-09，依 TDCA-REG-L1SI246-EXTRULES-INGEST-001 §四）：
    # 索引两件入册——法律文献清单（九组·✅4/◐2）＋政策全景目录（十二区·✅18/◐20/✕1，
    # ✕ 项依 E-1 ⛔装载）；index 类·⛔含裁决主张·法名文号照原文未改写。
    "TDCA适用法律文献清单（法律索引件·九组）.md",
    "TDCA政策全景目录（政策目录件·十二区）.md",
    # EXTINGEST-001（2026-12-10，依 TDCA-HANDOFF-EXEC-L1SI247-EXTINGEST-001 V1.1）：
    # 七件升档 verified 法条人读件入册——机读元数据层已剥离（关联规则/取径/备注/核验等级/版本与哈希），
    # 原文全文段与仓内件逐字一致（S-5 机验 7/7）；件在 docs/ext-rules/。
    "中华人民共和国电子签名法（2019修正）第十三、十四条.md",
    "中华人民共和国仲裁法（2025修订）第二十七、二十八条（附旧法对应条）.md",
    "中华人民共和国民法典第四百九十六条（格式条款）.md",
    "最高人民法院关于适用《中华人民共和国民法典》合同编通则若干问题的解释第十条（格式条款提示说明义务）.md",
    "保障中小企业款项支付条例（2025修订）第九条（付款期限）.md",
    "中华人民共和国涉外民事关系法律适用法第三、四十一条.md",
    "中华人民共和国个人信息保护法第四十七条（删除权）.md",
    # DIDINGEST-001（2026-12-16，依 TDCA-HANDOFF-EXEC-L1SI257-DIDINGEST-001 §二·
    # TDCA-REG-L1SI246-EXTRULES-INGEST-001 十一字段＋TDCA-AMEND-L1SI257-CCHKSTD-001-AMEND-1
    # 生效日标法更正）：DID 互通互认应用规定原文入册一件——全文照录（18,184 B），
    # 效力层级 dept-rule（十一部门联合印发·非国务院令）、核验 verified、生效日期 2027-03-01
    # 标明（⛔ 标「未生效」·⛔ not-yet）；件在 docs/ext-rules/。
    "分布式数字身份互通互认应用规定（国信办发文〔2026〕9号）.md",
    ),
}
# L1SI170-COPLIB-008：六件已去编号改写并自查零命中，显式排除整组撤除；
# _DENY_PATHS 机制保留（空表），后续精确排除仍走此前置通道。
_DENY_PATHS = {
    "cop-library": frozenset(),
}
_DENY_SET = frozenset(n for names in _DENY_PATHS.values() for n in names)
_PUBLIC_SET = frozenset(n for names in _PUBLIC_DOCS.values() for n in names)
_PUBLIC_FAMILY = {n: fam for fam, names in _PUBLIC_DOCS.items() for n in names}

# TAILCLEAN-001 项1（L1SI242，依 TDCA-RULING-L1SI242-TAILCLEAN-001/GSEQ-9949
# 创始人「把剩下的小事清掉，不要留尾巴」）：slug 跨族统一——documents[].slug
# 一律去 .md/.yaml 后缀（.json 机读件不在令面·保留原样）；
# 白名单键（文件名）一字不动：_read_doc 仍以文件名取件 fail-closed；
# 旧形态（带扩展名）→ 新 slug 之 301 见 _get_doc（照 SITETRIO-001/ROLEMASK-001
# 先例：路由面跳转非内容响应，落点保留 query；旧 URL 与书签保可用）。
_SLUG_EXTS = (".md", ".yaml")


def _display_slug(fname: str) -> str:
    """文件名 → 对外 slug：仅去 .md/.yaml 后缀（⛔ 动 .json；⛔ 动白名单键）。"""
    for _e in _SLUG_EXTS:
        if fname.endswith(_e):
            return fname[: -len(_e)]
    return fname


# 族 → 对外 slug（去扩展名）→ 文件名；逐族查重，冲突即启动失败（fail-closed）。
_FAMILY_SLUGS: dict[str, dict[str, str]] = {}
for _fam, _names in _PUBLIC_DOCS.items():
    _slug_map: dict[str, str] = {}
    for _fn in _names:
        _ds = _display_slug(_fn)
        if _ds in _slug_map:
            raise RuntimeError(
                f"TAILCLEAN-001 项1: 去扩展名后 slug 冲突 {_fam}/{_ds!r}（fail-closed，⛔ 静默覆盖）")
        _slug_map[_ds] = _fn
    _FAMILY_SLUGS[_fam] = _slug_map

# L1SI154-011 段C：清单显示名映射（⛔ 只改显示名，路径与 slug 一字不改，防断链）。
# 背景：008 段A 只换了六件内容、件名未变，文件名里的 V0.1-DRAFT 与内容面貌（V1.0-FROZEN已生效）
# 不符；相遇专章按 L1SI176 REPO-MAIN-SETTLE-001 §三取甲更正：对外通用件 CORPUS-059 真名在册，
# 条例本体（STD-SCENE-ENCOUNTER-001）留 docs/regulations/ 但⛔不入白名单——内部条例号自己用，名字不互借。
# 键必须是 _PUBLIC_SET 内的在册件名；未映射件显示名=文件名（默认行为不变）。
_DISPLAY_NAME = {
    "配置权市场规范（单一权威稿·中文人读版V1.0（现行））.md":
        "配置权市场规范（单一权威稿·中文人读版·V1.0（现行））.md",
    "配置权市场规范（英文人读版V1.0（现行））.md":
        "配置权市场规范（英文人读版·V1.0（现行））.md",
    "配置权市场规范（机读版V1.0（现行））.yaml":
        "配置权市场规范（机读版·V1.0（现行））.yaml",
    "TDCA注册登记制度（中文人读版V1.0（现行））.md":
        "TDCA注册登记制度（中文人读版·V1.0（现行））.md",
    "TDCA注册登记制度（英文人读版V1.0（现行））.md":
        "TDCA注册登记制度（英文人读版·V1.0（现行））.md",
    "TDCA注册登记制度（机读版V1.0（现行））.yaml":
        "TDCA注册登记制度（机读版·V1.0（现行））.yaml",
    # 相遇专章取甲：键＝在册件名 CORPUS-059 真名（自映射占位，口径见文件头注）
    "场景线相遇专章对外版单独件（V1.0已生效·十七条）.md":
        "场景线相遇专章对外版单独件（V1.0已生效·十七条）.md",
    # L1SI154-081：去内部批次字样（卷二纯版第N批…），显示名规则＝制度名（形态·版本）；slug/路径不动
    "身份可信等级认定条例对外版.md":
        "身份可信等级认定条例对外版（V1.0已生效）.md",
    "智能体定义条例对外版（二十一条·V1.0已生效）.md":
        "智能体定义条例对外版（V1.0已生效·二十一条）.md",
    # L1SI154-028：六卡三卷入册（显示名加「流程卡 ·」「说明卷 ·」前缀；slug/路径不动）
    "流程环节卡发现（五问·六类失败·第4张卡）.md":
        "流程卡 · 发现（五问 · 六类失败）.md",
    "流程环节卡相遇（五问·六类失败·第5张卡）.md":
        "流程卡 · 相遇（五问 · 六类失败）.md",
    "流程环节卡握手（五问·七类失败·第6张卡）.md":
        "流程卡 · 握手（五问 · 七类失败）.md",
    "流程环节卡签约（五问·七类失败·第7张卡）.md":
        "流程卡 · 签约（五问 · 七类失败）.md",
    "流程环节卡交付（五问·七类失败·第8张卡）.md":
        "流程卡 · 交付（五问 · 七类失败）.md",
    "流程环节卡验收（五问·七类失败·第9张卡）.md":
        "流程卡 · 验收（五问 · 七类失败）.md",
    "卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md":
        "说明卷 · 卷四 治理卷（谁定规则／怎么改／怎么监督／争议边界）.md",
    "卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md":
        "说明卷 · 卷五 同构卷（制度与技术同构／本体同构／场景嵌套）.md",
    "卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md":
        "说明卷 · 卷六 助手与入口（三类入口／助手四步接入／代签红线）.md",
    # CCHKV10-DEPLOY-001（L1SI257，2026-12-17）：合规检查规范 V1.0-FROZEN 对外净面版显示名
    # （键＝在册件名；值取净名·⛔件号/内部编号入显示名——照 WPPUB-002 口径）
    "TDCA-STD-CCHK-001-合规检查规范（对外净面版·V1.0-FROZEN）.md":
        "合规检查规范（V1.0-FROZEN·已签批生效）.md",
    "中华人民共和国人工智能法（草案）全文.md":
        "中华人民共和国人工智能法（草案）〔法律草案（一审公开征求意见稿）〕.md",
}
assert all(n in _PUBLIC_SET for n in _DISPLAY_NAME), "显示名映射键必须是在册件名"

_RATE_LIMIT_PER_MIN = 60

# ---------------------------------------------------------------------
# 限流（进程内滑动窗口；单 worker 部署下足够，防枚举非防攻击）
# ---------------------------------------------------------------------
_hits: dict[str, list] = {}
_hits_lock = threading.Lock()


def _rate_limited(ip: str) -> bool:
    now = time.monotonic()
    with _hits_lock:
        lst = _hits.setdefault(ip, [])
        cutoff = now - 60.0
        while lst and lst[0] < cutoff:
            lst.pop(0)
        if len(lst) >= _RATE_LIMIT_PER_MIN:
            return True
        lst.append(now)
        return False


# ---------------------------------------------------------------------
# 件目录解析：容器内只读挂载（/docs/<族目录>）为单一事实源；
# 本地/测试可用 TDCA_PUBLIC_DOCS_DIR 指向等价目录（⛔ 生产不设）
# ---------------------------------------------------------------------
def _docs_dir(family: str = _FAMILY) -> Path | None:
    override = os.environ.get("TDCA_PUBLIC_DOCS_DIR", "").strip()
    if override:
        # 测试覆盖：所有族共用一个等价目录（夹具平铺全部在册件）
        p = Path(override)
        return p if p.is_dir() else None
    sub = _FAMILY_DIRS.get(family)
    if not sub:
        return None
    here = Path(__file__).resolve()
    for parent in (here.parents[3], here.parents[2], here.parents[1]):
        cand = parent / "docs" / sub
        if cand.is_dir():
            return cand
    return None


def _read_doc(filename: str, family: str | None = None) -> tuple[bytes, str] | None:
    """读在册公开件（⛔ 绝不越出清单）；返回 (bytes, sha256) 或 None。
    L1SI213-REG-FAMMAP-001：族判定键改二元组——family 给定时按「件名 in _PUBLIC_DOCS[族]」判定、
    取件目录由传入族决定（跨族同名件各自可读）；family 未给保留旧行为（_PUBLIC_FAMILY 单值回退）。"""
    if filename in _DENY_SET:  # L1SI170-COPLIB-007：显式排除前置，硬 404
        return None
    if family is not None:
        if filename not in _PUBLIC_DOCS.get(family, ()):
            return None
        d = _docs_dir(family)
    else:
        if filename not in _PUBLIC_SET:
            return None
        d = _docs_dir(_PUBLIC_FAMILY.get(filename, _FAMILY))
    if d is None:
        return None
    fpath = d / filename
    try:
        raw = fpath.read_bytes()
    except OSError:
        return None
    # 纵深防御（防路径穿越）：白名单件可含子路径（cop-library 族），解析后须仍在族目录内
    try:
        if not fpath.is_file() or not fpath.resolve().is_relative_to(d.resolve()):
            return None
    except OSError:
        return None
    return raw, hashlib.sha256(raw).hexdigest()


_VERSION_RE = re.compile(r"V\d+\.\d+(?:-[A-Z0-9.]+)*")
_YAML_VERSION_RE = re.compile(r"^version:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", re.M)
# NAEX-001（L1SI246-VERSION-002，取乙裁定）：认「显式 N-A」为合格 version 值——
# 件首须出现 version:/版本:（可带引号/JSON 引号）后接 N-A 之独立标注行，⛔ 不裸认正文里的 N-A 字样。
_NA_VERSION_RE = re.compile(r"^\s*[\"']?(?:version|版本)[\"']?\s*[:：]\s*['\"]?N-A[\"']?\s*,?\s*$",
                            re.M | re.IGNORECASE)


def _version_of(filename: str, text: str) -> str | None:
    """版本读件内真实值（best-effort；⛔ 不硬编码）。N-A 认显式标注（NAEX-001）。
    WINDOW-EXPAND（L1SI246-VERSION-003 批2）：取数窗由「件首 30 行／yaml 前 2000 字符」
    扩至全文扫（读法层，非口径变）——批2 件内 V 字样在窗后者，扩窗后取原值，⛔ 造号。"""
    if filename.endswith(".yaml"):
        m = _YAML_VERSION_RE.search(text)
        if m:
            return m.group(1).strip()
    m = _VERSION_RE.search(text)
    if m:
        return m.group(0)
    m = _NA_VERSION_RE.search(text)
    return "N-A" if m else None


# VMEND-001：139 件公开文档的仓端最近提交，逐件由 git log -1 实读。
# 键为（族, 白名单件名）；只在既有 documents 条目末尾追加 repo_commit，不另立公开面。
_DOC_REPO_COMMITS = {
    ('whitepapers', 'TDCA-AI-GOVERNANCE-WP-001.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('whitepapers', 'TDCA-COG-WP-001.md'): 'e5fecf5f4ebd51f74545760c88c57d9782cf9883',
    ('whitepapers', 'TDCA-WP-L1SI243-AGENTOPS-003.md'): '0bd98c14377659a1d04fde1b651e35f38bfd9d55',
    ('papers', 'TDCA-FUNCTION-WP-002-APPX-G-附录G-制度大模型与制度孪生函数化登记.md'): 'e5fecf5f4ebd51f74545760c88c57d9782cf9883',
    ('papers', 'TDCA-FUNCTION-WP-002-函数白皮书.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('papers', 'TDCA-MATH-WP-REV-001-数学基础白皮书修订本.md'): 'e5fecf5f4ebd51f74545760c88c57d9782cf9883',
    ('papers', 'TDCA-MONOGRAPH-COP-001.md'): '36fd74cb2dd542c338f4ceda7ae437c5f2d2bc20',
    ('papers', 'TDCA-MONOGRAPH-IT-001.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('papers', 'TDCA-PAPER-ENGINEERING-PHILOSOPHY-001-工程哲学-English-V1.0.md'): 'e64936a178e6c3695c92f6cacc2385f990883b09',
    ('papers', 'TDCA-PAPER-ENGINEERING-PHILOSOPHY-001-工程哲学-中文版-V1.0.md'): 'e64936a178e6c3695c92f6cacc2385f990883b09',
    ('papers', 'TDCA-PAPER-FUNCTIONAL-LM-001.md'): 'e5fecf5f4ebd51f74545760c88c57d9782cf9883',
    ('papers', 'TDCA-PAPER-PHILOSOPHY-001-制度哲学-English-V1.0.md'): 'e64936a178e6c3695c92f6cacc2385f990883b09',
    ('papers', 'TDCA-PAPER-PHILOSOPHY-001-制度哲学-中文版-V1.0.md'): 'e64936a178e6c3695c92f6cacc2385f990883b09',
    ('papers', 'TDCA-WP-MATERIALISM-001.md'): '4421dea73753af3fad216981be7ce8c0c0b59367',
    ('papers', 'TDCA-paper-CN.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'TDCA-paper-EN.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'TDCA-MONOGRAPH-AGENT-001-智能体协作范式跃迁-对外净版（零星号禁符内部编号·与内部稿同源）.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('papers', 'TDCA-MONOGRAPH-COP-002-思维协议的运用-对外净版（零星号禁符内部编号·与内部稿同源）.md'): 'f1053300756e3231410fa2d07cadcf753c5ca4ac',
    ('papers', 'TDCA-REPORT-U-RUN-FINAL-002-效用线注入实验报告-对外净版（零星号禁符内部编号·与内部稿同源）.md'): 'f1053300756e3231410fa2d07cadcf753c5ca4ac',
    ('papers', 'TDCA-TOPIC-AGENT-CREATION-001-智能体创建论专题报告-V1.2-PUBLIC.md'): 'a977fe50298ce32673748407cf649ec1e93f944f',
    ('papers', 'TDCA-TOPIC-PARADIGM-001-主流智能体构建范式六分法-V1.2-PUBLIC.md'): 'f381f90b673e6c94db439dd46056e92f440a87f2',
    ('papers', 'TDCA-MONOGRAPH-SANDBOX-001-沙盒正反化合机制.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('papers', 'TDCA-MONOGRAPH-DC-001-REV-1-数字人民币智能体协作-修订版.md'): '36fd74cb2dd542c338f4ceda7ae437c5f2d2bc20',
    ('papers', 'TDCA-TREATISE-026-REV-002-复核修正版.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('papers', 'tdca-paper-realtime-001/TDCA-PAPER-REALTIME-001-V1.3-PUBLISH-快慢系统制度均衡.md'): '5faaaaba346d5f5cf656f0f6aea5354d2728a8e5',
    ('papers', 'tdca-proposal-anchor-001/TDCA-PROPOSAL-ANCHOR-001-V1.4-PUBLISH-断言锚点与判例层机制.md'): '5faaaaba346d5f5cf656f0f6aea5354d2728a8e5',
    ('papers', 'TDCA-FUNCTION-WP-002-APPX-E-附录E-公理化基础-PUBLISH.md'): '4ec55e588312ec39f335e2f35cc274fafa3c7588',
    ('papers', 'TDCA-PROTOCOL-CCP-001-V1.0-13章补落版-PUBLISH.md'): '4ec55e588312ec39f335e2f35cc274fafa3c7588',
    ('papers', 'TTRN-001-PUBLISH.md'): '9fbf11eb376f9f7dce5a1cb17dac21c6f877ae5c',
    ('papers', 'TDCA-RESEARCH-FULLCYCLE-EXPLICITERM-001-全周期管理×解释项替换研究件-PUBLISH.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('papers', '从盲推到逆推-一次校验器变更的完整工程闭环.md'): '36fd74cb2dd542c338f4ceda7ae437c5f2d2bc20',
    ('papers', 'evidence/E1_cross_model_consistency.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'evidence/E2_meter_verifiability.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'evidence/E3_tax_anchor.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'evidence/E4_dual_layer_interception.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'evidence/E5_external_anchor_vb.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'evidence/E6_model_independence.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('papers', 'evidence/EVIDENCE-INDEX.md'): 'ec7fa9603604cd0caf6cae50eb10acf4034bda6c',
    ('regulation', '配置权市场规范（单一权威稿·中文人读版V1.0（现行））.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '配置权市场规范（英文人读版V1.0（现行））.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '配置权市场规范（机读版V1.0（现行））.yaml'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', 'TDCA注册登记制度（中文人读版V1.0（现行））.md'): 'b547eaab612f91c5d99f68e7155c1dfee832ffd4',
    ('regulation', 'TDCA注册登记制度（英文人读版V1.0（现行））.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', 'TDCA注册登记制度（机读版V1.0（现行））.yaml'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '场景线相遇专章对外版单独件（V1.0已生效·十七条）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '可信协作宪法（对外可读版·V0.1·十条与序言四支柱）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', '可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', '可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', '身份可信等级认定条例对外版.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '身份可信等级认定条例英文人读版（十六条·V1.0·逐条对应中文）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', '身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '智能体定义条例对外版（二十一条·V1.0已生效）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '智能体定义条例英文人读版（二十一条·V1.0·逐条对应中文）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', '智能体定义条例机读版（本体与创世与主体与效用与生命周期·V1.0互见）.yaml'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡发现（五问·六类失败·第4张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡相遇（五问·六类失败·第5张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡握手（五问·七类失败·第6张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡签约（五问·七类失败·第7张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡交付（五问·七类失败·第8张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡验收（五问·七类失败·第9张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', 'IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '制度治理规范对外纯版（六判据链）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', '流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡授权配置（五问·七类失败·第1张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡结算计税（五问·七类失败·第2张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡谈判（五问·七类失败·第10张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡试错（五问·七类失败·第11张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡验证（五问·七类失败·第12张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡履约准备（五问·七类失败·第13张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡履约（五问·七类失败·第14张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡结算分配（五问·七类失败·第15张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '流程环节卡争议裁决（五问·七类失败·第17张卡）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '授权件模板对外版（中文人读·V1.0（现行）·八字段与四要件）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '存证（NCA）制度·对外节选版（V1.1）.md'): 'f9bd22543777d4a5a0a58f268ea7f2ebb7e39dc6',
    ('regulation', '官方可信认知资产登记·创世认知资产区块（V1.0·已登记）.md'): '0539231472b502940c0a0a583379524414b2e72e',
    ('regulation', 'TDCA-PUB-NCA-GENESIS-EVID-001-官方可信认知资产·创世区块完整证据（三块·算法·签批·自验）-对外版.md'): '0539231472b502940c0a0a583379524414b2e72e',
    ('regulation', '配置权市场授权追认附记.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', 'TDCA-TEMPLATE-AUTH-001-生效注记.md'): '55c692a7fee2f8119235bdf5ab9882658ee6dc83',
    ('regulation', '业务端节点接入与同构契约条例（对外公开版·V1.0）.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）.yaml'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '人机协作工作条例.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', 'TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', 'TDCA-PUB-CORPUS-044-Constitution-MACHINE-可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', 'TDCA-STD-SCENE-ENCOUNTER-001-场景线·相遇专章（机读版·V1.0已生效）.yaml'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', 'TDCA-TEMPLATE-AUTH-001-授权件模板（机读版V1.0-FROZEN）.yaml'): '1915e71ac1486124a4a688277dcd81f75af3e958',
    ('regulation', 'TDCA-TEMPLATE-AUTH-001-授权件模板（英文人读版V1.0-FROZEN）.md'): '1915e71ac1486124a4a688277dcd81f75af3e958',
    ('regulation', 'TDCA-PUB-CORPUS-046-IdentityTier-MACHINE-身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', 'TDCA-PUB-CORPUS-058-流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-059-场景线相遇专章对外版单独件（V1.0已生效·十七条·供站上替换旧草案版）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-083-流程环节卡发现（五问·六类失败·第4张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-084-流程环节卡相遇（五问·六类失败·第5张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-085-流程环节卡握手（五问·七类失败·第6张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-086-流程环节卡签约（五问·七类失败·第7张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-087-流程环节卡交付（五问·七类失败·第8张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-088-流程环节卡验收（五问·七类失败·第9张卡）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-090-卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-091-卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-092-卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-093-流程环节卡履约（五问·七类失败·第14张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-094-流程环节卡结算分配（五问·七类失败·第15张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-095-流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-096-流程环节卡争议裁决（五问·七类失败·第17张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-097-流程环节卡谈判（五问·七类失败·第10张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-098-流程环节卡试错（五问·七类失败·第11张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-099-流程环节卡验证（五问·七类失败·第12张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-100-流程环节卡履约准备（五问·七类失败·第13张卡）.md'): '76d78f94e6e160d8e30a656b33aaa11646d31681',
    ('regulation', 'TDCA-PUB-CORPUS-101-流程环节卡授权配置（五问·七类失败·第1张卡补五问版）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-102-流程环节卡结算计税（五问·七类失败·第2张卡补五问版）.md'): 'bd14f0461792fe42fcff69f9da42f8ca1781c768',
    ('regulation', 'TDCA-PUB-CORPUS-103-授权件模板对外版（中文人读·V1.0-FROZEN按签批更正版本面貌·八字段与四要件）.md'): 'ab1468ebff21a38f42acc25776b2d6e68d54dfbd',
    ('regulation', 'TDCA-PUB-CORPUS-104-人机协作工作条例（V1.0已生效）.md'): '3706206e87178b51079b73185ade664ce21451e1',
    ('regulation', 'TDCA-REG-NODE-ACCESS-001-COMPILED（对外公开版·V1.0）.yaml'): '935d652e4a2339b2fa6b5ffe2c563a30c708ec11',
    ('regulation', 'TDCA-REG-NODE-ACCESS-001（对外公开版·V1.0）.md'): '935d652e4a2339b2fa6b5ffe2c563a30c708ec11',
    ('regulation', '闭环结算条例.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '闭环结算管理办法.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '闭环结算操作规范.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '闭环结算流程.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '闭环结算模板集.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', '闭环结算材料清单.md'): 'c643de15d3c134a9b748b21d23a01a9c26283c44',
    ('regulation', 'TDCA-STD-CCHK-001-合规检查规范（对外净面版·V1.0-FROZEN）.md'): '3ec8902ee472fb5a69e4f80a7a167a2de876fc1f',
    ('regulation', '智能体定义条例对外版追加件（V1.1-ADD十三项·已生效）.md'): '915177342d69f8b4c419570af98aaac008593b88',
    ('regulation', '智能体定义条例英文追加人读版（V1.1-ADD十三项·逐条对应中文）.md'): '915177342d69f8b4c419570af98aaac008593b88',
    ('regulation', '安全问题清单规范（V2.0·已生效）.md'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '安全问题清单规范（机读版·V2.0·已生效）.yaml'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '安全技术实现方案（V2.0·已生效）.md'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '安全技术实现方案（机读版·V2.0·已生效）.yaml'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '正空间执行纪律与管理办法（V2.0·已生效）.md'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '正空间执行纪律与管理办法（机读版·V2.0·已生效）.yaml'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '执行对象组织定义与分类规范（V2.0·已生效）.md'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '执行对象组织定义与分类规范（机读版·V2.0·已生效）.yaml'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '正空间准入方案（V1.0·已生效）.md'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '正空间准入方案（机读版·V1.0·已生效）.yaml'): '6d47be127b13690550ab0f925db4958cb758418b',
    ('regulation', '合规规则包规则索引（compliance-core·v0.3.0）.md'): 'f03ba91e824bc52bce61e0f04c432e3a38f37001',
    ('regulation', 'TDCA-TEMPLATE-AUTH-001-授权件模板（中文人读版V1.0-FROZEN·四要件与固定格式八字段）.md'): '1915e71ac1486124a4a688277dcd81f75af3e958',
    # PUBSHELF-001：三件净面版入站提交（独立首提交落盘 docs/regulations，git log -1 可核）
    ('regulation', '刊例与成本管理规范.md'): '99725e3cf8373ba1e8a4641d221be95fbebc296f',
    ('regulation', '官方收费目录.md'): '99725e3cf8373ba1e8a4641d221be95fbebc296f',
    ('regulation', '节点类型细化.md'): '99725e3cf8373ba1e8a4641d221be95fbebc296f',
    ('regulation', '对外可复用资产包条例（V1.0·已生效）.md'): '4256bd5d242973dda7ea81de3d1008becfafe1c3',  # DEVGATE-SITEGO-001 净名入站首提交
    ('papers', 'TDCA跨主体多智能体可信协作-理论与工程实现-V1.0.md'): '50f9d3e3131a02394c0a7c8a5f050b1b24a04c12',  # 三篇工作论文入站首提交（净名 V1.0）
    ('papers', '场景效用、错配类型与专家准入定价-V1.0.md'): '50f9d3e3131a02394c0a7c8a5f050b1b24a04c12',  # 三篇工作论文入站首提交（净名 V1.0）
    ('papers', 'TDCA跨主体专家协作的经济学命题与工程边界-V1.0.md'): '50f9d3e3131a02394c0a7c8a5f050b1b24a04c12',  # 三篇工作论文入站首提交（净名 V1.0）
}
assert len(_DOC_REPO_COMMITS) == 146  # PUBSHELF-001：139→142；DEVGATE-SITEGO-001：142→143；papers 三件：143→146
assert all(re.fullmatch(r"[0-9a-f]{40}", _c) for _c in _DOC_REPO_COMMITS.values())


def _entry(filename: str, raw: bytes, sha: str, family: str) -> dict:
    text = raw.decode("utf-8", "replace")
    entry = {
        "family": family,
        "slug": _display_slug(filename),  # TAILCLEAN-001 项1：对外 slug 去 .md/.yaml
        "filename": filename,
        "display_name": _DISPLAY_NAME.get(filename, filename),  # 仅显示层；路径/slug 不改
        "version": _version_of(filename, text),
        "bytes": len(raw),
        "sha256": sha,
        "sha256_16": sha.upper()[:16],
    }
    # STATUSFIELDS-001（L1SI265）：regulation 族每件追加生效态两键（只加不改——
    # 既有键名/键序一字不动），取值出自唯一源 REG_DOC_STATUS（⛔ 端点层自写）。
    if family == "regulation":
        _st, _src = _REG_STATUS_BY_FNAME[filename]
        entry["effective_status"] = _st
        entry["effective_source"] = _src
    # VMEND-001：只加不改——既有键与顺序原样保留，提交号追加在条目尾部。
    # 仅令列三族使用既有 documents 对象；其他族条目形态不变。
    # ⛔ 新端点、⛔ 公开对照表、⛔ 件内自指写号。
    if family in ("whitepapers", "papers", "regulation"):
        entry["repo_commit"] = _DOC_REPO_COMMITS[(family, filename)]
    return entry


# STATUSFIELDS-001：regulation 族 件名→(生效态, 依据) 查表（源内派生，import 即验）
_REG_STATUS_BY_FNAME = {f: (s, src) for f, s, src in _REG_DOC_STATUS_SRC}


def _list_docs(family: str = _FAMILY) -> JSONResponse:
    entries = []
    for name in _PUBLIC_DOCS.get(family, ()):  # 未知族：空清单（路由层已 404，纵深防御）
        got = _read_doc(name, family)
        if got is None:
            # 已入站件缺失＝容器件异常：不静默减项，明示 fail-closed
            # L1SI153 段三②：error 机器字段设过渡期（两存：error＋detail＋code）——
            # DEPRECATED，下版删除；新判据一律读 code，⛔ 勿为新代码依赖 error
            return JSONResponse(
                with_code({"error": "DOC_SOURCE_UNAVAILABLE",
                           "detail": f"在册公开件暂不可读：{name}（文档源异常，已按 fail-closed 暂停列出）"}, 503),
                status_code=503)
        raw, sha = got
        entries.append(_entry(name, raw, sha, family))
    # FAMALIAS-001-AMEND-1 §S-0：分页实现随回滚撤除（AMEND-1 对 cop-library 只要求
    # 「报最小改动方案」，⛔ 实施）；默认形态整单照列一字不动。
    return JSONResponse({
        "family": family,
        "count": len(entries),
        "source": f"docs/{_FAMILY_DIRS.get(family, family)}（只读容器件·单一事实源）",
        "principle": f"只列已入站公开件（已入站公开件 {len(entries)} 件）；未入站与存证件不出现"
                     "（fail-closed）。分母口径：本面 count＝已入站公开件；族全集计数（含未入站件）"
                     "另见 GET /api/v1/library/families（TEXTFIX-001）",
        "documents": entries,
    } | _consumer_face_m1())


# ROLEMASK-001 段A（2026-11-26，依 TDCA-HANDOFF-EXEC-L1SI231-ROLEMASK-001）：
# 素材族审查请求函文件名去角色名——旧 slug（含角色名）→ 新 slug 之 301（路由面跳转非内容响应，
# 照 SITETRIO-001 先例；落点保留 query；两挂载 /api/public 与 /api/site 同行为）。
_LEGACY_DOC_ALIASES = {
    # TAILCLEAN-001 项1：落点改去扩展名新 slug（一步直达 200；旧两跳 301 收敛为一跳）。
    ("cop-library", "engineering-three/TDCA-REVIEW-REQUEST-20260830-REASONIX.md"):
        "engineering-three/TDCA-REVIEW-REQUEST-20260830",
}


def _get_doc(slug: str, family: str | None = None, request: Request | None = None) -> JSONResponse:
    # L1SI213-REG-FAMMAP-001：族校验改二元组判定——该件不在所请求族之白名单集即 404
    # （fail-closed 语义不变）；family 未给保留旧行为（_PUBLIC_FAMILY 单值回退）。
    if family is not None:
        if slug in _FAMILY_SLUGS.get(family, {}):
            # TAILCLEAN-001 项1：新 slug（去扩展名）直读（映射回白名单文件名）
            slug = _FAMILY_SLUGS[family][slug]
        elif slug in _PUBLIC_DOCS.get(family, ()):
            # TAILCLEAN-001 项1：旧形态（带 .md/.yaml）→ 新 slug 301（旧 URL 保可用）。
            # 路径按 URL 编码形截取替换（slug 可含 CJK/子路径，⛔ 明文 replace 对编码路径失效）。
            if request is not None:
                qs = f"?{request.url.query}" if request.url.query else ""
                # request.url.path 为解码形（可含 CJK/子路径）：按后缀截取替换。
                # 响应 location 经客户端以百分号编码读回，断言侧按 quote 形比对。
                path = request.url.path
                if not path.endswith(slug):
                    # 路由路径与 slug 不符：fail-closed 不落跳转
                    return JSONResponse(with_code({"detail": "该文档不存在或未公开"}, 404), status_code=404)
                new_path = path[: -len(slug)] + _display_slug(slug)
                return RedirectResponse(f"{new_path}{qs}", status_code=301)
            # request 为 None（内部直调）：按文件名直读，不跳转
        else:
            # ROLEMASK-001 段A：旧 slug（含角色名）→ 新 slug 301（旧 URL 保可用；
            # 白名单外旧名仅此一路径可达，aliases 之外仍 fail-closed 404）。
            new_slug = _LEGACY_DOC_ALIASES.get((family, slug))
            if new_slug is not None and request is not None:
                qs = f"?{request.url.query}" if request.url.query else ""
                return RedirectResponse(
                    f"{request.url.path.replace(slug, new_slug)}{qs}", status_code=301)
            return JSONResponse(with_code({"detail": "该文档不存在或未公开"}, 404), status_code=404)
        doc_family = family
    else:
        doc_family = _PUBLIC_FAMILY.get(slug, _FAMILY)
    got = _read_doc(slug, family)
    if got is None:
        # 统一 404：未入站件／乙类件／不存在件，对外不可分辨（fail-closed）
        # L1SI153 段二②：裸英文退役 → 中文短句＋码
        return JSONResponse(with_code({"detail": "该文档不存在或未公开"}, 404), status_code=404)
    raw, sha = got
    entry = _entry(slug, raw, sha, doc_family)  # family 取传入族，⛔ 不再反查 _PUBLIC_FAMILY
    entry["content"] = raw.decode("utf-8", "replace")
    if doc_family == "regulation" and entry.get("slug") == "业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）":
        entry.update(_consumer_face_m1())
    return JSONResponse(entry)


def _guard(request: Request) -> JSONResponse | None:
    if _rate_limited(request.client.host if request.client else "unknown"):
        # L1SI153 段二②：裸英文退役 → 码表口径中文短句（RES-RES-001）
        return JSONResponse(with_code({"detail": "操作过于频繁，请稍后再试（限流 60 次/分钟/同一地址）"}, 429), status_code=429)
    return None


# ---------------------------------------------------------------------
# 主路由：GET /api/public/docs[/regulation[/slug]]
# ---------------------------------------------------------------------
@router.get("/docs")
def public_docs_list(request: Request):
    blocked = _guard(request)
    if blocked is not None:
        return blocked
    return _list_docs()


@router.get("/docs/{family}")
def public_docs_family(family: str, request: Request):
    blocked = _guard(request)
    if blocked is not None:
        return blocked
    family = _FAMILY_ROUTE_ALIASES.get(family, family)  # FAMALIAS-001：路由层别名归一
    if family not in _PUBLIC_DOCS:
        # L1SI154-010：族按公开清单判定（⛔ 非清单族一律 fail-closed 404）
        # L1SI153 段二②：裸英文退役 → 中文短句＋码
        return JSONResponse(with_code({"detail": "该文档不存在或未公开"}, 404), status_code=404)
    return _list_docs(family)


@router.get("/docs/{family}/{slug:path}")
def public_docs_get(family: str, slug: str, request: Request):
    blocked = _guard(request)
    if blocked is not None:
        return blocked
    family = _FAMILY_ROUTE_ALIASES.get(family, family)  # FAMALIAS-001：路由层别名归一
    if family not in _PUBLIC_DOCS:
        # L1SI154-010：族按公开清单判定（⛔ 非清单族一律 fail-closed 404）
        # L1SI153 段二②：裸英文退役 → 中文短句＋码
        return JSONResponse(with_code({"detail": "该文档不存在或未公开"}, 404), status_code=404)
    return _get_doc(slug, family, request)


# ---------------------------------------------------------------------
# 别名：旧 /api/site/docs/* —— 同一实现，⛔ 不双实现（施工令 §二）
# ---------------------------------------------------------------------
@alias_router.get("/docs")
def alias_docs_list(request: Request):
    return public_docs_list(request)


@alias_router.get("/docs/{family}")
def alias_docs_family(family: str, request: Request):
    return public_docs_family(family, request)


@alias_router.get("/docs/{family}/{slug:path}")
def alias_docs_get(family: str, slug: str, request: Request):
    return public_docs_get(family, slug, request)

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/docs/")
def empty_segment_docs_f3a():
    """FINAL3-001 段A：/docs/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/docs/ ⛔为空（FINAL3-001 段A）")


