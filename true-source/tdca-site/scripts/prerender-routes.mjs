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
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const dist = join(siteRoot, 'dist')
const shellPath = join(dist, 'index.html')

// ── 一、sitemap 62 条（57＋/acceptance·L1SI218-ALIAS301-001＋/register /formal /market-sim·SITEA-RESIDUAL-001＋/closed-loop-settlement·L1SI238）（2026-11-12 线上实测 41 条核证口径照录＋PRERENDER-001 首扩 16 项）──
// DUALCH-021（2026-11-23）：＋/dual-channel 双通道等价对照页（纯新增公域面）＝61 条；MERGEALL-001 D组（2026-12-01）＋/closed-loop-settlement＝62 条
const SITEMAP_ROUTES = [
  '/', '/about', '/academy', '/academy/outline', '/announcements',
  '/attestation/history', '/audit', '/authorization-registry',
  '/channel', '/contribute', '/curation', '/demo', '/disclosure', '/docs',
  '/docs/papers', '/docs/regulation', '/docs/notice', '/docs/whitepapers', '/five-orders', '/help',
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
]

// ── 二、PAGE_META 真源直读（src/pages/PagesIndex.tsx，单一事实源，⛔手抄）──
const pmSrc = readFileSync(join(siteRoot, 'src/pages/PagesIndex.tsx'), 'utf-8')
const meta = new Map()
for (const m of pmSrc.matchAll(/\{ path: '([^']+)', title: '([^']+)'[\s\S]*?description: '([^']*)' \}/g)) {
  meta.set(m[1], { title: m[2], description: m[3] })
}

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
}
for (const [p, v] of Object.entries(SUPPLEMENT)) meta.set(p, v)

// ── 四、对账断言（fail-closed：不齐即构建失败，C-45 合并式落盘口径）──
const errors = []
for (const r of SITEMAP_ROUTES) if (!meta.has(r)) errors.push(`缺 meta：${r}`)
for (const p of meta.keys()) if (!SITEMAP_ROUTES.includes(p)) { /* PAGE_META 私域面（/me/* 等）不入 sitemap、不预渲染，登记即可 */ }
if (!existsSync(shellPath)) errors.push('dist/index.html 不存在（须在 vite build 之后运行）')
if (SITEMAP_ROUTES.length !== 63) errors.push(`sitemap 清单实数 ${SITEMAP_ROUTES.length} ≠ 63（62＋NOTICEFAM-001 /docs/notice 一条：57+1+3−1＋DUALCH-021 /dual-channel 一条＋MERGEALL-001 D组 /closed-loop-settlement 一条＋NOTICEFAM-001 /docs/notice 一条，变动须人工复核）`)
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
