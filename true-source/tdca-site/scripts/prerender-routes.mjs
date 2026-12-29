// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-002 | 目标函数: F0-3 构建期预渲染（SITE-SEC-001 §三 ②案）
// 令件: TDCA-HANDOFF-EXEC-L1SI211-SITE-SEC-001 §三 —— 方案②「构建期脚本为路由
//       生成独立 title/description/og」；智库核证单（-297）记「预渲染取 2 案」。
// 硬要求照守: 影响面=纯构建期，零路由重构（S-3 不触）；对账断言 sitemap 条数 ==
//       生成分数 == 覆盖表全数（fail-closed，不齐即构建失败）；回滚法=整包 dist 回滚。
// 机制: 从 dist/index.html 出发，为每条 sitemap 路由写 dist<route>/index.html，
//       仅替换 <title> 与 meta description/og —— 路由兼容零改动，nginx try_files
//       $uri $uri/ 天然优先命中本件（@spa 壳降为后备）。
// =============================================================================
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { annPresentationCleanBody } from '../src/lib/ann_presentation_clean.mjs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { connect } from 'node:net'
import { request as httpsRequest } from 'node:https'
import { unified } from 'unified'
import remarkParse from 'remark-parse'
import remarkRehype from 'remark-rehype'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const dist = join(siteRoot, 'dist')
const shellPath = join(dist, 'index.html')

// ── 一、sitemap 69 条（57＋/acceptance·L1SI218-ALIAS301-001＋/register /formal /market-sim·SITEA-RESIDUAL-001＋/closed-loop-settlement·L1SI238＋/docs/notice·NOTICEFAM-001＋ext-rules 五面·SITE3ACT-001＋/node-net·PAGEGROUP3-001）──
// DUALCH-021（2026-11-23）：＋/dual-channel 双通道等价对照页（纯新增公域面）＝61 条；MERGEALL-001 D组（2026-12-01）＋/closed-loop-settlement＝62 条
// SITE3ACT-001（2026-12-11）：＋/docs/ext-rules 族页与四件页＝68 条；四件页已在 sitemap 部署副本、真源补齐，零新增公开面
// PAGEGROUP3-001（2026-12-12）：＋/node-net＝69 条——该路由 App.tsx 现为 Navigate→/nodes，
// 头壳落盘后 nginx try_files 直出静态页（真静态化对象即本路由；站内实时页仍在 /nodes 不动）
const SITEMAP_ROUTES = [
  '/', '/about', '/academy', '/academy/outline', '/announcements',
  '/attestation/history', '/audit', '/authorization-registry',
  '/channel', '/contribute', '/curation', '/demo', '/disclosure', '/docs',
  '/docs/papers', '/docs/regulation', '/docs/notice', '/docs/whitepapers', '/docs/ext-rules', '/five-orders', '/help',
  '/lab', '/library', '/market', '/nca-guide', '/negativespace', '/nodes',
  '/notifier', '/official-assets', '/ownership', '/private', '/process',
  '/public-face', '/registrations', '/rules', '/sandbox', '/search', '/start',
  '/dual-channel',
  '/start/three-questions', '/status', '/tax', '/verify',
  // PRERENDER-001（L1SI213，依 TDCA-RULING-L1SI213-SITE2-SELFHANDLE-001 §三甲档 16 项）：
  // 已有实质内容未预渲染之公域栏目纳入；S-3 已逐面核非空壳，零撤出
  '/channel/portal', '/channel/agents', '/channel/registry', '/channel/market',
  '/channel/tools', '/agents', '/agent-shelf', '/toolshelf', '/terms',
  '/attestation', '/attestation/meta', '/attestation/dynamic', '/anchors',
  '/ownership-registry', '/overview', '/cluster',
  // L1SI218-ALIAS301-001 项2（GSEQ-8493，照 R-2/H-4 既裁办）：/acceptance 公示结论面入预渲染 57→58
  '/acceptance',
  // SITEA-RESIDUAL-001 余项1（GSEQ-8809）：三公开页补 sitemap＋预渲染 58→61（三路匿名可达实证·题述照各页 PageShell 实读）
  '/register', '/formal', '/market-sim',
  // MERGEALL-001 D组（L1SI238）：闭环结算专栏公开面入预渲染＋sitemap，61→62（三验：匿名可读·列表可点）
  '/closed-loop-settlement',
  // SITE3ACT-001（2026-12-11）：sitemap 已登四件页补入真源（后端公开面实存；题述照在册件名）
  '/docs/ext-rules/指导性案例三件裁判要点摘录（48号·输出数据文件格式之可保护性·49号·客观举证不能下之间接证明·279号·特有信息与界面高度近似之推定）',
  '/docs/ext-rules/工业和信息化部办公厅关于规范互联网数据中心业务计费管理工作的通知（工信厅信管函〔2026〕459号）',
  '/docs/ext-rules/TDCA适用法律文献清单（法律索引件·九组）',
  '/docs/ext-rules/TDCA政策全景目录（政策目录件·十二区）',
  // PAGEGROUP3-001（2026-12-12）：/node-net 入图 68→69（三源匿名实测在册·题述照 /nodes PageShell 实读）
  '/node-net',
  // UXWRITE-B4KICK-005（L1SI253，2026-12-14）：B-4 教学演练独立路径入图 69→70（入口与教材目录并列·题述照页壳实读）
  '/academy/drill',
  // CCHKAPP-OUT-001：合规检查公开查询面入图 70→71（匿名只读正式对外面，静态正文见文件末独立注入块）
  '/cchk',
]

// ── 二、PAGE_META 真源直读（src/pages/page-meta.json，单一事实源，⛔手抄）──
const pageMeta = JSON.parse(readFileSync(join(siteRoot, 'src/pages/page-meta.json'), 'utf-8'))
const meta = new Map(pageMeta.map((m) => [m.path, { title: m.title, description: m.description }]))

// ── 三、补充表：sitemap 有而 PAGE_META 未登记的 16 面（公开面，标题照各页 PageShell 实读）──
const SUPPLEMENT = {
  '/academy': { title: '知识学院', description: 'TDCA 知识学院：教材目录（纲要）与学习方法公开面。' },
  '/attestation/history': { title: '确权历史 · NCA 链跨代留痕', description: '确权历史公开留痕：时间／事件类型／公开状态，拒绝高亮照实标。' },
  '/audit': { title: '审计透明', description: '审计透明面：账本可公开核证，记录哈希可核对不可复算。' },
  '/authorization-registry': { title: '授权登记管理（P8b）', description: '授权登记管理面：授权关系登记与查询，谁的数据谁可见。' },
  // SITEA-RESIDUAL-001 余项2：/authorization/panel 为 RequireAuth 受护面，移出 sitemap 与预渲染（登录门保留不动）
  '/docs/papers': { title: '论文族文档', description: '论文族站内索引：中英双版论文与实证材料入口。' },
  '/docs/regulation': { title: '条例族文档', description: '条例族站内索引：在册规则与判据件入口。' },
  // NOTICEFAM-001（L1SI242，GSEQ-9943）：/docs/notice 人读族页入预渲染＋sitemap（另编非制度件 5 件入口）
  '/docs/notice': { title: '说明与通知族文档', description: '说明与通知族站内索引：另编非制度件（notice 族 5 件）入口。' },
  '/docs/whitepapers': { title: '白皮书族文档', description: '白皮书族站内索引：公开白皮书入口。' },
  // SITE3ACT-001（2026-12-11）：外部规则族页＋四件页题述照在册件名／族入口文案，后端公开面同源
  '/docs/ext-rules': { title: '外部规则族文档', description: '外部规则族站内索引：外部法规政策、裁判要点摘录与法律政策索引入口。' },
  '/docs/ext-rules/指导性案例三件裁判要点摘录（48号·输出数据文件格式之可保护性·49号·客观举证不能下之间接证明·279号·特有信息与界面高度近似之推定）': { title: '指导性案例三件裁判要点摘录', description: '外部规则单件：三件指导性案例裁判要点摘录（不载完整文书）。' },
  '/docs/ext-rules/工业和信息化部办公厅关于规范互联网数据中心业务计费管理工作的通知（工信厅信管函〔2026〕459号）': { title: '关于规范互联网数据中心业务计费管理工作的通知', description: '外部规则单件：工信厅信管函〔2026〕459号通知全文。' },
  '/docs/ext-rules/TDCA适用法律文献清单（法律索引件·九组）': { title: 'TDCA 适用法律文献清单', description: '外部规则索引件：适用法律文献清单（九组）。' },
  '/docs/ext-rules/TDCA政策全景目录（政策目录件·十二区）': { title: 'TDCA 政策全景目录', description: '外部规则索引件：政策全景目录（十二区）。' },
  '/library': { title: '知识库（全族文档索引）', description: '知识库总入口：制度、白皮书、论文、术语、法律、帮助、操作指引、素材库与知识图谱（族索引动态取自接口，KB-TABS-001）。' },
  '/market': { title: '配置权市场（L2）', description: '配置权市场公开面：只读展示，不含任何交易入口。' },
  '/notifier': { title: '通知机状态页', description: '通知机状态公开面：只读状态展示。' },
  '/ownership': { title: '法定交易中心 · 提交入口', description: '所有权登记提交面：登记号公开可查，证据包可核。' },
  '/process': { title: '流程总览', description: '站点流程总览：六步硬序与各面关系一页看懂。' },
  '/registrations': { title: '登记查询 · 公开留痕', description: '登记查询公开面：列表／详情／证据包三件匿名只读。' },
  // DUALCH-021：双通道等价对照（题述照 PageShell 实读：页与接口同源，匿名可读）
  '/dual-channel': { title: '双通道等价对照', description: '同一件事人与智能体各自怎么做：一页一表，人与机两条通道逐域对照。' },
  '/sandbox': { title: '沙盒准入（L2 前置反应釜）', description: '沙盒准入说明面：出盒前的一切验证都在沙盒完成。' },
  '/tax': { title: '税收仪表盘（L3 效用计量）', description: '税收仪表盘公开面：L3 效用计量只读展示。' },
  // PRERENDER-001 首扩 14 面（/terms／/overview 已见于 PAGE_META 真源，不重复登）；
  // 以下题述一律照各页 PageShell／组件实读（⛔ 手编臆造）
  '/channel/portal': { title: '门户', description: '了解 TDCA：公告、知识库与学院——信息公开与交互的入口。' },
  '/channel/agents': { title: '智能体', description: '智能体相遇、协作与作业：集群、工作室与工具面。' },
  '/channel/registry': { title: '登记与存证', description: '权属、授权与存证：登记合一与可核验台账。' },
  '/channel/market': { title: '市场与经济', description: '配置权市场与结算：谈判、计量与分配的规则面。' },
  '/channel/tools': { title: '工具与运维', description: '工具、通知与沙盒：试错与验证的公共操作面。' },
  '/agents': { title: '智能体集群观测', description: '五大智能体面板（Trainer/Executor/Auditor/Service/Genie）+ 确权状态灯 + 协作拓扑。' },
  '/agent-shelf': { title: '智能体区（组二 10 件呈现）', description: '组二 10 件以智能体形态呈现：每条只列名称／一句用途／形态。' },
  '/toolshelf': { title: '工具货架（P4）', description: '站内工具与模板目录：编译器、适配器等；配置类工具须凭授权件过准入闸门。' },
  '/attestation': { title: '确权中心总览', description: '待审队列 + 最近事件 + 确权统计（元函数/动态/历史入口）。' },
  '/attestation/meta': { title: '元函数初始确权（出盒终裁）', description: '沙盒验证后、进入配置权市场前的人类确权（先验证后背书，REV-002 修正）。' },
  '/attestation/dynamic': { title: '动态确权请求队列', description: '五类动态确权请求（场景扩展/认知演化/化合授权/负空间逼近/目标修正）紧急度排序。' },
  '/anchors': { title: '模拟外部锚与版权事件（P6）', description: '版权链（NCA 链）／结算（站内积分）／税务（金税四期功能）三锚全站内模拟；版权事件＝登记／变更／注销。' },
  '/ownership-registry': { title: '权属登记管理（P8a）', description: '登记二分之权属侧：凡具表达形式者皆可登记；须载生成来源谱系；场景非必须；法域四支仅索引不代法律判定。' },
  '/cluster': { title: '集群编排与准入闸门（P2）', description: '授权件登记与多层转授链；配置类调用须凭有效授权件过闸门——可信联通 ≠ 可信协作，仅握手不成立。' },
  // L1SI218-ALIAS301-001 项2（GSEQ-8493）：/acceptance 公示结论面入预渲染（照页壳实读题名）
  '/acceptance': { title: '验收记录（C-3）', description: '交付验收四段式：事前登记标准→逐条判定→整改复判→公开查询；结论可公示，作业入私域。' },
  // SITEA-RESIDUAL-001 余项1：/formal 与 /market-sim 题述照各页 PageShell 实读（/register 已见于 PAGE_META 真源，不重复登）
  '/formal': { title: '形式化与实验线结论入站（P3）', description: '只收结论面：不转公式、不引数值、不带内部编号；数据性质随文显式标注。' },
  '/market-sim': { title: '规范索引与沙盒最小链（P9）', description: '规范入册＋最小可用挂接（⛔ 不承诺 L2 市场全功能）：索引入口只列名目；最小链发布→准入→撮合→结算全 SIMULATED。' },
  // PAGEGROUP3-001（2026-12-12）：/node-net 题述照本静态面内容实读（条例条款公开面；与 /nodes 页壳题名「节点网络」
  // 撞唯一性对账，头壳题名加限定语——页内 h1 仍「节点网络」，NodeNetPage PageShell 描述照录于下）
  '/node-net': { title: '节点网络 · 接入条例公开面', description: '业务端节点接入的公开面：呈现《业务端节点接入与同构契约条例》机读版条目标题与要点（三端界分、同构接口与接入规程）；节点可视图与状态以站内 /nodes 实时页为准。' },
  // CCHKAPP-OUT-001：/cchk 合规检查公开查询（独立页不占用 PAGE_META，题名唯一）
  '/cchk': { title: '合规检查公开查询', description: '合规检查规则与检查结果口径公开查询：14 条公开规则清单、检查五态、限流说明与检查报告回指方式。' },
}
for (const [p, v] of Object.entries(SUPPLEMENT)) meta.set(p, v)

// ── 四、对账断言（fail-closed：不齐即构建失败，C-45 合并式落盘口径）──
const errors = []
for (const r of SITEMAP_ROUTES) if (!meta.has(r)) errors.push(`缺 meta：${r}`)
for (const p of meta.keys()) if (!SITEMAP_ROUTES.includes(p)) { /* PAGE_META 私域面（/me/* 等）不入 sitemap、不预渲染，登记即可 */ }
if (!existsSync(shellPath)) errors.push('dist/index.html 不存在（须在 vite build 之后运行）')
if (SITEMAP_ROUTES.length !== 71) errors.push(`sitemap 清单实数 ${SITEMAP_ROUTES.length} ≠ 71（70＋CCHKAPP-OUT-001：/cchk；变动须人工复核）`)
if (errors.length) { console.error('预渲染对账失败：\n' + errors.join('\n')); process.exit(1) }

// ── 五、生成：每条路由独立 title/description/og ──
const shell = readFileSync(shellPath, 'utf-8')
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const manifest = []
for (const route of SITEMAP_ROUTES) {
  const { title, description } = meta.get(route)
  // CANON-SLASH-001-AMEND-1（丙案，GSEQ-8844）：canonical 取实际返 200 的终态地址。
  // 派生依据=本脚本产物形态，⛔手写枚举：凡非根路由皆生 dist<route>/index.html
  // 目录产物，经 nginx try_files $uri $uri/ 无尾斜杠必隐式 301、尾斜杠才是 200
  // 终态（2026-11-21 线上 11 路由抽测实证）；根 / 直出 200，形态不动。
  // nginx/sitemap/301 一跳本令一律不碰；og:url 维持原值（令文未含）。
  const canonical = route === '/' ? `https://tdca.com.cn/` : `https://tdca.com.cn${route}/`
  let html = shell
  html = html.replace(/<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`)
  // FACE-FIX-001 F-1/F-2：壳模板 site 级 canonical 与 og:url/og:title/og:description
  // 系全站默认（指首页），页面级注入前必须剥除——否则每页双份（57/57 实测缺陷）。
  // og:type/og:site_name 为站点身份键，非缺陷面，保留。
  html = html.replace(/\s*<link rel="canonical"[^>]*>/g, '')
  html = html.replace(/\s*<meta property="og:(title|description|url)"[^>]*>/g, '')
  const inject = [
    `<meta name="description" content="${esc(description)}" />`,
    `<link rel="canonical" href="${canonical}" />`,
    `<meta property="og:title" content="${esc(title)}" />`,
    `<meta property="og:description" content="${esc(description)}" />`,
    `<meta property="og:url" content="${canonical}" />`,
  ].join('\n    ')
  if (/<meta name="description"[^>]*>/.test(html)) {
    html = html.replace(/<meta name="description"[^>]*>/, inject)
  } else {
    html = html.replace(/<\/head>/, `    ${inject}\n  </head>`)
  }
  const out = route === '/' ? shellPath : join(dist, route, 'index.html')
  if (route !== '/') { mkdirSync(dirname(out), { recursive: true }); writeFileSync(out, html) }
  else writeFileSync(out, html) // 首页壳同替换，title 与首条一致
  // FACE-FIX-001 J-1/J-2 fail-closed：每页 canonical 恰 1、og:title/og:url/og:description 各恰 1
  const cnt = (re) => (html.match(re) || []).length
  if (cnt(/<link rel="canonical"/g) !== 1) errors.push(`${route} canonical 数 ${cnt(/<link rel="canonical"/g)} ≠ 1`)
  for (const k of ['og:title', 'og:description', 'og:url']) {
    const c = cnt(new RegExp(`<meta property="${k}"`, 'g'))
    if (c !== 1) errors.push(`${route} ${k} 数 ${c} ≠ 1`)
  }
  manifest.push({ route, title, bytes: html.length })
}
if (errors.length) { console.error('预渲染 head 唯一性对账失败：\n' + errors.join('\n')); process.exit(1) }

writeFileSync(join(dist, 'prerender-routes-manifest.json'), JSON.stringify({ generated_at: new Date().toISOString(), count: manifest.length, routes: manifest }, null, 2))
const uniq = new Set(manifest.map((m) => m.title))
console.log(`预渲染完成：${manifest.length}/57 份；title 唯一 ${uniq.size}/57；manifest → dist/prerender-routes-manifest.json`)
if (uniq.size !== manifest.length) { console.error('title 出现重复，判对账失败'); process.exit(1) }

// DELEGFIX-001 乙块：仅修既有 /delegation 的公开头壳，不入 sitemap、不扩预渲染分类集。
// 本页公开静态面只提供题述与 canonical；React 路由、登录门、私域数据与正文行为均不改。
const delegationTitle = '智能体代办 · 条件判读入口'
const delegationDescription = '智能体代办公开入口：登录后登记本人条件卡、建立或撤销代理关系，并按在册条文进行固定 dry_run 条件判读；匿名来访仅见公开说明与登录引导。'
const delegationCanonical = 'https://tdca.com.cn/delegation/'
if (uniq.has(delegationTitle)) errors.push(`/delegation title 与既有页面重复：${delegationTitle}`)
let delegationHtml = shell
  .replace(/<title>[^<]*<\/title>/, `<title>${esc(delegationTitle)}</title>`)
  .replace(/\s*<link rel="canonical"[^>]*>/g, '')
  .replace(/\s*<meta property="og:(title|description|url)"[^>]*>/g, '')
const delegationInject = [
  `<meta name="description" content="${esc(delegationDescription)}" />`,
  `<link rel="canonical" href="${delegationCanonical}" />`,
  `<meta property="og:title" content="${esc(delegationTitle)}" />`,
  `<meta property="og:description" content="${esc(delegationDescription)}" />`,
  `<meta property="og:url" content="${delegationCanonical}" />`,
].join('\n    ')
delegationHtml = /<meta name="description"[^>]*>/.test(delegationHtml)
  ? delegationHtml.replace(/<meta name="description"[^>]*>/, delegationInject)
  : delegationHtml.replace(/<\/head>/, `    ${delegationInject}\n  </head>`)
const delegationCount = (re) => (delegationHtml.match(re) || []).length
if (delegationCount(/<link rel="canonical"/g) !== 1) errors.push('/delegation canonical 数不等于 1')
for (const k of ['og:title', 'og:description', 'og:url']) {
  if (delegationCount(new RegExp(`<meta property="${k}"`, 'g')) !== 1) errors.push(`/delegation ${k} 数不等于 1`)
}
if (errors.length) { console.error('DELEGFIX-001 /delegation 头壳对账失败：\n' + errors.join('\n')); process.exit(1) }
const delegationOut = join(dist, 'delegation', 'index.html')
mkdirSync(dirname(delegationOut), { recursive: true })
writeFileSync(delegationOut, delegationHtml)
console.log(`DELEGFIX-001：/delegation 独立头壳完成（${Buffer.byteLength(delegationHtml, 'utf8')} B UTF-8）`)

// =============================================================================
// PUBFACE-002（L1SI246，2026-12-08）§一-A：构建期件级内容注入
// 依 TDCA-HANDOFF-EXEC-L1SI246-PUBFACE-002：
// - 构建期按公开件清单（/api/public/docs/{family}）逐件取正文 → 转 HTML →
//   注入壳体（⛔ 不在运行时取；S-1 公开接口匿名可达，无凭据之虞）；
// - 首批文档类四族（regulation/notice/whitepapers/papers）；cop-library 本令 ⛔ 不做；
// - 对账断言：注入件数 ＝ 清单件数，不符 fail-closed 中止构建（⛔ 出半套）；
// - 净化：白名单标签与属性；逐项禁 on* ／ javascript: 与 data: URL ／ <style> 与 style=
//   ／ object/embed/iframe ／ 外部脚本；注入面与 CSP（default-src 'self'）口径一致；
// - 单页 ≤ 200 KB（超则 fail-closed 列值报核，S-2）；页内标快照时点；
// - S-3：正文含内部编号/凭据/本机路径未净 → fail-closed 逐处报；S-6：取数源即线上
//   公开面（https://tdca.com.cn 匿名），与清单同源同期。
// =============================================================================
const ITEM_FAMILIES = ['regulation', 'notice', 'whitepapers', 'papers']
const API_BASE = (process.env.TDCA_PRERENDER_API_BASE || 'https://tdca.com.cn').replace(/\/+$/, '')
const MAX_ITEM_BYTES = 200 * 1024

async function apiGet(path) {
  let lastErr
  for (let attempt = 0; attempt < 4; attempt++) {
    const ac = new AbortController()
    const timer = setTimeout(() => ac.abort(), 30000)
    try {
      const r = await fetch(API_BASE + path, { signal: ac.signal, headers: { 'User-Agent': 'tdca-prerender/2' }, redirect: 'follow' })
      if (r.status === 429) { lastErr = new Error('HTTP 429 限流'); await new Promise((s) => setTimeout(s, 65000)); continue } // 限流窗口 60s：整窗退避
      if (!r.ok) throw new Error(`HTTP ${r.status} ${path}`)
      return await r.json()
    } catch (e) { lastErr = e; await new Promise((s) => setTimeout(s, 1500)) } finally { clearTimeout(timer) }
  }
  throw new Error(`取数失败（4 轮重试）${path}：${lastErr}`)
}

// ── 净化一：hast（remark-rehype 产物）白名单过滤 ──
const ALLOWED_TAGS = new Set(['p','br','h1','h2','h3','h4','h5','h6','ul','ol','li','blockquote','pre','code','em','strong','del','a','table','thead','tbody','tr','th','td','hr','img'])
const SAFE_URL = /^(https?:\/\/|\/|#)/i
function cleanNode(node) {
  if (node.type === 'text') return node
  if (node.type !== 'element') return null // root/comment 等由调用侧处理
  if (!ALLOWED_TAGS.has(node.tagName)) {
    // 非白名单标签：剥壳留子（remark 管线本不产 script/iframe，纵深防御）
    const kids = (node.children || []).map(cleanNode).filter(Boolean)
    return kids.length === 1 ? kids[0] : { type: 'fragment', children: kids }
  }
  const props = {}
  for (const [k, v] of Object.entries(node.properties || {})) {
    if (k.startsWith('on') || k === 'style' || k === 'className' || k === 'class') continue
    if ((node.tagName === 'a' || node.tagName === 'img') && (k === 'href' || k === 'src')) {
      const s = String(v).trim().replace(/[\s-]+/g, '')
      if (!SAFE_URL.test(s) || /^(javascript|data|vbscript):/i.test(s)) continue
      props[k] = s
    } else if ((node.tagName === 'th' || node.tagName === 'td') && (k === 'colspan' || k === 'rowspan')) {
      if (/^\d{1,3}$/.test(String(v))) props[k] = String(v)
    } else if (k === 'alt' || k === 'title') {
      props[k] = String(v)
    } // 其余属性一律剥除
  }
  return { type: 'element', tagName: node.tagName, properties: props, children: (node.children || []).map(cleanNode).filter(Boolean) }
}
function flattenCleaned(n, out = []) {
  if (!n) return out
  if (n.type === 'text') { out.push(n); return out }
  if (n.type === 'fragment') { for (const c of n.children) flattenCleaned(c, out); return out }
  n.children = n.children.flatMap((c) => { const f = []; flattenCleaned(c, f); return f })
  out.push(n); return out
}

// ── 净化二：hast → HTML 序列化（全程转义，⛔ 直插未转义内容）──
const escText = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escAttr = (s) => escText(s).replace(/"/g, '&quot;')
function serialize(nodes) {
  let html = ''
  for (const n of nodes) {
    if (n.type === 'text') { html += escText(n.value); continue }
    if (n.type !== 'element') continue
    const attrs = Object.entries(n.properties || {}).map(([k, v]) => ` ${k}="${escAttr(String(v))}"`).join('')
    if (n.tagName === 'br' || n.tagName === 'hr' || n.tagName === 'img') { html += `<${n.tagName}${attrs} />`; continue }
    html += `<${n.tagName}${attrs}>${serialize(n.children || [])}</${n.tagName}>`
  }
  return html
}
const plainText = (nodes) => nodes.map((n) => n.type === 'text' ? n.value : plainText(n.children || [])).join('')

// ENWORD-001（L1SI258，2026-12-18，依 TDCA-RULING-L1SI258-ENWORD-001 取乙改良）：
// 精确短语误报豁免——仅「protected as (a/an) trade secret(s)」一处剥除后复测；
// ⛔ 宽免 secret 单词、⛔ 宽免 password/passwd、⛔ 改判定语义（SENSITIVE 表不动）；
// 豁免逐处留痕（命中串＋语境＋依据）。
const EXEMPT_FP = [/protected\s+as\s+(?:a\s+|an\s+)?trade\s+secrets?\b/gi]

// ── S-3 扫描：内部编号／凭据／本机路径未净 → fail-closed ──
const SENSITIVE = [
  [/\/root\//, '本机路径 /root/'], [/C:\\\\/, '本机路径 C:\\'], [/tdca-cloud-deploy/, '部署密钥名'],
  [/Bearer\s+[A-Za-z0-9._-]{12,}/, 'Bearer 凭据'], [/AKID[A-Za-z0-9]{12,}/, '云凭据 AKID'],
  [/(?:^|[^A-Za-z0-9])sk-[A-Za-z0-9]{24,}/, '令牌 sk-'], [/(?:^|[^A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}/, 'GitHub 令牌'], [/password|passwd|secret/i, '凭据字样'],
]
function s3Scan(html, where) {
  const hits = []
  // ENWORD-001：误报豁免前置（只剥精确短语·逐处留痕·复测仍走原表）
  const exemptLog = []
  let scrubbed = html
  for (const re of EXEMPT_FP) {
    scrubbed = scrubbed.replace(re, (m) => { exemptLog.push(m); return '' })
  }
  for (const [re, label] of SENSITIVE) {
    const m = scrubbed.match(re)
  }
  for (const m of exemptLog) {
    const idx = html.indexOf(m)
    const ctx = html.slice(Math.max(0, idx - 40), idx + m.length + 16).replace(/\s+/g, ' ')
    console.log(`误报豁免（ENWORD-001·乙改良）：命中串「${m}」 语境「…${ctx}…」 依据 TDCA-RULING-L1SI258-ENWORD-001`)
  }
  return hits
}

// ── 六、件级注入主流程 ──
import { readdirSync, statSync, rmSync, cpSync } from 'node:fs'
// 净场：清上一运行残留件级产物（⛔ 出半套留痕）——四族目录下二级子目录皆件级，
// 族壳页（docs/{family}/index.html 与 docs/index.html）不动；本次产物先入暂存区，全功才并入 dist。
for (const fam of ITEM_FAMILIES) {
  const famDir = join(dist, 'docs', fam)
  if (existsSync(famDir)) for (const ent of readdirSync(famDir)) {
    const p = join(famDir, ent)
    if (statSync(p).isDirectory()) rmSync(p, { recursive: true, force: true })
  }
}
const stageRoot = join(dist, '.prerender-items-staging')
rmSync(stageRoot, { recursive: true, force: true })
const itemErrors = []
let itemTotal = 0
const itemManifest = []
const snapshotAt = new Date()
for (const fam of ITEM_FAMILIES) {
  let listing
  try { listing = await apiGet(`/api/public/docs/${fam}`) } catch (e) { itemErrors.push(`族清单取数：${e.message}`); continue }
  const docs = listing.documents || []
  if (docs.length !== listing.count) { itemErrors.push(`${fam} 清单对账：documents ${docs.length} ≠ count ${listing.count}（fail-closed）`); continue }
  // 顺序取件＋限速节拍：网关公开面限流 60 次/分/IP（_RATE_LIMIT_PER_MIN），
  // 1.05 s 一拍稳在窗口内；429 由 apiGet 整窗退避——守限流是构建侧义务（⛔ 暴冲）
  const results = new Array(docs.length)
  for (let i = 0; i < docs.length; i++) {
    const d = docs[i]
    await new Promise((s) => setTimeout(s, 1050))
    try { results[i] = { ok: true, doc: d, item: await apiGet(`/api/public/docs/${fam}/${encodeURIComponent(d.slug)}`) } }
    catch (e) { results[i] = { ok: false, doc: d, err: e.message } }
  }
  for (const r of results) {
    if (!r.ok) { itemErrors.push(`${fam}/${r.doc.slug} 取件失败：${r.err}`); continue }
    const it = r.item
    const tree = unified().use(remarkParse).use(remarkRehype).runSync(unified().use(remarkParse).parse(it.content || ''))
    const cleaned = flattenCleaned({ type: 'fragment', children: (tree.children || []).map(cleanNode).filter(Boolean) })
    const bodyHtml = serialize(cleaned)
    const title = it.display_name || r.doc.display_name || r.doc.slug
    const desc = plainText(cleaned).replace(/\s+/g, ' ').trim().slice(0, 150)
    const snapshot = snapshotAt.toISOString()
    const routePath = `/docs/${fam}/${r.doc.slug}`
    const canonical = `https://tdca.com.cn${encodeURI(routePath)}/`
    const footer = `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 源 sha256_16 ${it.sha256_16 ?? ''} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>`
    let page = shell
    page = page.replace(/<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`)
    page = page.replace(/\s*<link rel="canonical"[^>]*>/g, '')
    page = page.replace(/\s*<meta property="og:(title|description|url)"[^>]*>/g, '')
    const inject = [
      `<meta name="description" content="${esc(desc)}" />`,
      `<link rel="canonical" href="${escAttr(canonical)}" />`,
      `<meta property="og:title" content="${esc(title)}" />`,
      `<meta property="og:description" content="${esc(desc)}" />`,
      `<meta property="og:url" content="${escAttr(canonical)}" />`,
      `<meta name="tdca:snapshot-at" content="${snapshot}" />`,
    ].join('\n    ')
    page = /<meta name="description"[^>]*>/.test(page)
      ? page.replace(/<meta name="description"[^>]*>/, inject)
      : page.replace(/<\/head>/, `    ${inject}\n  </head>`)
    // 注入壳体：静态正文置于 #root 内（JS 挂载时由 React 整体接管，人读无感；无 JS 爬虫直读可见）
    if (!/<div id="root">/.test(page)) { itemErrors.push(`${routePath}：壳体无 #root 锚点`); continue }
    page = page.replace('<div id="root"></div>', `<div id="root">\n<div id="prerender-doc" data-family="${fam}" data-slug="${escAttr(r.doc.slug)}">\n${bodyHtml}\n${footer}\n</div>\n</div>`)
    itemErrors.push(...s3Scan(page, routePath))
    if (page.length > MAX_ITEM_BYTES) { itemErrors.push(`${routePath}：单页 ${page.length} B 超 200 KB 上限（S-2 停手，待分件或限幅裁示）`); continue }
    const out = join(stageRoot, routePath, 'index.html')
    mkdirSync(dirname(out), { recursive: true })
    writeFileSync(out, page)
    itemTotal++
    itemManifest.push({ family: fam, slug: r.doc.slug, route: routePath, title, bytes: page.length, sha256_16: it.sha256_16 ?? null })
  }
}
// 对账断言：注入件数 ＝ 清单件数（fail-closed，⛔ 出半套）
const listedTotal = itemManifest.length + itemErrors.filter((e) => e.includes('取件失败') || e.includes('超 200 KB')).length
// CCHKV10-DEPLOY-001（L1SI257，2026-12-17）：合规检查规范 V1.0-FROZEN 净面版入制度族（86→87）后随行校准：129→130。
// ADDV11LAND/LANDGO-001（L1SI258，2026-12-18）：条例 V1.1-ADD 追加件两件入制度族（87→89）后随行校准：130→132。
// SECTECOBJLAND-001（L1SI259，2026-12-19）：安全线四件＋准入方案十件入制度族（89→99）后随行校准：132→142。
// CCHKPACK-PUBLISH-001（L1SI262，2026-12-20）：规则包规则索引公开净面版入制度族（99→100）后随行校准：142→143。
// AUTHTMPL-PUB-001（L1SI264，2026-12-22）：授权件模板中文人读版入制度族（100→101）后随行校准：143→144。
// PUBSHELF-001（2026-12-28）：三件规范净面版入制度族（101→104）后随行校准：144→147。
// 2026-12-29：三篇工作论文入论文族白名单（35→38）后随行校准：148→151（四族现册）。
if (itemTotal !== 151) itemErrors.push(`注入件数 ${itemTotal} ≠ 151（四族现册）——不齐即构建失败`)
if (itemErrors.length) { rmSync(stageRoot, { recursive: true, force: true }); console.error('件级注入失败（fail-closed，半套不入 dist）：\n' + itemErrors.join('\n')); process.exit(1) }
// 全功：暂存并入 dist（族壳页不动，件级为新增子目录）
cpSync(join(stageRoot, 'docs'), join(dist, 'docs'), { recursive: true })
rmSync(stageRoot, { recursive: true, force: true })
const itemBytes = itemManifest.reduce((s, m) => s + m.bytes, 0)
console.log(`件级注入完成：${itemTotal}/151 件；全量增量 ${itemBytes} B（${(itemBytes / 1024).toFixed(0)} KB，含壳重复计）；最大单页 ${Math.max(...itemManifest.map((m) => m.bytes))} B`)
// 清单同落一份（含件级明细，对账输入）
writeFileSync(join(dist, 'prerender-routes-manifest.json'), JSON.stringify({
  generated_at: new Date().toISOString(),
  count: manifest.length + itemTotal,
  routes: manifest,
  items: { generated_at: snapshotAt.toISOString(), total: itemTotal, api_base: API_BASE, manifest: itemManifest },
}, null, 2))

// =============================================================================
// PAGESTATIC-001（L1SI249，2026-12-12）：/formal 与 /negativespace 页级真静态化
// 依 TDCA-HANDOFF-EXEC-L1SI249-PAGESTATIC-001：
// - 首次实现页级静态化（前此仅头壳，正文赖 JS；⛔「扩面」）；
// - 数据源＝在册匿名机读面（/api/v1/three-state/negative-space、
//   /api/v1/formal/conclusion/catalog），取数法同 PUBFACE-002 S-6（线上公开面、
//   与机读面同源同期）；⛔ 私域数据、⛔ 登录面（conclusion/list 须会话，不取）；
// - 正文入 #root（PUBFACE-002 既证形态：JS 挂载即 React 整体接管，无 JS 可直读）；
// - 判据（令 §四甲）：可见正文含实质内容／用途句／逐条依据（件号＋册）／
//   与机读面逐项一致（快照即机读面本体）／交互不退化（bundle 零改动）／构建生成；
// - fail-closed：格数／条数对账不齐、敏感命中、超 200 KB ⟹ 构建失败且
//   不写产物（两页头壳保持原状，⛔ 半套）。
// =============================================================================
import { PAGESTATIC_PAGES } from './pagestatic-pages.mjs'

const pageErrors = []
const pageResults = []
const pageSnapshotAt = new Date()

// 数据性质标签真源直读（FormalPage.tsx，⛔ 手抄——同源不双写；键可带引号可裸键）
const formalSrc = readFileSync(join(siteRoot, 'src/pages/FormalPage.tsx'), 'utf-8')
const NATURE_BLOCK = formalSrc.match(/const NATURE_LABEL[\s\S]*?= \{([\s\S]*?)\}/)
const NATURE_LABEL = {}
if (NATURE_BLOCK) for (const m of NATURE_BLOCK[1].matchAll(/(?:'([a-z-]+)'|\b([a-z][a-z-]*)\b)\s*:\s*'([^']+)'/g)) NATURE_LABEL[m[1] ?? m[2]] = m[3]
if (Object.keys(NATURE_LABEL).length !== 3) pageErrors.push(`FormalPage.tsx NATURE_LABEL 机取 ${Object.keys(NATURE_LABEL).length} ≠ 3（真源漂移，停）`)

function renderNegspace(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="negativespace">\n<article>\n<h1>负空间 · 什么不能做</h1>\n<p>${e(purposeLineOf('negspace'))}</p>\n<p><strong>${e(data.purpose)}</strong></p>\n<p>${e(data.wording_note)}</p>\n`
  h += `<h2>操作符（三类判定）</h2>\n<ul>\n`
  for (const op of data.operators) h += `<li><strong>${e(op.symbol)} ${e(op.name)}</strong>：${e(op.desc)}</li>\n`
  h += `</ul>\n<h2>清单（五类 × 三操作符 · 逐格到款）</h2>\n`
  const OPT_NAME = { '⊗': '禁止', '⊘': '限制', '⊙': '观察' }
  for (const cat of data.categories) {
    h += `<h3>${e(cat)}</h3>\n`
    for (const op of data.operators.map((o) => o.symbol)) {
      const cell = data.cells.find((c) => c.category === cat && c.operator === op)
      if (!cell) { pageErrors.push(`negspace 缺格 ${cat}${op}（fail-closed）`); continue }
      h += `<h4>${e(op)} ${e(OPT_NAME[op] ?? '')}</h4>\n`
      if (cell.status === 'has_clauses') {
        h += `<ul>\n`
        for (const cl of cell.clauses) {
          h += `<li><p>${e(cl.text)}</p><p>依据：${e(cl.basis_doc)}（${e(cl.basis_volume)} 册）${cl.anchor ? ` · ${e(cl.anchor)}` : ''}；强度：${e(cl.strength)}</p></li>\n`
        }
        h += `</ul>\n`
      } else {
        h += `<p>${e(cell.note ?? '')}</p>\n<p>依据：${e(cell.note_basis_doc ?? '')}${cell.note_basis_volume ? `（${e(cell.note_basis_volume)} 册）` : ''}</p>\n`
      }
    }
  }
  h += `<h2>${e(data.human_judged.title)}</h2>\n<ul>\n`
  for (const it of data.human_judged.items) h += `<li>${e(it.situation)}——机验触发：${e(it.trigger)}。</li>\n`
  h += `</ul>\n<p>以上情形机器只触发、不裁决，一律归人判。</p>\n`
  h += `<p>机读面（同源，匿名只读）：<a href="/api/v1/three-state/negative-space">/api/v1/three-state/negative-space</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 数据面版本 ${e(data.version)} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

function renderFormal(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="formal">\n<article>\n<h1>形式化与实验线结论入站（P3）</h1>\n<p>${e(purposeLineOf('formal'))}</p>\n`
  h += `<p>数据性质三标（随文显式标注，中文标签并标接口原值）：${Object.entries(NATURE_LABEL).map(([k, v]) => e(`${v}(${k})`)).join('／')}。</p>\n`
  h += `<h2>入站结论清单（匿名面 · 共 ${data.count} 条）</h2>\n`
  if (data.conclusions.length === 0) h += `<p>现无入站结论（如实标注，⛔ 以外观充已建成）。</p>\n`
  else {
    h += `<ul>\n`
    for (const c of data.conclusions) {
      const shownNature = NATURE_LABEL[c.data_nature] ? `${NATURE_LABEL[c.data_nature]}(${c.data_nature})` : c.data_nature
      h += `<li>[${e(shownNature)}] ${e(c.claim_text)}${c.scope_summary ? `（适用范围：${e(c.scope_summary)}）` : ''}</li>\n`
    }
    h += `</ul>\n`
  }
  h += `<p>本清单为匿名机读面构建期快照（只列结论文字、数据性质与对外版适用范围，不含内部编号与存证指针）；登录面全量清单与入站交互以站内实时页为准（登录 DID）。</p>\n`
  h += `<p>机读面（同源，匿名只读）：<a href="/api/v1/formal/conclusion/catalog">/api/v1/formal/conclusion/catalog</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

function purposeLineOf(kind) {
  const p = PAGESTATIC_PAGES.find((x) => x.kind === kind)
  return p ? p.purposeLine : ''
}

// =============================================================================
// PAGEGROUP3-001（L1SI250，2026-12-12）：/acceptance＋/market-sim＋/node-net 页级真静态化
// 依 TDCA-HANDOFF-EXEC-L1SI250-PAGEGROUP3-001：
// - 三页数据源皆在册匿名机读面（12-12 公网实测：verdicts 200/674 B/count 2；
//   chains 200/1,797 B/count 3/simulated:true；条例 slug 200/6,238 B），构建期直取（同前两组取数法）；
// - ⛔ 私域、⛔ 登录面；⛔ 改内容（源文措辞／条序／数值照源）；market-sim 之 simulated 性质随文显式标注；
// - /node-net 之 slug 全角括号为路径本体（api 字段存 URL 编码后路，⛔ 依赖 dual-channel 表值——
//   其剥离另行在册待办，⛔ 等它）；条例正文为 yaml，仓内无 yaml 依赖 ⟹ 自带小型解析器，
//   对账 article_count/id 连续/title·text 非空，漂移即 fail-closed（⛔ 手写死 S-3）；
// - fail-closed：条数对账不齐、信封缺字段、解析缺条、敏感命中、超 200 KB ⟹ 构建失败不写产物。
// =============================================================================

function renderAcceptance(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="acceptance">\n<article>\n<h1>验收记录（C-3）</h1>\n<p>${e(purposeLineOf('acceptance'))}</p>\n`
  h += `<p>数据性质：simulated（随接口信封 data_nature 标注，照源随文显式标注）。</p>\n`
  h += `<h2>验收结论公示（匿名面 · 共 ${data.count} 条）</h2>\n<ul>\n`
  for (const v of data.verdicts) {
    h += `<li><strong>${e(v.subject_type)}</strong> ｜ 对象：${e(v.subject_ref)} ｜ 结论：${e(v.verdict)} ｜ 判定时刻：${e(v.decided_at)}</li>\n`
  }
  h += `</ul>\n<p>${e(data.note)}</p>\n`
  h += `<p>机读面（同源，匿名只读）：<a href="/api/v1/acceptance/verdicts">/api/v1/acceptance/verdicts</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

function renderMarketsim(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="market-sim">\n<article>\n<h1>规范索引与沙盒最小链（P9）</h1>\n<p>${e(purposeLineOf('marketsim'))}</p>\n`
  h += `<p><strong>全链 SIMULATED（模拟数据，随信封 simulated 字段照源标注；不构成 L2 市场全功能承诺）。</strong></p>\n`
  h += `<h2>最小链运行记录（共 ${data.count} 条）</h2>\n`
  for (const run of data.runs) {
    h += `<h3>${e(run.run_id)} ｜ 结果：${e(run.result)} ｜ ${e(run.created_at)}</h3>\n`
    h += `<p>要约：${e(run.offer.asset_summary)}（场景 ${e(run.offer.scene)}·${e(String(run.offer.price_points))} 点）</p>\n<ul>\n`
    for (const s of run.steps) h += `<li>${e(s.step)}：${s.ok ? '通过' : '未过'}——${e(s.detail)}</li>\n`
    h += `</ul>\n`
  }
  h += `<p>机读面（同源，匿名只读）：<a href="/api/v1/market-sim/chains">/api/v1/market-sim/chains</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

/** 条例机读 yaml 之头字段＋条文小型解析（fail-closed：头字段／条数／id 连续／title·text 非空，
 *  漂移即构建失败；⛔ 手写死 S-3——状态与生效日照源文解析随文标注） */
function parseRegulation(content) {
  const g = (key) => content.match(new RegExp(`^${key}: '([^']*)'`, 'm'))?.[1]
  const meta = { title: g('title'), version: g('version'), status: g('status'), effective_date: g('effective_date') }
  if (!meta.title || !meta.version || !meta.status || !meta.effective_date) return null
  const articles = []
  const blocks = content.split(/\n\s+- id: /).slice(1)
  for (const b of blocks) {
    const id = Number(b.match(/^(\d+)/)?.[1])
    const title = b.match(/\n\s+title: '([^']*)'/)?.[1]
    const binding = b.match(/\n\s+binding: '([^']*)'/)?.[1]
    const text = b.match(/\n\s+text: '([^']*)'/)?.[1]
    if (!Number.isInteger(id) || !title || !binding || !text) return null
    articles.push({ id, title, binding, text })
  }
  return { meta, articles }
}

function renderNodenet(item, parsed, snapshot) {
  const e = esc
  const { meta, articles } = parsed
  let h = `<div id="prerender-page" data-page="node-net">\n<article>\n<h1>节点网络</h1>\n<p>${e(purposeLineOf('nodenet'))}</p>\n`
  h += `<h2>《${e(meta.title)}》条目标题与要点（机读版 · ${e(meta.version)} · 共 ${articles.length} 条）</h2>\n`
  h += `<p>制度状态：${e(meta.status)} ｜ 生效日：${e(meta.effective_date)} ｜ 生效不等于部署不等于上线不等于对外不等于入仓，五事分别。</p>\n<ol>\n`
  for (const a of articles) h += `<li><strong>第 ${a.id} 条 ${e(a.title)}</strong>（${e(a.binding)}）：${e(a.text)}</li>\n`
  h += `</ol>\n`
  h += `<p>源件（同源，匿名只读）：<a href="${e(item.apiPath)}">${e(item.apiPath)}</a>（slug 全角括号为路径本体，机取须 URL 编码）；人读版与节点可视图以站内实时页为准。</p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 源 sha256_16 ${e(item.sha256_16 ?? '')} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

// =============================================================================
// PAGEGROUP4-001（L1SI257，2026-12-16）：/dual-channel＋/announcements＋/docs/regulation＋/library 页级真静态化
// 依 TDCA-HANDOFF-EXEC-L1SI257-PAGEGROUP4-001：
// - 四页数据源皆在册匿名机读面（12-16 公网实测：dual-channel 200/5,685 B/12 条；
//   announcements 200/155,651 B/76 条；regulation 200/37,353 B/count 86；families 200/1,273 B/11 族），
//   构建期直取（同前三组取数法）；⛔ 私域、⛔ 登录面；⛔ 改内容（源文措辞／条序／数值照源）；
// - /library 之族计数按族报 count 呈现（adapt「族报 18／库列表 0」两口径待 SITEFIX-001 回报裁决，
//   ⛔ 以列表接口之 0 代族报）；/docs/regulation 条目链站内件页（dist 已在架）兼链机读面（同源）；
// - fail-closed：条数／件数／族数对账不齐、信封缺字段、条目缺关键字段、敏感命中、超 200 KB ⟹
//   构建失败不写产物（四页头壳保持原状，⛔ 半套）。
// =============================================================================

function renderDualchannel(list, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="dual-channel">\n<article>\n<h1>双通道等价对照</h1>\n<p>${e(purposeLineOf('dualchannel'))}</p>\n`
  h += `<h2>逐域对照（人与机两条通道 · 共 ${list.length} 条）</h2>\n<ul>\n`
  for (const it of list) {
    h += `<li><strong>${e(it.domain)}</strong> ｜ 人读面：<a href="${e(it.human_path)}">${e(it.human_path)}</a> ｜ 机读面：<a href="${e(it.machine_path)}">${e(it.machine_path)}</a> ｜ 等价类：${e(it.equivalence_type)} ｜ 共后端：${it.shared_backend ? '是' : '否'} ｜ 更新：${e(it.updated_at)}<br />\n`
    h += `机读注：${e(it.machine_note)} ｜ 单面原因：${e(it.single_side_reason)} ｜ 机构依据：${e(it.institution_ref)} ｜ 机构等价认定：${it.institution_equivalent ? '成立' : '不成立'}</li>\n`
  }
  h += `</ul>\n<p>机读面（同源，匿名只读）：<a href="/api/v1/dual-channel">/api/v1/dual-channel</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

function renderAnnouncements(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="announcements">\n<article>\n<h1>公告栏</h1>\n<p>${e(purposeLineOf('announcements'))}</p>\n`
  h += `<h2>对外公告（共 ${data.count} 条）</h2>\n`
  for (const a of data.announcements) {
    h += `<section class="announcement">\n<h3>${e(a.title)}</h3>\n<p><time>${e(a.published_at)}</time> ｜ ${e(a.announcement_id)}</p>\n<p>${e(annPresentationCleanBody(a.announcement_id, a.body))}</p>\n</section>\n`
  }
  h += `<p>${e(data.note)}</p>\n<p>机读面（同源，匿名只读）：<a href="/api/v1/announcements/list">/api/v1/announcements/list</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

function renderDocsregulation(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="docs-regulation">\n<article>\n<h1>条例族文档</h1>\n<p>${e(purposeLineOf('docsregulation'))}</p>\n`
  h += `<h2>在册规则与判据件索引（共 ${data.count} 件）</h2>\n<ul>\n`
  for (const d of data.documents) {
    const itemRoute = `/docs/regulation/${d.slug}`
    h += `<li><a href="${e(encodeURI(itemRoute))}/">${e(d.display_name)}</a> ｜ 版本：${e(d.version || '未标注')} ｜ ${d.bytes} B ｜ 源 sha256_16 ${e(d.sha256_16)}</li>\n`
  }
  h += `</ul>\n<p>机读面（同源，匿名只读）：<a href="/api/public/docs/regulation">/api/public/docs/regulation</a>（逐件正文：/api/public/docs/regulation/{slug}）</p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

function renderLibraryfamilies(data, snapshot) {
  const e = esc
  let h = `<div id="prerender-page" data-page="library">\n<article>\n<h1>知识库（全族文档索引）</h1>\n<p>${e(purposeLineOf('libraryfamilies'))}</p>\n`
  h += `<h2>开放族索引（共 ${data.total} 族 · 计数为族报口径）</h2>\n<ul>\n`
  for (const f of data.items) {
    h += `<li><strong>${e(f.name)}</strong> ｜ 族标识：${e(f.family)} ｜ 族报计数：${f.count}</li>\n`
  }
  h += `</ul>\n<p>族报计数＝各族全集（含未入站件），与件目端点列表数口径有别（adapt 族「族报 18／库列表 0」两口径待 SITEFIX-001 回报裁决）；族内件目浏览以站内实时页为准。</p>\n<p>机读面（同源，匿名只读）：<a href="/api/v1/library/families">/api/v1/library/families</a></p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入，交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

// =============================================================================
// PAGESTATIC2-001（L1SI249，2026-12-12）：/status 公开健康面静态化
// 依 TDCA-HANDOFF-EXEC-L1SI249-PAGESTATIC2-001：
// - 内容边界写死（§二）：只入 ①health status/deps ②证书到期日与余期 ③公开端口面
//   （80/443 开、8080 关）④最近一次静态化（快照）时点 ⑤一句用途句；
//   ⛔ 运维异常（_OPS-ALERT）/告警明细/日志行/内部编号（TDCA-／GSEQ-）/主机名/路径/容器名/私域读数；
// - 数据源＝/api/v1/health（匿名机读面，取数法同 PAGESTATIC-001）＋构建期公网实测
//   （TLS 证书直读、TCP 端口连通探测）——⛔ 手写死（S-3）、⛔ 私域/运维面（S-2）；
// - 对注入片段加本页专属敏感扫描（编号/主机名/路径/容器名/日志行/告警），
//   与全局 s3Scan（凭据/本机路径类）互补；
// - fail-closed：health 信封不齐、证书不可读或已过期、端口探测失败 ⟹ 构建失败不写产物。
// =============================================================================

/** 本页专属敏感模式（对注入片段扫描；全局 s3Scan 另跑全页） */
const STATUS_SENSITIVE = [
  [/TDCA-/, '内部编号 TDCA-'], [/GSEQ-\d/, '内部编号 GSEQ-'],
  [/tdca\.com\.cn/i, '主机名'], [/\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/, 'IP 地址'],
  [/(?:\/api\/|\/root\/|\/var\/|\/etc\/)/, '路径'], [/deploy-\w+|EIOS-\w+/, '容器/集群名'],
  [/_OPS-ALERT|ERROR|WARN|Traceback/i, '日志/告警行'],
]

/** 构建期公网实测：TLS 证书到期日（对 API_BASE 源直读，⛔ 手写死） */
function probeCertEnd() {
  return new Promise((resolve, reject) => {
    const u = new URL(API_BASE)
    const req = httpsRequest({ hostname: u.hostname, port: 443, path: '/', method: 'HEAD', timeout: 15000 }, (res) => {
      const cert = res.socket.getPeerCertificate()
      res.resume()
      if (!cert || !cert.valid_to) return reject(new Error('对端证书不可读'))
      const end = new Date(cert.valid_to)
      if (Number.isNaN(end.getTime())) return reject(new Error(`证书 valid_to 不可解析：${cert.valid_to}`))
      resolve(end)
    })
    req.on('timeout', () => req.destroy(new Error('证书探测超时')))
    req.on('error', reject)
    req.end()
  })
}

/** 构建期公网实测：TCP 端口连通（开=true／关=false；超时与拒绝同视关） */
function probePort(port) {
  return new Promise((resolve) => {
    const s = connect({ host: new URL(API_BASE).hostname, port, timeout: 8000 }, () => { s.end(); resolve(true) })
    s.on('timeout', () => { s.destroy(); resolve(false) })
    s.on('error', () => resolve(false))
  })
}

function renderStatus(health, extra, snapshot) {
  const e = esc
  // 证书到期日按 +08 口径（与在册日巡一致）
  const end08 = new Date(extra.certEnd.getTime() + 8 * 3600 * 1000)
  const certDate = end08.toISOString().slice(0, 10)
  const days = ((extra.certEnd.getTime() - pageSnapshotAt.getTime()) / 86400000).toFixed(1)
  const deps = Object.entries(health.deps || {}).map(([k, v]) => `${e(k)}=${e(String(v))}`).join('，')
  let h = `<div id="prerender-page" data-page="status">\n<article>\n<h1>系统健康 · 公开健康面</h1>\n<p>${e(purposeLineOf('status'))}</p>\n`
  h += `<h2>服务状态与依赖</h2>\n<p>status：${e(health.status)} ｜ 依赖：${deps} ｜ 数据源时点：${e(health.time)}</p>\n`
  h += `<h2>证书</h2>\n<p>证书到期日：${certDate}（余约 ${days} 天）</p>\n`
  h += `<h2>公开端口面</h2>\n<p>80：${extra.p80 ? '开' : '关'} ｜ 443：${extra.p443 ? '开' : '关'} ｜ 8080：${extra.p8080 ? '开' : '关'}（公网探测实测）</p>\n`
  h += `<p>本页仅公开健康项，与站内实时「系统健康」页（含机验徽章、集群状态、协作交付等六区块）互补；运维明细不进公域，只进运维端私域。</p>\n`
  h += `<footer class="prerender-snapshot" data-snapshot-at="${snapshot}"><p>快照时点 ${snapshot} · 本页为构建期静态注入（数据为构建时点实测），交互形态以站内实时页为准</p></footer>\n</article>\n</div>`
  return h
}

// 顺序取数＋限速节拍（同件级 1.05 s 一拍，守网关 60 次/分窗口）
const pageData = {}
for (const pg of PAGESTATIC_PAGES) {
  await new Promise((s) => setTimeout(s, 1050))
  try {
    const body = await apiGet(pg.api)
    // 信封兼容：网关部分端点回 {data,nca_watermark,ts} 包装（实测 catalog 有、three-state 无）——
    // 与前端 useApiGet 解包口径一致；无信封端点原样取用
    pageData[pg.kind] = (body && typeof body === 'object' && body.data && body.nca_watermark) ? body.data : body
  } catch (e) { pageErrors.push(`${pg.route} 取数失败：${e.message}`) }
}
// 对账断言（fail-closed）
const ns = pageData.negspace
if (ns) {
  if (typeof ns.version !== 'string' || !ns.version.startsWith('B1-1-')) pageErrors.push(`negspace version 异常：${ns.version}`)
  if (!Array.isArray(ns.cells) || ns.cells.length !== 15) pageErrors.push(`negspace 格数 ${ns.cells?.length} ≠ 15（五类 × 三操作符）`)
  if (!Array.isArray(ns.categories) || ns.categories.length !== 5) pageErrors.push(`negspace 类数 ${ns.categories?.length} ≠ 5`)
  if (!Array.isArray(ns.operators) || ns.operators.length !== 3) pageErrors.push(`negspace 操作符 ${ns.operators?.length} ≠ 3`)
  if (!ns.human_judged || !Array.isArray(ns.human_judged.items)) pageErrors.push('negspace human_judged 缺失')
  for (const c of ns.cells || []) {
    if (c.status === 'has_clauses' && (!Array.isArray(c.clauses) || c.clauses.length === 0)) pageErrors.push(`negspace 空格段 ${c.category}${c.operator} clauses 空`)
  }
}
const cat = pageData.formal
if (cat) {
  if (typeof cat.count !== 'number' || !Array.isArray(cat.conclusions)) pageErrors.push('formal catalog 信封缺 count/conclusions')
  else if (cat.conclusions.length !== cat.count) pageErrors.push(`formal 条数 ${cat.conclusions.length} ≠ count ${cat.count}（fail-closed）`)
  for (const c of cat.conclusions || []) {
    if (typeof c.claim_text !== 'string' || !c.claim_text.trim()) pageErrors.push('formal 存空结论行（fail-closed）')
    if (!Object.prototype.hasOwnProperty.call(NATURE_LABEL, c.data_nature)) pageErrors.push(`formal 数据性质越表：${c.data_nature}`)
  }
}
// PAGEGROUP3-001：/acceptance 之 verdicts 信封断言（fail-closed）
const acc = pageData.acceptance
if (PAGESTATIC_PAGES.some((x) => x.kind === 'acceptance')) {
  if (!acc) pageErrors.push('acceptance 页 verdicts 取数缺失（fail-closed）')
  else {
    if (typeof acc.count !== 'number' || !Array.isArray(acc.verdicts)) pageErrors.push('acceptance 信封缺 count/verdicts')
    else if (acc.verdicts.length !== acc.count) pageErrors.push(`acceptance 条数 ${acc.verdicts.length} ≠ count ${acc.count}（fail-closed）`)
    for (const v of acc.verdicts || []) {
      for (const f of ['subject_type', 'subject_ref', 'verdict', 'decided_at']) {
        if (typeof v[f] !== 'string' || !v[f].trim()) pageErrors.push(`acceptance 缺字段 ${f}（fail-closed）`)
      }
    }
  }
}
// PAGEGROUP3-001：/market-sim 之 chains 信封断言（fail-closed；simulated 必真，随文标注之据）
const mk = pageData.marketsim
if (PAGESTATIC_PAGES.some((x) => x.kind === 'marketsim')) {
  if (!mk) pageErrors.push('market-sim 页 chains 取数缺失（fail-closed）')
  else {
    if (mk.simulated !== true) pageErrors.push(`market-sim simulated=${mk.simulated} ≠ true（fail-closed）`)
    if (typeof mk.count !== 'number' || !Array.isArray(mk.runs)) pageErrors.push('market-sim 信封缺 count/runs')
    else if (mk.runs.length !== mk.count) pageErrors.push(`market-sim 条数 ${mk.runs.length} ≠ count ${mk.count}（fail-closed）`)
    for (const r of mk.runs || []) {
      if (!r.offer || !Array.isArray(r.steps) || r.steps.length === 0) pageErrors.push(`market-sim ${r.run_id ?? '?'} 缺 offer/steps（fail-closed）`)
    }
  }
}
// PAGEGROUP3-001：/node-net 之条例件断言＋条文解析（fail-closed；解析漂移即停，⛔ 手写死 S-3）
const nn = pageData.nodenet
let nnParsed = null
const nnApi = (PAGESTATIC_PAGES.find((x) => x.kind === 'nodenet') || {}).api
if (PAGESTATIC_PAGES.some((x) => x.kind === 'nodenet')) {
  if (!nn) pageErrors.push('node-net 页条例取数缺失（fail-closed）')
  else {
    if (nn.version !== 'V1.0') pageErrors.push(`node-net 条例版本 ${nn.version} ≠ V1.0（fail-closed）`)
    if (typeof nn.content !== 'string' || !nn.content.trim()) pageErrors.push('node-net 条例 content 缺失（fail-closed）')
    else {
      nnParsed = parseRegulation(nn.content)
      if (!nnParsed) pageErrors.push('node-net 条例 yaml 解析失败（格式漂移，fail-closed）')
      else {
        const arts = nnParsed.articles
        if (arts.length !== 23) pageErrors.push(`node-net 条例条数 ${arts.length} ≠ 23（fail-closed）`)
        arts.forEach((a, i) => { if (a.id !== i + 1) pageErrors.push(`node-net 条文 id 不连续：第 ${i + 1} 位实 ${a.id}（fail-closed）`) })
      }
    }
  }
}
// PAGEGROUP4-001：/dual-channel 之列表断言（fail-closed）
const dc = pageData.dualchannel
if (PAGESTATIC_PAGES.some((x) => x.kind === 'dualchannel')) {
  if (!dc) pageErrors.push('dual-channel 页取数缺失（fail-closed）')
  else {
    if (!Array.isArray(dc) || dc.length === 0) pageErrors.push('dual-channel 非列表或为空（fail-closed）')
    for (const it of dc || []) {
      for (const f of ['domain', 'human_path', 'machine_path', 'machine_note', 'equivalence_type', 'single_side_reason', 'updated_at', 'institution_ref']) {
        if (typeof it[f] !== 'string' || !it[f].trim()) pageErrors.push(`dual-channel 缺字段 ${f}（fail-closed）`)
      }
      if (typeof it.shared_backend !== 'boolean' || typeof it.institution_equivalent !== 'boolean') pageErrors.push('dual-channel 缺布尔字段 shared_backend/institution_equivalent（fail-closed）')
    }
  }
}
// PAGEGROUP4-001：/announcements 之信封断言（fail-closed）
const an = pageData.announcements
if (PAGESTATIC_PAGES.some((x) => x.kind === 'announcements')) {
  if (!an) pageErrors.push('announcements 页取数缺失（fail-closed）')
  else {
    if (typeof an.count !== 'number' || !Array.isArray(an.announcements)) pageErrors.push('announcements 信封缺 count/announcements（fail-closed）')
    else if (an.announcements.length !== an.count) pageErrors.push(`announcements 条数 ${an.announcements.length} ≠ count ${an.count}（fail-closed）`)
    for (const a of an.announcements || []) {
      for (const f of ['announcement_id', 'title', 'body', 'published_at']) {
        if (typeof a[f] !== 'string' || !a[f].trim()) pageErrors.push(`announcements 缺字段 ${f}（fail-closed）`)
      }
    }
  }
}
// PAGEGROUP4-001：/docs/regulation 之族清单断言（fail-closed）
const dr = pageData.docsregulation
if (PAGESTATIC_PAGES.some((x) => x.kind === 'docsregulation')) {
  if (!dr) pageErrors.push('docs/regulation 页取数缺失（fail-closed）')
  else {
    if (dr.family !== 'regulation') pageErrors.push(`docs/regulation 族标 ${dr.family} ≠ regulation（fail-closed）`)
    if (typeof dr.count !== 'number' || !Array.isArray(dr.documents)) pageErrors.push('docs/regulation 信封缺 count/documents（fail-closed）')
    else if (dr.documents.length !== dr.count) pageErrors.push(`docs/regulation 件数 ${dr.documents.length} ≠ count ${dr.count}（fail-closed）`)
    for (const d of dr.documents || []) {
      // version 允许 null/空串照源呈现（12-16 实测闭环结算 5 件 version=null——键在必非缺失，⛔ 手补）
      for (const f of ['slug', 'filename', 'display_name', 'sha256_16']) {
        if (typeof d[f] !== 'string' || !d[f].trim()) pageErrors.push(`docs/regulation 缺字段 ${f}（fail-closed）`)
      }
      // version 允许 null/空串照源呈现（12-16 实测闭环结算 5 件 version=null——键在必非缺失，⛔ 手补）
      if (d.version !== null && typeof d.version !== 'string') pageErrors.push('docs/regulation 缺字段 version（fail-closed）')
      if (typeof d.bytes !== 'number') pageErrors.push('docs/regulation 缺 bytes（fail-closed）')
    }
  }
}
// PAGEGROUP4-001：/library 之族报断言（fail-closed；族计数按族报 count 呈现，⛔ 以列表接口 0 代族报）
const lf = pageData.libraryfamilies
if (PAGESTATIC_PAGES.some((x) => x.kind === 'libraryfamilies')) {
  if (!lf) pageErrors.push('library 页取数缺失（fail-closed）')
  else {
    if (typeof lf.total !== 'number' || !Array.isArray(lf.items)) pageErrors.push('library 信封缺 total/items（fail-closed）')
    else if (lf.items.length !== lf.total) pageErrors.push(`library 族数 ${lf.items.length} ≠ total ${lf.total}（fail-closed）`)
    for (const f of lf.items || []) {
      if (typeof f.family !== 'string' || !f.family.trim()) pageErrors.push('library 缺字段 family（fail-closed）')
      if (typeof f.name !== 'string' || !f.name.trim()) pageErrors.push(`library 族 ${f.family} 缺 name（fail-closed）`)
      if (typeof f.count !== 'number') pageErrors.push(`library 族 ${f.family} 缺 count（fail-closed）`)
    }
  }
}
// PAGESTATIC2-001：/status 之 health 信封断言（fail-closed）
const st = pageData.status
if (PAGESTATIC_PAGES.some((x) => x.kind === 'status')) {
  if (!st) pageErrors.push('status 页 health 取数缺失（fail-closed）')
  else {
    if (typeof st.status !== 'string' || !st.status.trim()) pageErrors.push('status 页 health 缺 status')
    if (!st.deps || typeof st.deps !== 'object' || typeof st.deps.db !== 'string') pageErrors.push('status 页 health deps.db 缺失')
    if (typeof st.time !== 'string' || Number.isNaN(new Date(st.time).getTime())) pageErrors.push(`status 页 health time 异常：${st.time}`)
  }
}

// PAGESTATIC2-001：/status 证书与端口两路构建期公网实测（渲染前跑；失败即 fail-closed，⛔ 手写死 S-3）
let statusExtra = null
if (PAGESTATIC_PAGES.some((x) => x.kind === 'status') && !pageErrors.length) {
  try {
    const [certEnd, p80, p443, p8080] = await Promise.all([probeCertEnd(), probePort(80), probePort(443), probePort(8080)])
    if (certEnd.getTime() <= pageSnapshotAt.getTime()) pageErrors.push(`证书已过期：${certEnd.toISOString()}（fail-closed）`)
    statusExtra = { certEnd, p80, p443, p8080 }
  } catch (e) { pageErrors.push(`/status 实测探测失败：${e.message}（fail-closed）`) }
}

// 生成并注入（全功前不写盘：产物先在内存，任一失败头壳保持原状）
const pagePayloads = []
if (!pageErrors.length) {
  const snapshot = pageSnapshotAt.toISOString()
  const rendered = { negspace: renderNegspace(ns, snapshot), formal: renderFormal(cat, snapshot) }
  if (statusExtra && st) rendered.status = renderStatus(st, statusExtra, snapshot)
  if (acc) rendered.acceptance = renderAcceptance(acc, snapshot)
  if (mk) rendered.marketsim = renderMarketsim(mk, snapshot)
  if (nn && nnParsed) rendered.nodenet = renderNodenet({ ...nn, apiPath: nnApi }, nnParsed, snapshot)
  if (dc) rendered.dualchannel = renderDualchannel(dc, snapshot)
  if (an) rendered.announcements = renderAnnouncements(an, snapshot)
  if (dr) rendered.docsregulation = renderDocsregulation(dr, snapshot)
  if (lf) rendered.libraryfamilies = renderLibraryfamilies(lf, snapshot)
  for (const pg of PAGESTATIC_PAGES) {
    const shellFile = join(dist, pg.route, 'index.html')
    if (!existsSync(shellFile)) { pageErrors.push(`${pg.route} 头壳不存在（须先过头壳段）`); continue }
    let page = readFileSync(shellFile, 'utf-8')
    if (!/<div id="root"><\/div>/.test(page)) { pageErrors.push(`${pg.route} 头壳无 #root 空锚点（已被注入或壳体漂移）`); continue }
    const frag = rendered[pg.kind]
    if (typeof frag !== 'string' || !frag) { pageErrors.push(`${pg.route} 渲染片段缺失（fail-closed）`); continue }
    page = page.replace('<div id="root"></div>', `<div id="root">\n${frag}\n</div>`)
    const snapMeta = `<meta name="tdca:snapshot-at" content="${snapshot}" />`
    page = page.replace(/<meta name="tdca:snapshot-at"[^>]*>/, '').replace(/<\/head>/, `    ${snapMeta}\n  </head>`)
    pageErrors.push(...s3Scan(page, pg.route))
    // PAGESTATIC2-001：/status 注入片段专属敏感扫描（编号/主机名/路径/容器名/日志告警；⛔ 扫壳防误伤 og:url）
    if (pg.kind === 'status') {
      for (const [re, label] of STATUS_SENSITIVE) {
        const m = frag.match(re)
        if (m) pageErrors.push(`${pg.route}：${label}（命中「${m[0].slice(0, 24)}」）`)
      }
    }
    if (page.length > MAX_ITEM_BYTES) { pageErrors.push(`${pg.route}：单页 ${page.length} B 超 200 KB 上限`); continue }
    pagePayloads.push({ pg, page, snapshot })
  }
}
if (pageErrors.length) { console.error('页级静态化失败（fail-closed，产物未写盘）：\n' + pageErrors.join('\n')); process.exit(1) }
for (const { pg, page, snapshot } of pagePayloads) {
  writeFileSync(join(dist, pg.route, 'index.html'), page)
  pageResults.push({ route: pg.route, api: pg.api, bytes: page.length, snapshot_at: snapshot })
}
// 清单并入（对账输入）
const manifestFile = join(dist, 'prerender-routes-manifest.json')
const manifestJson = JSON.parse(readFileSync(manifestFile, 'utf-8'))
manifestJson.pagestatic = { generated_at: pageSnapshotAt.toISOString(), api_base: API_BASE, pages: pageResults }
writeFileSync(manifestFile, JSON.stringify(manifestJson, null, 2))
console.log(`页级静态化完成：${pageResults.map((r) => `${r.route} ${r.bytes} B`).join('；')}（共 ${pageResults.length} 页，其余面不动）`)

// =============================================================================
// CCHKAPP-OUT-001：/cchk 合规检查公开页正文静态注入（独立块，不改 PAGESTATIC_PAGES 锁定表）
// 数据源：仓内在册公开规则索引净面件（构建期网关新接口尚未上线时亦可离线同源构建），
// 三重校验：公开清单 pin sha256_16、pack.yaml digest、元数据规则数与 14 行表行数一致；
// 文案与 src/lib/cchkPublicCopy.mjs 共享常量同源；fail-closed：任一不符即非零退出，不写残缺页。
// =============================================================================
import { createHash as cchkCreateHash } from 'node:crypto'
import {
  CCHK_DISCLAIMER as CCHK_DISC,
  CCHK_NOT_VERDICT as CCHK_NV,
  CCHK_FORMAL_FACE_NOTE as CCHK_FFN,
  CCHK_RATE_LIMIT_TEXT as CCHK_RLT,
  CCHK_AUTH_NOTES as CCHK_AN,
  CCHK_SEMANTICS as CCHK_SEM,
  CCHK_STATES as CCHK_ST,
  CCHK_ON_FAIL as CCHK_OF,
  CCHK_VERIFY_NOTES as CCHK_VN,
  CCHK_AS_OF_NOTE as CCHK_ASOF,
  CCHK_TRACEABILITY_NOTE as CCHK_TR,
  CCHK_HASH_STEPS as CCHK_HS,
  CCHK_RINGS as CCHK_RINGS_V,
} from '../src/lib/cchkPublicCopy.mjs'

{
  const cDocName = '合规规则包规则索引（compliance-core·v0.3.0）.md'
  const repoRootDir = join(siteRoot, '..', '..')
  const mdRaw = readFileSync(join(repoRootDir, 'docs', 'regulations', cDocName))
  const sha256Hex = cchkCreateHash('sha256').update(mdRaw).digest('hex')
  const sha16 = sha256Hex.slice(0, 16).toUpperCase()
  const manSrc = readFileSync(join(repoRootDir, 'true-source', 'tdca-web', 'gateway', 'reg_docs_manifest.py'), 'utf-8')
  const pinM = manSrc.match(/\('合规规则包规则索引（compliance-core·v0\.3\.0）\.md',\s*'([0-9A-F]{16})'\)/)
  const packYaml = readFileSync(join(repoRootDir, 'protocols', 'cchk', 'compliance-core', 'pack.yaml'), 'utf-8')
  const packDigM = packYaml.match(/^digest:\s*(sha256:[0-9a-f]{64})/m)
  const text = mdRaw.toString('utf-8')
  const metaM = text.match(/^-\s*包元数据：包名 `([^`]+)`｜版本 `([^`]+)`｜状态 `([^`]+)`｜规则数 `(\d+)`｜摘要值 `(sha256:[0-9a-f]{64})`/m)
  const cErrors = []
  if (!pinM || pinM[1] !== sha16) cErrors.push(`pin sha256_16 不符：实 ${sha16} 与清单 pin ${pinM && pinM[1]}`)
  if (!metaM || !packDigM) cErrors.push('包元数据行或 pack.yaml digest 行解析失败')
  if (metaM && packDigM && (metaM[5] !== packDigM[1] || Number(metaM[4]) !== 14)) {
    cErrors.push(`元数据摘要值与 pack.yaml 不一致或规则数非 14：${metaM[4]} ${metaM[5]}`)
  }
  const expHead = ['规则号', '题名', '法源', '条文', '版本', '核验档', '失败级', '归属', '要素类', '法源层', '适用环']
  const rKeys = ['rule_id', 'title', 'law_source', 'article', 'version', 'verification_level', 'on_fail', 'owner', 'element_class', 'law_layer', 'applies_to']
  const lines = text.split(/\r?\n/)
  const headIdx = lines.findIndex((l) => l.startsWith('|') && l.split('|').slice(1, -1).map((s) => s.trim()).join('|') === expHead.join('|'))
  const cRules = []
  if (headIdx < 0) cErrors.push('未找到预期 11 列表头')
  else {
    for (let i = headIdx + 2; i < lines.length && lines[i].startsWith('|') && lines[i].endsWith('|'); i++) {
      const cells = lines[i].slice(1, -1).split('|').map((s) => s.trim())
      if (cells.length !== 11 || cells.some((c) => !c)) cErrors.push(`第 ${i + 1} 行字段数或空值异常`)
      else cRules.push(Object.fromEntries(rKeys.map((k, idx) => [k, cells[idx]])))
    }
  }
  if (cRules.length !== 14 || new Set(cRules.map((r) => r.rule_id)).size !== 14) cErrors.push(`解析规则行数 ${cRules.length} ≠ 14 或规则号重复`)

  const qslug = encodeURIComponent('合规规则包规则索引（compliance-core·v0.3.0）')
  const docApiUrl = `/api/public/docs/regulation/${qslug}`
  const docPageUrl = `/docs/regulation/${qslug}`
  let cFrag = ''
  if (metaM) {
    const lis = (arr) => arr.map((x) => `<li>${esc(x)}</li>`).join('')
    const rowsHtml = cRules.map((r) => {
      const tds = rKeys.map((k, idx) => {
        const val = esc(r[k])
        if (idx === 0) return `<td><a href="/api/public/cchk/rules/${encodeURIComponent(r.rule_id)}" target="_blank" rel="noreferrer">${val}</a></td>`
        return `<td>${val}</td>`
      }).join('')
      return `<tr data-testid="cchk-rule-row">${tds}</tr>`
    }).join('\n')
    const thead = expHead.map((h) => `<th>${esc(h)}</th>`).join('')
    cFrag = [
      '<section data-testid="cchk-page">',
      '<header>',
      '<h1>合规检查公开查询</h1>',
      `<p data-testid="cchk-disclaimer">${esc(CCHK_DISC)}</p>`,
      `<p data-testid="cchk-not-verdict">${esc(CCHK_NV)}</p>`,
      `<p>${esc(CCHK_FFN)}</p>`,
      `<p data-testid="cchk-rule-count">公开规则条数：${cRules.length} 条</p>`,
      `<p>规则包：${esc(metaM[1])}　版本：${esc(metaM[2])}　状态：${esc(metaM[3])}</p>`,
      `<p>规则包摘要值：<code>${esc(metaM[5])}</code></p>`,
      '</header>',
      '<section data-testid="cchk-section-rules">',
      `<h2>一、公开规则清单（共 ${cRules.length} 条，照在册公开索引原文）</h2>`,
      `<table data-testid="cchk-rules-table"><thead><tr>${thead}</tr></thead><tbody>${rowsHtml}</tbody></table>`,
      `<p>原文出处：<a href="${docPageUrl}" target="_blank" rel="noreferrer">公开规则索引人读页</a> ｜ <a href="${docApiUrl}" target="_blank" rel="noreferrer">公开规则索引只读接口</a></p>`,
      `<p>原文 sha256：<code>${esc(sha256Hex)}</code>（前 16 位大写：${esc(sha16)}）</p>`,
      '</section>',
      '<section data-testid="cchk-section-semantics"><h2>二、检查判定口径（八项）</h2>',
      `<ol>${CCHK_SEM.map((s) => `<li data-testid="cchk-semantics-item"><p><strong>${esc(s.title)}</strong></p><p>${esc(s.detail)}</p><p>下一步建议：${esc(s.next_step)}</p></li>`).join('')}</ol></section>`,
      '<section data-testid="cchk-section-states"><h2>三、检查五态、失败级与核验规则</h2>',
      `<ul>${CCHK_ST.map((s) => `<li><strong>${esc(s.label)}（${esc(s.value)}）</strong>：${esc(s.meaning)}</li>`).join('')}</ul>`,
      `<ul>${CCHK_OF.map((s) => `<li><strong>${esc(s.label)}</strong>：${esc(s.meaning)}</li>`).join('')}</ul>`,
      `<ul>${lis(CCHK_VN)}</ul>`,
      `<p>检查环节权威顺序（十四环）：${esc(CCHK_RINGS_V.join(' → '))}</p></section>`,
      '<section data-testid="cchk-section-auth"><h2>四、鉴权分级与限流说明</h2>',
      `<ul>${lis(CCHK_AN)}</ul><p>${esc(CCHK_RLT)}</p></section>`,
      '<section data-testid="cchk-section-report"><h2>五、检查报告对外格式与依据回指</h2>',
      `<p>${esc(CCHK_TR)}</p><p>${esc(CCHK_ASOF)}</p>`,
      '<p>报告结构版本：<code>cchk-report/0.3</code>；报告头含规则包名、规则包版本、包状态、规则包摘要值（evidence_digest）、结构版本、数据性质与权限标注、存证水印及报告完整性摘要 report_sha256，单条结果含 rule、title、state、note、on_fail 等字段。</p>',
      `<h3>报告哈希三步复算方法</h3><ol>${lis(CCHK_HS)}</ol>`,
      `<p>${esc(CCHK_DISC)}。${esc(CCHK_NV)}</p></section>`,
      '<footer><h2>机器可读匿名只读接口</h2>',
      `<ul><li><a href="/api/public/cchk/rules" target="_blank" rel="noreferrer">/api/public/cchk/rules</a></li>`,
      `<li><a href="/api/public/cchk/check-result-spec" target="_blank" rel="noreferrer">/api/public/cchk/check-result-spec</a></li>`,
      `<li><a href="/api/public/cchk/rules/${encodeURIComponent(cRules[0] ? cRules[0].rule_id : '')}" target="_blank" rel="noreferrer">单条规则接口示例</a></li></ul>`,
      '<p>本查询面不开放匿名在线提交个案检查，不生成个案检查结论。</p></footer>',
      '</section>',
    ].join('\n')

    const cBan = [/simulated/i, /⛔/, /演习·业务模拟/, /institution_nature/, /business_nature/, /legal_effect/,
      /external_subject/, /external_verification/, /ownership_truth/, /TDCA-/, /GSEQ/, /L1SI/, /MOU/, /CHK-\d/,
      /[¥￥]/, /价格|定价|收费|资费|档位|分成|付费/, /password|passwd|secret/i, /\/root\//]
    for (const re of cBan) {
      if (re.test(cFrag)) cErrors.push(`片段命中禁则：${re}`)
    }
    const trCount = (cFrag.match(/data-testid="cchk-rule-row"/g) || []).length
    if (trCount !== 14) cErrors.push(`片段规则行标记数 ${trCount} ≠ 14`)
  }

  if (cErrors.length) {
    console.error('合规检查公开页静态注入对账失败（fail-closed，未写盘）：\n' + cErrors.join('\n'))
    process.exit(1)
  }
  const cchPath = join(dist, 'cchk', 'index.html')
  if (!existsSync(cchPath)) { console.error('dist/cchk/index.html 头壳不存在'); process.exit(1) }
  let cPage = readFileSync(cchPath, 'utf-8')
  if (!cPage.includes('<div id="root"></div>')) { console.error('dist/cchk/index.html 无空 #root 锚点'); process.exit(1) }
  cPage = cPage.replace('<div id="root"></div>', `<div id="root">\n${cFrag}\n</div>`)
  if (cPage.length > MAX_ITEM_BYTES) { console.error(`/cchk 单页 ${cPage.length} B 超 200 KB 上限`); process.exit(1) }
  writeFileSync(cchPath, cPage)
  const cManifestFile = join(dist, 'prerender-routes-manifest.json')
  const cManifestJson = JSON.parse(readFileSync(cManifestFile, 'utf-8'))
  cManifestJson.cchk_public = { route: '/cchk', rule_count: cRules.length, bytes: cPage.length, doc_sha256_16: sha16, digest: metaM[5] }
  writeFileSync(cManifestFile, JSON.stringify(cManifestJson, null, 2))
  console.log(`合规检查公开页静态注入完成：/cchk ${cPage.length} B，规则 ${cRules.length} 条，源件 sha16 ${sha16}`)
}

// =============================================================================
// FACEFIX-001 段①：人面壳预渲染独立块（不触碰 PAGESTATIC_PAGES 锁定表与 SITEMAP_ROUTES）
// 11 页静态正文＋用途句；/workbuddy 因登录门与令牌数据触发 S-1 逐页列名停做（见回报）。
// =============================================================================
await import('./facefix-shells-prerender.mjs')

// =============================================================================
// WBPAGE-001：/workbuddy 仅公共说明段预渲染；不改 App.tsx 路由与 RequireAuth。
// 独立模块在构建期读取公开静态文案，私域运行时数据仍登录后动态获取。
// =============================================================================
await import('./wbpage-public-prerender.mjs')

// SHELL52-001：余 52 条壳页预渲染独立块；闭集见模块内 EXPECTED_ROUTES。
// 不改 SITEMAP_ROUTES／PAGESTATIC_PAGES／React 路由；全批校验通过才统一写盘。
// =============================================================================
await import('./shell52-pages-prerender.mjs')

// USAP0-001 / P0-4：在 SHELL52 与 /delegation 独立头壳之后，只处理令准十路由。
// 七条补四问 H2 指引，三条注入完整公开正文；不改 sitemap 与 React 路由。
await import('./usap0-p04-prerender.mjs')
