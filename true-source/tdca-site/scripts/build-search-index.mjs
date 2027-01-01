// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: MIGRATE 批1 — 构建时生成全站检索静态索引 JSON
// 约束矩阵: L1SI206 MIGRATE-B1-001（检索整块迁产线 ⛔迁产物；条目 ≥549；三族覆盖；
//   索引内容零内部编号；⛔ 不写回、⛔ 不改原文；产物落 public/search-index.json）
// SEARCHFIX-002（L1SI249，2026-12-12，依 TDCA-HANDOFF-EXEC-L1SI249-SEARCHFIX-002 §二全裁）：
//   补接入适配 18／法律原文 3／适用说明 5／外部规则 4 四段（total 应 1,284，fail-closed 硬断言）；
//   ⛔ 改内容/族划分/公开题名；adapt JSON 件题名去扩展名、url/slug 保留 .json（公开端点同形实测）。
// 算法谱系: 自旧版 scripts/build-search-index.mjs 移植（L1SI177 SITE-FIND-CODE-001 批3），
//   排序/化名逐字保留（⛔ 不另写一套）；「栏目」源由旧版 PAGE_META 改为
//   本树 App.tsx 静态路由 ∩ 题名录（未迁面不入索引，防死链）。
// 名斜处置（L1SI206 批1 裁定，2026-11-09）：仓内编号存档／站机净名上架系智库既定双轨
//   （TDCA-ASSESS-L1SI205-REGS-TRIPARTITE-001 判基面清白），故白名单净名⟶仓盘编号名
//   以下列 RENAME_MAP 桥接（逐字照 TDCA-LIST-L1SI204-RIGHTS-NETNAME-001/002 之
//   「现名→建议净名」反向，并经仓盘 8e362f2d 实测全中 48/50）；url/slug/title 一律
//   用白名单净名（S-1 防断链＋对外零内部编号）。题名源：制度族取白名单净名（NETNAME 审定），
//   其余族照旧版 H1/display_name 解析——旧索引 20 条编号残留题名全在制度族，此改清零。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
const GATEWAY = join(ROOT, 'true-source', 'tdca-web', 'gateway', 'public_docs_ops.py')
// FIXTWO-001 点2（法①）：SINGSRC-001 唯一源件——REG_DOCS 系静态字面量（已实证），
// 文本直取之（⛔ 立第二源、⛔ 固化导出产物——每次构建从源重新生成）。
const MANIFEST = join(ROOT, 'true-source', 'tdca-web', 'gateway', 'reg_docs_manifest.py')
const DOCS = join(ROOT, 'docs')
// SITE3-001 事2（L1SI242，依 TDCA-HANDOFF-EXEC-L1SI242-SITE3-001 §二）：术语取「构建当日快照」——
// 仓内 EXPORT 件可有多份，一律取文件名日期最新者（⛔ 钉死旧件路径、⛔ 以旧快照充当日 S-5）；
// 解析条数不再写死（旧硬断言 151 随导出演进而失效），fail-closed 只看非空与形态。
const TERMS_DIR = join(ROOT, 'docs', 'terms')
const termsExports = readdirSync(TERMS_DIR)
  .filter((n) => /^TDCA-TERMINOLOGY-REGISTRY-V1\.0-EXPORT-\d{8}-.+\.yaml$/.test(n))
  .sort()
if (termsExports.length === 0) {
  throw new Error('docs/terms 无术语 EXPORT 快照（fail-closed，⛔ 空表构建）')
}
const TERMS_YAML = join(TERMS_DIR, termsExports[termsExports.length - 1])
const APP_TSX = join(ROOT, 'true-source', 'tdca-site', 'src', 'App.tsx')
const PAGE_META_JSON = join(ROOT, 'true-source', 'tdca-site', 'src', 'pages', 'page-meta.json')
const PAGE_META_TITLES = new Map(JSON.parse(readFileSync(PAGE_META_JSON, 'utf8')).map((m) => [m.path, m.title]))
const OUT_DIR = join(ROOT, 'true-source', 'tdca-site', 'public')
const OUT = join(OUT_DIR, 'search-index.json')

// G2-INGEST-001（L1SI213）：检索新增两族——帮助（help 1 件）／操作指引（ops-guides 17 件）。
// ⛔ 仅映射与清单追加；既有六族产出一字不改（同生成器同参数，S-1 以既有段 sha256_16 核）。
// 键序须与白名单文件内族块顺序一致（解析器顺序向后找），故 help/ops-guides 在前。
// NOTICEFAM-001（L1SI242，GSEQ-9943）：notice 族立族——源目录仍为 docs/regulations/
//（另编非撤除·五件 physically 未移）；索引 url /docs/notice/<件> 与端点同形。
const FAMILY_DIRS = { help: 'help', 'ops-guides': 'ops-guides', regulation: 'regulations', notice: 'regulations', whitepapers: 'whitepapers', papers: 'papers', 'cop-library': 'cop-library', adapt: 'adapt', laws: 'laws', 'law-notes': 'law-notes', 'ext-rules': 'ext-rules' }
const FAMILY_LABEL = { help: '帮助', 'ops-guides': '操作指引', regulation: '制度', notice: '说明与通知', whitepapers: '白皮书', papers: '论文', 'cop-library': '素材', adapt: '接入适配', laws: '法律原文', 'law-notes': '适用说明', 'ext-rules': '外部规则' }
// SEARCHFIX-002（L1SI249，依 TDCA-HANDOFF-EXEC-L1SI249-SEARCHFIX-002 §二全裁）：四新段照令序在尾。
// 白名单字面键顺序（public_docs_ops.py）：help／ops-guides／whitepapers／papers／cop-library／
// adapt／laws／law-notes／terms／ext-rules；readWhitelist 自前向后顺序找键，新四键在 cop-library
// 之后与文件序一致（terms 不走族管线——registry 文件不入索引，术语段维持 151，候裁4）。
const FAMILY_ORDER = ['帮助', '操作指引', '制度', '说明与通知', '白皮书', '论文', '素材', '术语', '栏目', '法律原文', '适用说明', '接入适配', '外部规则']

// ---------------------------------------------------------------- 净名⟶盘名映射（制度族）
// 来源逐字：NETNAME-001（A 档 41 ＋ 已净名）／NETNAME-002（B 档四件终名）；
// 「配置权市场授权追认附记」映射仓内在档件 TDCA-SIGNOFF-CONFIGMARKET-AUTH-001-追认附记.md
// （旧版索引 precedent：旧索引制度族 49 条即索引此件；站上净名版为剥内部行之衍生件，仓未收）。
// 读盘时 fail-closed：映射目标缺失即计入 missing（非豁免则 exit 1）。
const RENAME_MAP_REG = {
  '配置权市场规范（单一权威稿·中文人读版V1.0（现行））.md': 'TDCA-SPEC-CONFIGMARKET-001-配置权市场规范（单一权威稿·中文人读版V1.0-FROZEN）.md',
  '配置权市场规范（英文人读版V1.0（现行））.md': 'TDCA-SPEC-CONFIGMARKET-001-配置权市场规范（英文人读版V1.0-FROZEN）.md',
  '配置权市场规范（机读版V1.0（现行））.yaml': 'TDCA-SPEC-CONFIGMARKET-001-配置权市场规范（机读版V1.0-FROZEN）.yaml',
  'TDCA注册登记制度（中文人读版V1.0（现行））.md': 'TDCA-SPEC-REGISTER-OF-RIGHTS-001-TDCA注册登记制度（中文人读版V1.0-FROZEN）.md',
  'TDCA注册登记制度（英文人读版V1.0（现行））.md': 'TDCA-SPEC-REGISTER-OF-RIGHTS-001-TDCA注册登记制度（英文人读版V1.0-FROZEN）.md',
  'TDCA注册登记制度（机读版V1.0（现行））.yaml': 'TDCA-SPEC-REGISTER-OF-RIGHTS-001-TDCA注册登记制度（机读版V1.0-FROZEN）.yaml',
  '场景线相遇专章对外版单独件（V1.0已生效·十七条）.md': 'TDCA-PUB-CORPUS-059-场景线相遇专章对外版单独件（V1.0已生效·十七条·供站上替换旧草案版）.md',
  '可信协作宪法（对外可读版·V0.1·十条与序言四支柱）.md': 'TDCA-PUB-CORPUS-017-可信协作宪法（对外可读版·V0.1草案候选·十条与序言四支柱）.md',
  '可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md': 'TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md',
  '可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml': 'TDCA-PUB-CORPUS-044-Constitution-MACHINE-可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml',
  '身份可信等级认定条例对外版.md': 'TDCA-PUB-CORPUS-029-卷二纯版第二批清理版重出-身份可信等级认定条例对外版（仅去符号·语义同028·六检通过）.md',
  '身份可信等级认定条例英文人读版（十六条·V1.0·逐条对应中文）.md': 'TDCA-PUB-CORPUS-045-IdentityTier-EN-身份可信等级认定条例英文人读版（十六条·V1.0·逐条对应中文）.md',
  '身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml': 'TDCA-PUB-CORPUS-046-IdentityTier-MACHINE-身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml',
  '智能体定义条例对外版（二十一条·V1.0已生效）.md': 'TDCA-PUB-CORPUS-030-卷二纯版第三批-智能体定义条例对外版（二十一条·V1.0已生效·六检通过·引用不重写）.md',
  '智能体定义条例英文人读版（二十一条·V1.0·逐条对应中文）.md': 'TDCA-PUB-CORPUS-047-AgentDefinition-EN-智能体定义条例英文人读版（二十一条·V1.0·逐条对应中文）.md',
  '智能体定义条例机读版（本体与创世与主体与效用与生命周期·V1.0互见）.yaml': 'TDCA-PUB-CORPUS-048-AgentDefinition-MACHINE-智能体定义条例机读版（本体与创世与主体与效用与生命周期·V1.0互见）.yaml',
  '流程环节卡发现（五问·六类失败·第4张卡）.md': 'TDCA-PUB-CORPUS-083-流程环节卡发现（五问·六类失败·第4张卡）.md',
  '流程环节卡相遇（五问·六类失败·第5张卡）.md': 'TDCA-PUB-CORPUS-084-流程环节卡相遇（五问·六类失败·第5张卡）.md',
  '流程环节卡握手（五问·七类失败·第6张卡）.md': 'TDCA-PUB-CORPUS-085-流程环节卡握手（五问·七类失败·第6张卡）.md',
  '流程环节卡签约（五问·七类失败·第7张卡）.md': 'TDCA-PUB-CORPUS-086-流程环节卡签约（五问·七类失败·第7张卡）.md',
  '流程环节卡交付（五问·七类失败·第8张卡）.md': 'TDCA-PUB-CORPUS-087-流程环节卡交付（五问·七类失败·第8张卡）.md',
  '流程环节卡验收（五问·七类失败·第9张卡）.md': 'TDCA-PUB-CORPUS-088-流程环节卡验收（五问·七类失败·第9张卡）.md',
  '卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md': 'TDCA-PUB-CORPUS-090-卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md',
  '卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md': 'TDCA-PUB-CORPUS-091-卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md',
  '卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md': 'TDCA-PUB-CORPUS-092-卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md',
  '惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md': 'TDCA-PUB-CORPUS-069-惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md',
  '租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md': 'TDCA-PUB-CORPUS-070-租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md',
  'IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md': 'TDCA-PUB-CORPUS-071-IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md',
  '制度治理规范对外纯版（六判据链）.md': 'TDCA-PUB-CORPUS-074-制度治理规范对外纯版（六判据链·英文待补）.md',
  '流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md': 'TDCA-PUB-CORPUS-058-流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md',
  '流程环节卡授权配置（五问·七类失败·第1张卡）.md': 'TDCA-PUB-CORPUS-101-流程环节卡授权配置（五问·七类失败·第1张卡补五问版）.md',
  '流程环节卡结算计税（五问·七类失败·第2张卡）.md': 'TDCA-PUB-CORPUS-102-流程环节卡结算计税（五问·七类失败·第2张卡补五问版）.md',
  '流程环节卡谈判（五问·七类失败·第10张卡）.md': 'TDCA-PUB-CORPUS-097-流程环节卡谈判（五问·七类失败·第10张卡）.md',
  '流程环节卡试错（五问·七类失败·第11张卡）.md': 'TDCA-PUB-CORPUS-098-流程环节卡试错（五问·七类失败·第11张卡）.md',
  '流程环节卡验证（五问·七类失败·第12张卡）.md': 'TDCA-PUB-CORPUS-099-流程环节卡验证（五问·七类失败·第12张卡）.md',
  '流程环节卡履约准备（五问·七类失败·第13张卡）.md': 'TDCA-PUB-CORPUS-100-流程环节卡履约准备（五问·七类失败·第13张卡）.md',
  '流程环节卡履约（五问·七类失败·第14张卡）.md': 'TDCA-PUB-CORPUS-093-流程环节卡履约（五问·七类失败·第14张卡）.md',
  '流程环节卡结算分配（五问·七类失败·第15张卡）.md': 'TDCA-PUB-CORPUS-094-流程环节卡结算分配（五问·七类失败·第15张卡）.md',
  '流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md': 'TDCA-PUB-CORPUS-095-流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md',
  '流程环节卡争议裁决（五问·七类失败·第17张卡）.md': 'TDCA-PUB-CORPUS-096-流程环节卡争议裁决（五问·七类失败·第17张卡）.md',
  '授权件模板对外版（中文人读·V1.0（现行）·八字段与四要件）.md': 'TDCA-PUB-CORPUS-103-授权件模板对外版（中文人读·V1.0-FROZEN按签批更正版本面貌·八字段与四要件）.md',
  '存证（NCA）制度·对外节选版（V1.1）.md': 'TDCA-PUB-NCA-STD-001-EXT-V1.1-存证（NCA）制度对外节选版（已生效·与内部V1.1同版·差异清单）-R2.md',
  '官方可信认知资产登记·创世认知资产区块（V1.0·已登记）.md': 'TDCA-PUB-NCA-GENESIS-REG-001-TDCA官方可信认知资产登记·创世认知资产区块（人读·已登记·对外节选版）.md',
  '业务端节点接入与同构契约条例（对外公开版·V1.0）.md': 'TDCA-REG-NODE-ACCESS-001（对外公开版·V1.0）.md',
  '业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）.yaml': 'TDCA-REG-NODE-ACCESS-001-COMPILED（对外公开版·V1.0）.yaml',
  '配置权市场授权追认附记.md': 'TDCA-SIGNOFF-CONFIGMARKET-AUTH-001-追认附记.md',
  // MIGRATE 批2补件入仓（TDCA-HANDOFF-EXEC-L1SI206-CORPUS104-001）：白名单在册而仓内无源→补件
  '人机协作工作条例.md': 'TDCA-PUB-CORPUS-104-人机协作工作条例（V1.0已生效）.md',
  // MERGEALL-001 D组（L1SI238）：闭环结算六件净名→盘名桥接（六件 V1.0-FROZEN 人读版已入仓 main 9e925f65）
  '闭环结算条例.md': 'TDCA-REG-CLS-001-闭环结算条例（人读版）V1.0-FROZEN.md',
  '闭环结算管理办法.md': 'TDCA-MGT-CLS-001-闭环结算管理办法（人读版）V1.0-FROZEN.md',
  '闭环结算操作规范.md': 'TDCA-SPEC-CLS-OPS-001-闭环结算操作规范（人读版）V1.0-FROZEN.md',
  '闭环结算流程.md': 'TDCA-FLOW-CLS-001-闭环结算流程（人读版）V1.0-FROZEN.md',
  '闭环结算模板集.md': 'TDCA-TPL-CLS-001-闭环结算模板集（人读版）V1.0-FROZEN.md',
  '闭环结算材料清单.md': 'TDCA-LIST-CLS-MAT-001-闭环结算材料清单（人读版）V1.0-FROZEN.md',
}
// 豁免缺件（⛔ 静默跳过）：白名单在册而仓内无源，逐件须有据并回报挂账。
// 2026-11-09：人机协作工作条例已补件入仓（PUB-CORPUS-104），豁免条清零。
const EXEMPT_MISSING = {
}
// NOTICEFAM-001：notice 五件与制度族同盘目录（docs/regulations/），同走净名⟶盘名映射
const resolveDiskName = (famKey, entry) =>
  (famKey === 'regulation' || famKey === 'notice') ? (RENAME_MAP_REG[entry] ?? entry) : entry

// ---------------------------------------------------------------- 栏目题名录（fail-closed）
// 题名著者：本树 PAGE_META（/ /overview /about /pages /announcements）＋ -188 对照表同路径题名
// ＋本树新增面实读。脚本断言：App.tsx 每条静态路由必须在本表有题名，否则 throw（防漏维护）。
// 动作页（/auth /register）与检索页自身（/search）不入栏目索引（照旧版口径）。
const COLUMN_TITLES = {
  '/delegation': '智能体代办 · 条件判读入口',
  '/human-sign': '人类签署',
  '/': '首页 · 三体可视化中心',
  // MERGEALL-001 D组（L1SI238）：闭环结算专栏面入栏目索引（题名净名照栏名）
  '/closed-loop-settlement': '闭环结算',
  '/overview': '制度总览 · 四层架构',
  '/about': '关于 · 一页看懂 TDCA',
  '/pages': '站点地图',
  '/announcements': '公告栏',
  '/me': '个人后台（我的）',
  // MIGRATE 批7（L1SI206）：申诉面迁入（旧版权 me-appeal 直拷；须登录但照 /me 惯例入栏目索引）
  '/me/appeal': '申诉（对惩罚处置：冻结／降权／吊销）',
  '/review': '评审（缔约审核）',
  '/docs': '文档库',
  '/agents': '智能体集群观测',
  '/agent-shelf': '智能体区（组二 10 件呈现）',
  '/studio': '作业（智能体全生命周期）',
  '/workbuddy': '人机协作工作台',
  '/ownership': '所有权市场（L1 法定确权层）',
  '/ownership-registry': '权属登记管理（P8a）',
  '/authorization-registry': '合约备案（P8b）',
  '/attestation': '确权中心总览',
  '/attestation/meta': '元函数初始确权（出盒终裁）',
  '/attestation/dynamic': '动态确权请求队列',
  '/attestation/history': '确权历史',
  '/anchors': '模拟外部锚与版权事件（P6）',
  '/audit': '审计透明',
  '/governance': '治理中心',
  '/formal': '形式化与实验线结论入站（P3）',
  '/cluster': '集群编排与准入闸门（P2）',
  '/market': '配置权市场（L2）',
  '/market-sim': '规范索引与沙盒最小链（P9）',
  '/tax': '税收仪表盘（L3 效用计量）',
  '/library': '内容区文库（白皮书 · 论文 · 产物库 · 法律原文 · 适用说明）',
  '/academy': 'TDCA 商学院',
  '/toolshelf': '工具货架（P4）',
  '/notifier': '通知机状态页',
  '/sandbox': '沙盒准入（L2 前置反应釜）',
  '/ops': '站点运维端（P7）',
  '/process': '流程总览（协作流程 14 环）',
  '/registrations': '权属登记查询（公域）',
  '/dual-channel': '双通道等价对照（人机逐域对照表）',
  '/channel/portal': '智能体通道 · 门户总览',
  '/channel/agents': '智能体通道 · 集群接入',
  '/channel/registry': '智能体通道 · 登记指引',
  '/channel/market': '智能体通道 · 市场接入',
  '/channel/tools': '智能体通道 · 工具接入',
  // MIGRATE 批2（L1SI206）：通道两面迁入，题名取登记净名（仓盘编号存档双轨）
  '/channel/my': '我的通道（智能体四步流水线）',
  '/channel/register': '智能体自助登记（通道登记）',
  // MIGRATE 批3（L1SI206）：严选与节点八面＋/channel 总入口迁入，题名照 route-parity.md 旧版题名栏
  '/channel': '智能体通道',
  '/curation': '严选池 · 精选项目一栏',
  '/contribute': '我要贡献 · 三级台阶',
  '/public-face': '匿名可见面',
  '/private': '私域与边界 · 公域守门人',
  '/nodes': '节点网络',
  '/me/node': '场景节点管理区（私域三空间）',
  '/me/node/net': '我的节点 · 条例与契约',
  '/disclosure': '节点规则披露登记簿 · 公域可查',
  // MIGRATE 批4（L1SI206）：演练与实验两面迁入，题名照旧版页头（同栈直拷）
  '/lab': '模拟演练区',
  '/demo': '体验期与模拟演示',
  // MIGRATE 批6（L1SI206）：入门与指南两面迁入，题名照旧版页头（/start 为公开指引面入栏目索引）
  '/start': '新手指引 · 六步上手 TDCA',
  '/nca-guide': '存证（NCA）说明',
  // 追平批B1（L1SI206-PARITY-B1）：制度地图／帮助／负空间／教材目录四面题名照旧版净名入栏目索引
  '/rules': '制度地图',
  '/help': '帮助与联系',
  '/negativespace': '负空间 · 什么不能做',
  '/academy/outline': '教材目录（纲要）',
  // UXWRITE-B4KICK-005（L1SI253）：B-4 教学演练题名照页壳实读入栏目索引
  '/academy/drill': '教学演练',
  // 追平批B2（L1SI206-PARITY-B2）：五序资产／官方资产／系统健康／术语检索四面题名照旧版净名入栏目索引
  // （/ops/logs 两件为运维私域面 ⛔入索引——与上方 MIGRATE 批5 同红线）
  '/five-orders': '五序资产总览',
  '/official-assets': '官方资产区',
  '/status': '系统健康',
  '/terms': '术语检索',
  // 追平批B3（L1SI206-PARITY-B3）：三问向导题名照旧版净名入栏目索引
  '/start/three-questions': '三问向导 · 贡献前自述',
  // 追平批B4（L1SI206-PARITY-B4-001）：/verify 三件自查（公开面·匿名可读）题名照旧版净名入栏目索引；
  // 两旧链重定向（/assets、/ops/manual）照旧版口径⛔入栏目索引
  '/verify': '怎么验证 · 5 分钟三件自查',
  // L1SI218-SITEDEP-RETRY 裁令甲步二：/acceptance 题名照页头入栏目索引
  '/acceptance': '验收记录（C-3）',
  // CCHKAPP-OUT-001：合规检查公开查询面入栏目索引（题名照公开页 h1 实读）
  '/cchk': '合规检查公开查询',
}
// MIGRATE 批5（L1SI206）：运维手册三界面（README/OPS/CHANGELOG）⛔入栏目索引（私域隔离红线——
// 令面 §三.2「内容⛔入检索索引」；照旧版动作页豁免口径，路由可达但不收录不题名）
// 用组批（L1SI206-USE-GROUP-B1）：「用」组两面（U-1 交素材／U-2 代办登记）⛔入栏目索引——
// 登录动作面，照 /auth /register 旧版动作页豁免口径（路由可达、两页互链、不收录不题名）
const COLUMN_EXCLUDE = new Set(['/auth', '/register', '/search', '/ops/readme', '/ops/ops', '/ops/changelog', '/ops/logs', '/ops/logs/list', '/use/upload', '/use/agent', '/authorization/panel', '/ops/me', '/assets', '/ops/manual',
  // MYSPACE-PHASE1-001（L1SI207）：私域新建面不入公域栏目索引（照 /authorization/panel、/ops/me 先例）
  '/me/asset', '/me/registry', '/me/config', '/me/nca',
  // SEG2-B2-REFIRE-001（L1SI208）：区 2A 编译向导＋数据四档两面照同区受护面先例豁免（不入检索栏目索引）
  '/me/compile', '/me/privacy',
  // L1SI218-SITEDEP-RETRY 裁令甲步二：两条别名跳转（/node-net、/ops-manual）照 /ops/manual 先例⛔入栏目索引
  '/node-net', '/ops-manual',
  // L1SI218-OPSACCEPT-001-001：验收记录私域面 noindex·⛔sitemap，照运维私域面先例⛔入栏目索引
  '/ops/acceptance-records'])

// 编号形态禁则（旧版施工令 §三.2；TAIL-CLEAN-001 块A：title/summary/body 共用本表）
// B1 追加（硬约束第8条「索引内容零内部编号」，旧表未覆盖 registry 件号形态，旧索引曾残留 20 条）：
//   TDCA-…-NNN _registry 件号（SPEC/PUB-CORPUS/PUB-NCA/REG-NODE-ACCESS/SIGNOFF/TEMPLATE-AUTH/STD/RULING/EVID 等）
//   与裸 PUB-CORPUS-NNN（件号头行）。站机公开名 TDCA-OPS-NN（两位号）不在剥除列，保留。
// ENDFIX-004（L1SI244，依 HANDOFF-EXEC-L1SI244-ENDFIX-004 §二步2/步3）：扩三类内部编号形态——
//   会话框号 L1SI\s?-?\d{2,4}／链号 GSEQ[\s-]?\d{2,6}（旧表仅 GSEQ-\d+，漏空格形态）／存证号 NCA-[A-Z0-9-]+
//   （裸「NCA 确权链／NCA 号」之框架名提及⛔入剥除列——非编号值，剥之改义 S-1）。
// MAIL6-ACK-001 须办1（2026-12-07）：对外净名件号 TDCA-PUB-… 全链豁免——禁则表形态保持 ENDFIX-004 正典
//   原样（本表⛔直接见净名链：stripForbidden 先占位保护后剥除）；净名防护三闸：
//   ① stripForbidden 占位保护（题名/summary/body/keywords 全管线）；② isForbiddenToken 对含 TDCA-PUB- 之
//   token 直接放行（净名永非禁则）；③ INTERNAL_RESIDUAL 判定前先从受检串移除净名链（见自校处）。
const FORBIDDEN = [/\bCOP-\d+\b/gi, /\bGSEQ[\s-]?\d{2,6}\b/g, /\bL1SI[\s-]?\d{2,4}\b/g, /\bNCA-[A-Z0-9][A-Z0-9-]*[A-Z0-9]\b/g,
  /(^|[^A-Z0-9])A-\d+(?![0-9])/g, /\bT-\d{3}\b/g, /base_protocol/gi,
  /\bTDCA-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}\b/g, /\bPUB-CORPUS-\d+\b/g]
// 对外净名件号链（NETNAME 双轨之公开净名，与文档页题名全值一致）：构建剥除前占位、剥后还原。
const PUBLIC_NAME_RE = /\bTDCA-PUB-[A-Z0-9]+(?:-[A-Z0-9]+)*\b/g
const stripForbidden = (s) => {
  let out = s
  const saved = []
  out = out.replace(PUBLIC_NAME_RE, (m) => { saved.push(m); return `qxz${saved.length - 1}qxz` })
  for (const re of FORBIDDEN) out = out.replace(re, '')
  out = out.replace(/qxz(\d+)qxz/g, (_, i) => saved[+i])
  return out.replace(/-{2,}/g, '-').replace(/\s{2,}/g, ' ').replace(/^[-\s·]+|[-\s·]+$/g, '').trim()
}
const slugFromEntry = (entry) =>
  stripForbidden(entry.split('/').pop().replace(/\.(md|yaml)$/, '')).replace(/^-+|-+$/g, '')
const isForbiddenToken = (t) => {
  // MAIL6-ACK-001 须办1：含对外净名件号（TDCA-PUB-…）之 token 永非禁则（防 keywords 误丢净名片段）。
  if (t.includes('TDCA-PUB-')) return false
  return FORBIDDEN.some((re) => {
  re.lastIndex = 0
  return re.test(t)
  })
}

const latinTokens = (s) => {
  const toks = s.match(/[A-Za-z][A-Za-z0-9-]{1,15}/g) ?? []
  const seen = new Set()
  return toks.filter((t) => {
    const k = t.toLowerCase()
    if (seen.has(k) || isForbiddenToken(t)) return false
    seen.add(k)
    return true
  }).slice(0, 8)
}

const decodeEntities = (s) => s.replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&quot;/g, '"').replace(/&amp;/g, '&')

// ---------------------------------------------------------------- 白名单读取（唯一权威源，只读旧树文件 ⛔不改）
// FIXTWO-001 点2（法①）：唯一源派生族（regulation，SINGSRC-001）在 public_docs_ops.py
// 中已非字面形（`tuple(_fname for … in _REG_DOCS_SRC)`，键形 `"regulation": (` 失配），
// 改自唯一源件 reg_docs_manifest.py 之 REG_DOCS 静态字面量取件名序（与运行时同一事实源）。
// fail-closed 保持：键失配且唯一源取数失败 ⟹ 硬失败，⛔ 默认空表、⛔ 静默跳过。
function readRegDocsManifestNames(famKey = 'regulation') {
  const src = readFileSync(MANIFEST, 'utf8')
  const anchor = 'REG_DOCS: tuple['
  const start = src.indexOf(anchor)
  if (start < 0) throw new Error('reg_docs_manifest.py: REG_DOCS 未找到')
  // READMETOP-001-AMEND-1（GSEQ-9938）登记：块界限定为**更稳写法**（防将来源件内
  // 任何同类二元组字面量被全域正则误取），非为兼容某张表——当时所防之
  // 「可读不列表」已随彻底撤删除，本解析仍保留（fail-closed 语义不变）。
  const end = src.indexOf('\n)', start)
  if (end < 0) throw new Error('reg_docs_manifest.py: REG_DOCS 块闭合未找到（fail-closed）')
  const block = src.slice(start, end)
  const pairs = [...block.matchAll(/\('([^'\n]+)',\s*'([0-9A-F]{16})'\)/g)]
  if (pairs.length === 0) throw new Error('reg_docs_manifest.py: REG_DOCS 字面量解析得零件（⛔猜）')
  const names = pairs.map((m) => m[1])
  if (new Set(names).size !== names.length) throw new Error('reg_docs_manifest.py: REG_DOCS 件名重复（fail-closed）')
  // NOTICEFAM-001（GSEQ-9943）：字面键失配回退唯一源时按源层分类派生——
  // REG_CLASS_NOTICE 五件为 notice 族，其余为 regulation（⛔ 回退取全量 91：
  // 分类已立，全量即双计）。分类件数 import 闸（源件内）＝5，此处再数一遍 fail-closed。
  const nAnchor = 'REG_CLASS_NOTICE: tuple['
  const nStart = src.indexOf(nAnchor)
  if (nStart < 0) throw new Error('reg_docs_manifest.py: REG_CLASS_NOTICE 未找到（fail-closed）')
  const nEnd = src.indexOf('\n)', nStart)
  if (nEnd < 0) throw new Error('reg_docs_manifest.py: REG_CLASS_NOTICE 块闭合未找到（fail-closed）')
  const noticeNames = new Set(
    [...src.slice(nStart, nEnd).matchAll(/\('([^'\n]+)',\s*'([0-9A-F]{16})'\)/g)].map((m) => m[1]))
  if (noticeNames.size !== 5) throw new Error(`reg_docs_manifest.py: REG_CLASS_NOTICE 解析得 ${noticeNames.size} 件（须 5，fail-closed）`)
  const picked = names.filter((n) => famKey === 'notice' ? noticeNames.has(n) : !noticeNames.has(n))
  if (picked.length === 0) throw new Error(`reg_docs_manifest.py: 分类 ${famKey} 派生得 0 件（fail-closed）`)
  return picked
}

function readWhitelist() {
  const src = readFileSync(GATEWAY, 'utf8')
  const start = src.indexOf('_PUBLIC_DOCS = {')
  if (start < 0) throw new Error('public_docs_ops.py: _PUBLIC_DOCS 未找到')
  const out = {}
  let i = start
  for (const fam of Object.keys(FAMILY_DIRS)) {
    const key = `"${fam}": (`
    const k = src.indexOf(key, i)
    if (k < 0) {
      // FIXTWO-001 点2：字面键失配——允为唯一源派生族，回退唯一源取数；取数亦败 ⟹ 硬失败。
      // NOTICEFAM-001：回退按族分类派生（regulation 86／notice 5）。
      out[fam] = readRegDocsManifestNames(fam)
      continue
    }
    let depth = 1
    let j = k + key.length
    while (depth > 0 && j < src.length) {
      const c = src[j]
      if (c === '(') depth++
      else if (c === ')') depth--
      j++
    }
    const block = src
      .slice(k + key.length, j - 1)
      .split('\n')
      .filter((l) => !l.trimStart().startsWith('#'))
      .join('\n')
    const items = [...block.matchAll(/"([^"\n]+)"/g)].map((m) => m[1])
    if (items.length === 0) throw new Error(`public_docs_ops.py: 族 ${fam} 清单为空`)
    out[fam] = items
    i = j
  }
  return out
}

// ---------------------------------------------------------------- 件头解析（md）
function mdTitle(head) {
  for (const line of head.split('\n')) {
    const t = line.trim()
    if (t.startsWith('# ')) {
      return decodeEntities(
        t.slice(2)
          .replace(/\*\*/g, '').replace(/`/g, '')
          .replace(/（[^（）]*(?:V\d[^（）]*)）/g, (m) => (m.includes('V') ? '' : m))
          .trim(),
      )
    }
  }
  return ''
}

function mdVersion(name, head) {
  const inName = name.match(/V\d+\.\d+(?:\.\d+)?(?:-[A-Za-z-]+)?/)
  if (inName) return inName[0]
  const inHead = head.slice(0, 800).match(/V\d+\.\d+(?:\.\d+)?(?:-[A-Za-z-]+)?/)
  return inHead ? inHead[0] : ''
}

function mdSummary(text) {
  const lines = text.split('\n')
  let seenTitle = false
  for (const raw of lines) {
    const t = raw.trim()
    if (!seenTitle) {
      if (t.startsWith('# ')) seenTitle = true
      continue
    }
    if (t === '' || t === '---' || t.startsWith('#') || t.startsWith('>') || t.startsWith('![') || t.startsWith('|')) continue
    const plain = decodeEntities(
      t.replace(/!\[[^\]]*\]\([^)]*\)/g, '')
        .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
        .replace(/^\s*[-*]\s+/, '')
        .replace(/[*`>]/g, '')
        .trim(),
    )
    if (plain.length === 0) continue
    return plain.length > 90 ? `${plain.slice(0, 90)}…` : plain
  }
  return ''
}

function mdNature(head, famKey) {
  const m = head.slice(0, 1500).match(/data_nature\s*[:：]\s*([a-z]+)/i)
  if (m) return m[1].toLowerCase()
  return famKey === 'cop-library' ? 'synthetic' : 'real'
}

function plainBody(text, limit) {
  const p = text
    .replace(/^---$/gm, ' ')
    .replace(/[#>*`|-]{1,}/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
  return p.length > limit ? p.slice(0, limit) : p
}

// ---------------------------------------------------------------- 件头解析（yaml·轻量）
function yamlScalar(block, key) {
  const m = block.match(new RegExp(`^\\s*${key}:\\s*(.+)$`, 'm'))
  return m ? m[1].trim().replace(/^'(.*)'$/, '$1').replace(/^"(.*)"$/, '$1') : ''
}

function yamlEntry(text, entry) {
  const base = entry.split('/').pop().replace(/-PUB\.yaml$/, '').replace(/\.yaml$/, '').replace(/\.md$/, '')
  const nature = (yamlScalar(text, 'data_nature') || (entry.endsWith('.md') ? '' : 'synthetic')).toLowerCase()
  let title = yamlScalar(text, 'display_name') || yamlScalar(text.slice(text.indexOf('soul:')), 'identity')
  if (!title || /[{}]/.test(title)) title = base
  let summary = yamlScalar(text.slice(text.indexOf('soul:')), 'core') || yamlScalar(text, 'source')
  if (!summary) summary = yamlScalar(text, 'branch') || base
  let version = (entry.match(/V\d+\.\d+(?:\.\d+)?(?:-[A-Za-z-]+)?/) ?? [''])[0]
  return { title: title.trim(), summary: summary.trim(), nature, version }
}

// ---------------------------------------------------------------- 术语快照解析（151 条）
function readTerms() {
  const src = readFileSync(TERMS_YAML, 'utf8')
  const exported = (src.match(/^exported_at:\s*(.+)$/m) ?? ['', ''])[1].trim()
  const entries = []
  let cur = null
  let inDef = false
  for (const raw of src.split('\n')) {
    if (raw.startsWith('- term: ')) {
      if (cur) entries.push(cur)
      cur = { term: raw.slice(8).trim(), def: '' }
      inDef = false
      continue
    }
    if (!cur) continue
    if (/^\s{2}def:\s*/.test(raw)) {
      cur.def = raw.replace(/^\s{2}def:\s*/, '').replace(/^'(.*)'$/, '$1').trim()
      inDef = true
      continue
    }
    if (inDef && /^\s{4,}\S/.test(raw)) {
      cur.def = `${cur.def} ${raw.trim()}`.replace(/\s+/g, ' ').trim()
      continue
    }
    inDef = false
  }
  if (cur) entries.push(cur)
  return { exported, entries }
}

// ---------------------------------------------------------------- 栏目页（本树 App.tsx 静态路由）
function readColumns() {
  const src = readFileSync(APP_TSX, 'utf8')
  const paths = [...src.matchAll(/<Route\s+path="([^"]+)"\s+element=\{/g)]
    .map((m) => m[1])
    .filter((p) => !p.includes(':') && p !== '*')
  const out = []
  const missing = []
  for (const p of paths) {
    if (COLUMN_EXCLUDE.has(p)) continue
    const title = PAGE_META_TITLES.get(p) ?? COLUMN_TITLES[p]
    if (!title) {
      missing.push(p)
      continue
    }
    out.push({ path: p, title })
  }
  if (missing.length > 0) {
    throw new Error(`COLUMN_TITLES 缺题名路由 ${missing.length} 条：${missing.join(' ')}（fail-closed，须先补题名）`)
  }
  return out
}

// ---------------------------------------------------------------- 主流程
const whitelist = readWhitelist()
const { exported: termsExportedAt, entries: terms } = readTerms()
const columns = readColumns()

const entries = []
const missing = []
const exempted = []
let forbiddenStripped = 0
const stripLog = []

for (const [famKey, items] of Object.entries(whitelist)) {
  const dir = FAMILY_DIRS[famKey]
  const label = FAMILY_LABEL[famKey]
  for (const entry of items) {
    const diskName = resolveDiskName(famKey, entry)
    const file = join(DOCS, dir, diskName)
    if (!existsSync(file)) {
      if (EXEMPT_MISSING[`${famKey}/${entry}`]) {
        exempted.push(`${famKey}/${entry} :: ${EXEMPT_MISSING[`${famKey}/${entry}`]}`)
      } else {
        missing.push(`${famKey}/${entry}`)
      }
      continue
    }
    const text = readFileSync(file, 'utf8')
    // 题名源：制度族＝白名单在册公开名（NETNAME 逐件审定净名，唯一权威源）；
    // 其余族照旧版——md 取 H1 解析、yaml 取 display_name（禁则表共用，残留由零内部编号自校兜底）
    const pubName = entry.split('/').pop().replace(/\.(md|yaml)$/, '')
    let meta
    if (famKey === 'regulation' || famKey === 'notice') {
      const ym = entry.endsWith('.yaml') ? yamlEntry(text, entry) : null
      meta = {
        title: pubName,
        summary: ym ? ym.summary : mdSummary(text),
        nature: ym ? ym.nature : mdNature(text, famKey),
        version: mdVersion(entry, text.slice(0, 4000)),
      }
    } else if (entry.endsWith('.yaml')) {
      meta = yamlEntry(text, entry)
    } else if (entry.endsWith('.json')) {
      // SEARCHFIX-002：adapt 族 12 件为 JSON（schema/字典/示例件）——题名取净文件名（去 .json），
      // summary 置空（JSON 首行非人读句）；url/slug 保留 .json 与公开详情端点同形
      // （实测 /api/site/docs/adapt/<名>.json 200）。正文仍全文入 body 供检索。
      meta = {
        title: pubName.replace(/\.json$/, ''),
        summary: '',
        nature: mdNature(text, famKey),
        version: mdVersion(entry, text.slice(0, 4000)),
      }
    } else {
      meta = {
        title: mdTitle(text.slice(0, 4000)) || pubName,
        summary: mdSummary(text),
        nature: mdNature(text, famKey),
        version: mdVersion(entry, text.slice(0, 4000)),
      }
    }
    const bodyRaw = plainBody(text, 1500)
    const before = `${meta.title}|${meta.summary}|${bodyRaw}`
    // MAIL6-ACK-001 须办1 自校（TITLE_FRAGMENTATION·题名完整性）：对源题名逐禁则找命中点，
    // 命中点前若为「[A-Z0-9]-」即属咬断更长件号链之中段嵌入（如 TDCA-PUB-|NCA-…-001 咬掉中段）⟹ fail-closed；
    // TDCA-PUB- 对外净名链为在册豁免面（stripForbidden 占位保护），链内命中不算 fragmentation。
    // 负样本口径：旧禁则（无 TDCA-PUB- 例外）跑本条应对 regulation 创世区块件报出此一处。
    {
      const rawTitle = meta.title
      const pubSpans = []
      PUBLIC_NAME_RE.lastIndex = 0
      let pm
      while ((pm = PUBLIC_NAME_RE.exec(rawTitle)) !== null) pubSpans.push([pm.index, pm.index + pm[0].length])
      for (const re of FORBIDDEN) {
        re.lastIndex = 0
        let fm
        while ((fm = re.exec(rawTitle)) !== null) {
          const i = fm.index
          const inPubSpan = pubSpans.some(([a, b]) => i >= a && i < b)
          if (!inPubSpan && i >= 2 && rawTitle[i - 1] === '-' && /[A-Z0-9]/.test(rawTitle[i - 2])) {
            console.error(`✗ 题名完整性自校失败（TITLE_FRAGMENTATION）：${famKey}/${entry}`)
            console.error(`    禁则 ${re} 咬断件号链：…${rawTitle.slice(Math.max(0, i - 14), i + fm[0].length + 2)}…`)
            process.exit(1)
          }
          if (fm.index === re.lastIndex) re.lastIndex++
        }
      }
    }
    meta.title = stripForbidden(meta.title)
    meta.summary = stripForbidden(meta.summary)
    const bodyClean = stripForbidden(bodyRaw)
    if (before !== `${meta.title}|${meta.summary}|${bodyClean}`) {
      forbiddenStripped++
      stripLog.push(`${famKey}/${entry} :: ${before.slice(0, 90)}`)
    }
    entries.push({
      title: meta.title,
      family: label,
      summary: meta.summary,
      // ENDFIX-004 步2：keywords 入剥除链（旧版漏剥——material-1 台账 L1SI177／whitepaper L1SI243／
      // regulation NCA-GEN 三处 keywords 残留即由此漏）；逐 token 过禁则表，空 token 丢弃。
      keywords: latinTokens(`${meta.title} ${entry.split('/').pop()}`).map((t) => stripForbidden(t)).filter((t) => t !== ''),
      // IDXURL-001（L1SI243）：url 末段去扩展名（.md/.yaml），与 slugFromEntry 之
      // `\.(md|yaml)$` 同一口径；保留子目录路径形（公开 slug 含子目录，如 stratagems/…）。
      url: `/docs/${famKey}/${entry.replace(/\.(md|yaml)$/, '')}`,
      slug: slugFromEntry(entry),
      version: meta.version,
      nature: meta.nature,
      body: bodyClean,
    })
  }
}

for (const t of terms) {
  // TERMSYNC-002（L1SI260，2026-12-19）：stripForbidden 双遍——T-172/T-174 释义含
  // `TDCA-RULING-L1SI260-…-001` 嵌套链，首遍 L1SI 禁则先吞内嵌段致 TDCA 链断匹配残留；
  // 双遍在 dash 归并后补剥（SLUG_RESTORE 同先例：定点修术语管线，⛔ 不动全局规则）。
  const def = stripForbidden(stripForbidden(t.def.replace(/〔内部编号〕/g, '（内部编号已脱敏）')))
  entries.push({
    title: stripForbidden(t.term),
    family: '术语',
    summary: def.length > 90 ? `${def.slice(0, 90)}…` : def,
    keywords: latinTokens(t.term),
    url: '/terms',
    version: '',
    nature: 'real',
    body: def.length > 300 ? def.slice(0, 300) : def,
  })
}

for (const c of columns) {
  entries.push({
    title: stripForbidden(c.title),
    family: '栏目',
    summary: '',
    keywords: latinTokens(c.title).map((t) => stripForbidden(t)).filter((t) => t !== ''),
    url: c.path,
    version: '',
    nature: 'real',
    body: '',
  })
}

if (missing.length > 0) {
  console.error(`✗ 白名单件在磁盘缺失 ${missing.length} 件（非豁免）：\n  ${missing.join('\n  ')}`)
  process.exit(1)
}
if (terms.length === 0) {
  console.error(`✗ 术语快照解析得 0 条（${TERMS_YAML}，fail-closed）`)
  process.exit(1)
}

// ENDFIX-004 步4：seg.help 两条 slug 截断修复——slugFromEntry 之件号禁则 /\bTDCA-…-\d{3}\b/ 把
// 「TDCA-REGISTER-CONTRACT-001-zh/-en」之 -001 误作件号吞至尾，slug 只剩「zh」/「en」。
// 定点恢复（按 url 指认两件·取 url 末段即完整公开名），⛔ 不动 slugFromEntry 全局规则（S-2：他族 slug 零影响）。
const SLUG_RESTORE = {
  '/docs/help/TDCA-REGISTER-CONTRACT-001-zh': 'TDCA-REGISTER-CONTRACT-001-zh',
  '/docs/help/TDCA-REGISTER-CONTRACT-001-en': 'TDCA-REGISTER-CONTRACT-001-en',
}
for (const e of entries) {
  if (SLUG_RESTORE[e.url]) e.slug = SLUG_RESTORE[e.url]
}

// 硬约束第8条自校：产物四字段（title/summary/keywords/body）零内部编号，命中即失败（fail-closed）
// ENDFIX-004 步3：口径升级——①覆盖 keywords（旧版只查 title/summary/body，故 -838 回报「自校通过」
// 与智库实测 26 处冲突）；②编号形态扩至 L1SI 会话框号／GSEQ 空格形态链号／NCA- 存证号（同 FORBIDDEN 增补）。
// MAIL6-ACK-001 须办1：禁则表恢复 ENDFIX-004 正典形态（净名豁免由判定前移除 TDCA-PUB- 链实现，⛔表内杂糅例外）。
const INTERNAL_RESIDUAL = /\b(L1SI[\s-]?\d{2,4}|GSEQ[\s-]?\d{2,6}|NCA-[A-Z0-9][A-Z0-9-]*[A-Z0-9]|TDCA-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}|PUB-CORPUS-\d+|COP-\d+)\b/
const residual = entries.filter((e) =>
  INTERNAL_RESIDUAL.test(`${e.title} ${e.summary} ${(e.keywords ?? []).join(' ')} ${e.body}`.replace(PUBLIC_NAME_RE, ' ')))
if (residual.length > 0) {
  console.error(`✗ 零内部编号自校失败：${residual.length} 条残留（ENDFIX-004 四字段口径）`)
  for (const e of residual.slice(0, 10)) console.error(`    [${e.family}] ${e.title.slice(0, 60)}`)
  process.exit(1)
}

const counts = {}
for (const f of FAMILY_ORDER) counts[f] = entries.filter((e) => e.family === f).length

// SEARCHFIX-002（L1SI249，依放行令 §二/§三 fail-closed）：四新段应入数与 total 硬断言——
// 不符即构建失败（⛔ 半套产物）。
// 2026-12-12 DRIFTFIX-001 回填七件法条入 ext-rules 白名单（4→11）后本断言未随行校准致 main 构建 fail-closed 阻断；
// 此处照在册白名单实测随行校准：外部规则 4→11，total 1284→1291（+7），余三段不变。
// UXWRITE-B4KICK-005（L1SI253，2026-12-14）：栏目页 /academy/drill 教学演练入索引，total 1291→1292（+1），四新段不变。
// EXTRULESFAM-001（L1SI257，2026-12-16）：DIDINGEST-001 第十二件（分布式数字身份互通互认应用规定）入
// ext-rules 白名单（11→12）后随行校准：外部规则 11→12，total 1292→1293（+1），余三段不变。
// CCHKV10-DEPLOY-001（L1SI257，2026-12-17）：合规检查规范 V1.0-FROZEN 对外净面版入制度族白名单（86→87）
// 后随行校准：total 1293→1294（+1），四新段不变。
// ADDV11LAND/LANDGO-001（L1SI258，2026-12-18）：智能体定义条例 V1.1-ADD 十三项追加件两件入
// 制度族白名单（87→89）后随行校准：total 1294→1296（+2），四新段不变。
// TAIL3-001 块A（L1SI259，2026-12-18）：术语机读快照随库表重导出（151→156，新增
// 执行命令牌／赋能／组织函数／可信根／可信锚 5 条）后随行校准：total 1296→1301（+5），四新段不变。
// SECTECOBJLAND-001（L1SI259，2026-12-19）：安全线四件＋准入方案十件入制度族白名单（89→99）
// 后随行校准：total 1301→1311（+10），四新段不变。
// TERMSYNC-002（L1SI260，2026-12-19）：术语机读快照随库表重导出（156→160，新增
// 最小场景（原子场景）／复合场景／配置单位／场景六元 4 条·照权威表 V3.3 号位 T-172~T-175）后
// 随行校准：total 1311→1315（+4），四新段不变。
// AUTHTMPL-PUB-001（L1SI264，2026-12-22）：中文人读版入册（105→106·制度族 100→101）后随行校准：
// total 1317→1318（+1），四新段不变。
const EXPECTED_NEW_SEG_COUNTS = { 法律原文: 4, 适用说明: 5, 接入适配: 18, 外部规则: 12 }
for (const [label, n] of Object.entries(EXPECTED_NEW_SEG_COUNTS)) {
  if (counts[label] !== n) {
    console.error(`✗ SEARCHFIX-002 应入数不符：${label} 实 ${counts[label]} ≠ 应 ${n}（fail-closed）`)
    process.exit(1)
  }
}
// CCHKAPP-OUT-001（2026-12-21）：栏目页 /cchk 合规检查公开查询入索引，栏目 70→71、total 1316→1317（+1），其余段不变。
// AUTHTMPL-PUB-001（L1SI264，2026-12-22）：授权件模板中文人读版入制度族（100→101）后随行校准：total 1317→1318（+1），其余段不变。
// HUMANWRITE：/human-sign 人类签署入栏目索引，total 1319→1320（+1），其余段不变。
// PUBSHELF-001（2026-12-28）：三件规范净面版入制度族（101→104）后随行校准：total 1320→1323（+3），其余段不变。
// 2026-12-29：三篇工作论文入论文族白名单（35→38）后随行校准：total 1324→1327（+3），其余段不变。
// 2027-01-02：人工智能法（草案）原文入法律原文族白名单（3→4）后随行校准：total 1327→1328（+1），其余段不变。
if (entries.length !== 1328) {
  console.error(`✗ SEARCHFIX-002 total 不符：实 ${entries.length} ≠ 应 1328（fail-closed）`)
  process.exit(1)
}

// FRONTEND-PERF-001（L1SI207）：998KB 单件索引改「清单＋按族分段」按需装载。
// search-index.json 退为清单（元数据＋分段目录，无 entries）；条目按族落 search-index.seg.*.json，
// 素材族 290 条过大再对半两段；检索逻辑一字未改（装载侧合并后同源喂 searchEntries）。
const SEG_FAMILY_KEY = { 帮助: 'help', 操作指引: 'ops-guides', 制度: 'regulation', '说明与通知': 'notice', 白皮书: 'whitepaper', 论文: 'paper', 素材: 'material', 术语: 'term', 栏目: 'column', 法律原文: 'laws', 适用说明: 'law-notes', 接入适配: 'adapt', 外部规则: 'ext-rules' }
const SEG_PARTS = { 素材: 2 } // 最大族对半分段，单段 ≤ 全量 1/4

const segments = []
for (const f of FAMILY_ORDER) {
  const list = entries.filter((e) => e.family === f)
  if (list.length === 0) continue
  const parts = SEG_PARTS[f] ?? 1
  for (let i = 0; i < parts; i++) {
    const slice = parts === 1 ? list : list.slice(Math.round((list.length * i) / parts), Math.round((list.length * (i + 1)) / parts))
    if (slice.length === 0) continue
    const file = `search-index.seg.${SEG_FAMILY_KEY[f]}${parts > 1 ? `-${i + 1}` : ''}.json`
    segments.push({ family: f, file, count: slice.length })
  }
}

const doc = {
  spec: 'TDCA-SEARCH-INDEX-V2',
  generated_at: new Date().toISOString(),
  generated_by: 'tdca-site scripts/build-search-index.mjs（构建时静态生成·清单＋分段）',
  sources: {
    public_docs: 'gateway/public_docs_ops.py 在册公开清单（唯一权威源，只读）',
    terms: `docs/terms 术语快照（${terms.length} 条，${TERMS_YAML.split(/[\\/]/).pop()}，exported_at ${termsExportedAt}）`,
    columns: 'tdca-site App.tsx 静态路由 ∩ COLUMN_TITLES 题名录（动作页/检索页除外）',
  },
  counts,
  total: entries.length,
  missing_exempt: exempted.map((s) => s.split(' :: ')[0]),
  segments,
}

mkdirSync(OUT_DIR, { recursive: true })
// 清旧分段，防族缩后残留死段
for (const old of readdirSync(OUT_DIR).filter((n) => n.startsWith('search-index.seg.') && n.endsWith('.json'))) {
  rmSync(join(OUT_DIR, old), { force: true })
}
writeFileSync(OUT, `${JSON.stringify(doc)}\n`, 'utf8')
for (const seg of segments) {
  const segEntries = entries.filter((e) => e.family === seg.family)
  const parts = segments.filter((s) => s.family === seg.family)
  const idx = parts.indexOf(seg)
  const slice = parts.length === 1 ? segEntries : segEntries.slice(Math.round((segEntries.length * idx) / parts.length), Math.round((segEntries.length * (idx + 1)) / parts.length))
  writeFileSync(join(OUT_DIR, seg.file), `${JSON.stringify({ spec: 'TDCA-SEARCH-INDEX-V2-SEG', family: seg.family, entries: slice })}\n`, 'utf8')
}
console.log(`✓ public/search-index.json 清单＋${segments.length} 分段生成：共 ${entries.length} 条`)

// SITE3-001 事3（L1SI242，依 TDCA-HANDOFF-EXEC-L1SI242-SITE3-001 §三）：prerender-manifest
// 同批重建——三族计数与库面（在册公开清单）同数，与上方索引同源同批产出；
// missing 非空时本脚本早已 exit 1（逐条具名在 stderr），落盘此处必为零缺（⛔ 空数组掩盖漏）。
// 发布流程固定项：凡内容面变更（新增件／生效／合并）后同批重跑本脚本——
// 落点 deploy/SITE-OPS-DEPLOY-CHECKLIST.md 例九（-792 载入）。
// NOTICEFAM-001：notice（说明与通知）入预渲染族——另编非撤除、五件仍预渲染，total 恒 128
const DOC_FAMILY_KEYS = { regulation: '制度', notice: '说明与通知', whitepapers: '白皮书', papers: '论文' }
const prerenderFamilies = {}
let prerenderTotal = 0
for (const [famKey, label] of Object.entries(DOC_FAMILY_KEYS)) {
  const n = counts[label] ?? 0
  prerenderFamilies[famKey] = n
  prerenderTotal += n
}
writeFileSync(join(OUT_DIR, 'prerender-manifest.json'),
  `${JSON.stringify({ generated_at: new Date().toISOString(), families: prerenderFamilies,
    total: prerenderTotal, missing }, null, 2)}\n`, 'utf8')
console.log(`✓ public/prerender-manifest.json 同批重建：total ${prerenderTotal}` +
  `（regulation ${prerenderFamilies.regulation}／whitepapers ${prerenderFamilies.whitepapers}／papers ${prerenderFamilies.papers}）`)
for (const f of FAMILY_ORDER) console.log(`  ${f}: ${counts[f]}`)
console.log(`  栏目页来源: ${columns.length} 项静态路由`)
if (exempted.length > 0) {
  console.log(`  ⚠ 豁免缺件 ${exempted.length} 件（白名单在册而仓内无源，已挂账候裁）：`)
  for (const s of exempted) console.log(`    ${s}`)
}
if (forbiddenStripped > 0) console.log(`  ⚠ 编号形态剥除: ${forbiddenStripped} 处（title/summary 命中禁则已剥除）`)
for (const s of stripLog) console.log(`    ${s}`)
console.log('  ✓ 零内部编号自校通过')
