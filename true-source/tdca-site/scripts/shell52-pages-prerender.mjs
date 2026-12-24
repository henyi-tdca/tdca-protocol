// =============================================================================
// SHELL52-001：余 52 条壳页构建期预渲染独立模块。
// 边界：只注入本令 52 路；不改路由、sitemap、接口、快照、React 组件与库内正文。
// 普通页：TypeScript AST 机取对应导出组件的公开固定文案，不执行页面、不读会话。
// 文档页：匿名 GET 同源公开件清单／正文，Markdown 白名单净化。
// 全部先构造、扫描、验字节，再统一写盘；任一失败 fail-closed，不出半套。
// =============================================================================
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import ts from 'typescript'
import { unified } from 'unified'
import remarkParse from 'remark-parse'
import remarkRehype from 'remark-rehype'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const dist = join(siteRoot, 'dist')
const API_BASE = (process.env.TDCA_PRERENDER_API_BASE || 'https://tdca.com.cn').replace(/\/+$/, '')
const MAX_ITEM_BYTES = 200 * 1024
const errors = []
const staged = []
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escAttr = (s) => esc(s).replace(/"/g, '&quot;')
const cleanSpace = (s) => String(s ?? '').replace(/\s+/g, ' ').trim()

const EXT_SLUGS = [
  '指导性案例三件裁判要点摘录（48号·输出数据文件格式之可保护性·49号·客观举证不能下之间接证明·279号·特有信息与界面高度近似之推定）',
  '工业和信息化部办公厅关于规范互联网数据中心业务计费管理工作的通知（工信厅信管函〔2026〕459号）',
  'TDCA适用法律文献清单（法律索引件·九组）',
  'TDCA政策全景目录（政策目录件·十二区）',
]

const STATIC_PAGES = [
  { route: '/', file: 'src/pages/Home.tsx', symbol: 'Home' },
  { route: '/about', file: 'src/pages/About.tsx', symbol: 'AboutPage' },
  { route: '/attestation/history', file: 'src/pages/AttestationPage.tsx', symbol: 'AttestationHistoryPage' },
  { route: '/audit', file: 'src/pages/AuditPage.tsx', symbol: 'AuditPage' },
  { route: '/authorization-registry', file: 'src/pages/AuthorizationRegistryPage.tsx', symbol: 'AuthorizationRegistryPage' },
  { route: '/channel', file: 'src/pages/ChannelPortal.tsx', symbol: 'ChannelPortalPage' },
  { route: '/contribute', file: 'src/pages/Contribute.tsx', symbol: 'ContributePage' },
  { route: '/curation', file: 'src/pages/Curation.tsx', symbol: 'CurationPoolPage' },
  { route: '/demo', file: 'src/pages/Demo.tsx', symbol: 'DemoPage' },
  { route: '/disclosure', file: 'src/pages/NodeDisclosure.tsx', symbol: 'NodeDisclosurePage' },
  { route: '/five-orders', file: 'src/pages/FiveOrdersPage.tsx', symbol: 'FiveOrdersPage' },
  { route: '/help', file: 'src/pages/HelpPage.tsx', symbol: 'HelpPage' },
  { route: '/lab', file: 'src/pages/Lab.tsx', symbol: 'LabPage' },
  { route: '/market', file: 'src/pages/MarketPage.tsx', symbol: 'MarketPage' },
  { route: '/nca-guide', file: 'src/pages/NcaGuidePage.tsx', symbol: 'NcaGuidePage' },
  { route: '/nodes', file: 'src/pages/NodeNet.tsx', symbol: 'NodeNetPage' },
  { route: '/notifier', file: 'src/pages/NotifierPage.tsx', symbol: 'NotifierPage' },
  { route: '/official-assets', file: 'src/pages/OfficialAssetsPage.tsx', symbol: 'OfficialAssetsPage' },
  { route: '/ownership', file: 'src/pages/OwnershipPage.tsx', symbol: 'OwnershipPage' },
  { route: '/private', file: 'src/pages/PrivateDomain.tsx', symbol: 'PrivateDomainPage' },
  { route: '/process', file: 'src/pages/ProcessOverview.tsx', symbol: 'ProcessOverviewPage' },
  { route: '/public-face', file: 'src/pages/PublicFace.tsx', symbol: 'PublicFacePage' },
  { route: '/rules', file: 'src/pages/rules/rules.tsx', symbol: 'RulesMapPage' },
  { route: '/closed-loop-settlement', file: 'src/pages/ClosedLoopSettlement.tsx', symbol: 'ClosedLoopSettlementPage' },
  { route: '/start', file: 'src/pages/start/start.tsx', symbol: 'StartPageBody' },
  { route: '/start/three-questions', file: 'src/pages/ThreeQuestionsPage.tsx', symbol: 'ThreeQuestionsPage' },
  { route: '/tax', file: 'src/pages/TaxPage.tsx', symbol: 'TaxPage' },
  { route: '/verify', file: 'src/pages/VerifyPage.tsx', symbol: 'VerifyPage' },
  ...['portal', 'agents', 'registry', 'market', 'tools'].map((channel) => ({
    route: `/channel/${channel}`, file: 'src/pages/ChannelHome.tsx', symbol: 'ChannelHome', channel,
  })),
  { route: '/agents', file: 'src/pages/AgentsCluster.tsx', symbol: 'AgentsPage' },
  { route: '/agent-shelf', file: 'src/pages/AgentShelfPage.tsx', symbol: 'AgentShelfPage' },
  { route: '/toolshelf', file: 'src/pages/ToolshelfPage.tsx', symbol: 'ToolshelfPage' },
  { route: '/attestation', file: 'src/pages/AttestationPage.tsx', symbol: 'AttestationOverviewPage' },
  { route: '/attestation/meta', file: 'src/pages/AttestationPage.tsx', symbol: 'AttestationMetaPage' },
  { route: '/attestation/dynamic', file: 'src/pages/AttestationPage.tsx', symbol: 'AttestationDynamicPage' },
  { route: '/anchors', file: 'src/pages/AnchorsPage.tsx', symbol: 'AnchorsPage' },
  { route: '/ownership-registry', file: 'src/pages/OwnershipRegistryPage.tsx', symbol: 'OwnershipRegistryPage' },
  { route: '/overview', file: 'src/pages/Overview.tsx', symbol: 'OverviewPage' },
  { route: '/cluster', file: 'src/pages/ClusterPage.tsx', symbol: 'ClusterPage' },
]

const EXPECTED_ROUTES = [
  ...STATIC_PAGES.slice(0, 11).map((p) => p.route), '/docs', '/docs/ext-rules',
  ...EXT_SLUGS.map((slug) => `/docs/ext-rules/${slug}`),
  ...STATIC_PAGES.slice(11).map((p) => p.route),
  '/docs/help', '/docs/cop-library', '/docs/ops-guides',
]
if (EXPECTED_ROUTES.length !== 52 || new Set(EXPECTED_ROUTES).size !== 52) {
  console.error(`SHELL52 清单自审失败：${EXPECTED_ROUTES.length} 条／去重 ${new Set(EXPECTED_ROUTES).size} 条`)
  process.exit(1)
}

// 与既有预渲染同一真源：仅作 PageShell 缺项时的题名／用途回退，不新增内容义。
const pmSrc = readFileSync(join(siteRoot, 'src/pages/PagesIndex.tsx'), 'utf-8')
const pageMeta = new Map()
for (const m of pmSrc.matchAll(/\{ path: '([^']+)', title: '([^']+)'[\s\S]*?description: '([^']*)' \}/g)) {
  pageMeta.set(m[1], { title: m[2], description: m[3] })
}

const TEXT_PROPS = new Set(['title', 'desc', 'description', 'label', 'name', 'step', 'text', 'summary', 'tagline', 'heading', 'question', 'answer', 'detail', 'what', 'act', 'outcome', 'surface'])
const DROP_TEXT = [
  /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/i,
  /(?:^|\s)\/api\//i, /Bearer\s/i, /-----BEGIN/i, /[A-Za-z]:[\\/]/, /\/root\//,
  /TDCA-(?:HANDOFF|EXEC|WITNESS|RULING)-/, /GSEQ-\d/, /L1-SI-\d/,
  /\bAGENT-\d/i, /NCA-SBX-\d/i, /\b(?:OR|WF|EX|NCA)-[A-Z0-9-]{6,}\b/, /tdca-cloud-deploy/i,
]
function usableText(value) {
  const s = cleanSpace(value)
  return s.length >= 2 && !DROP_TEXT.some((re) => re.test(s)) ? s : ''
}
function propName(node) {
  if (!node) return ''
  if (ts.isIdentifier(node) || ts.isStringLiteral(node) || ts.isNumericLiteral(node)) return node.text
  return ''
}
function staticString(node) {
  if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) return usableText(node.text)
  return ''
}
function findFunction(source, symbol) {
  let found = null
  const visit = (node) => {
    if (found) return
    if (ts.isFunctionDeclaration(node) && node.name?.text === symbol && node.body) { found = node; return }
    if (ts.isVariableDeclaration(node) && ts.isIdentifier(node.name) && node.name.text === symbol && node.initializer &&
        (ts.isArrowFunction(node.initializer) || ts.isFunctionExpression(node.initializer))) { found = node.initializer; return }
    ts.forEachChild(node, visit)
  }
  visit(source)
  return found
}
function findTopLevelObject(source, symbol) {
  for (const st of source.statements) {
    if (!ts.isVariableStatement(st)) continue
    for (const d of st.declarationList.declarations) {
      if (ts.isIdentifier(d.name) && d.name.text === symbol && d.initializer &&
          (ts.isObjectLiteralExpression(d.initializer) || ts.isArrayLiteralExpression(d.initializer))) return d.initializer
    }
  }
  return null
}
function firstJsxText(scope, tag) {
  let result = ''
  // 仅取标签内静态 JSXText，避免动态 JSXExpression 值混入。
  const find = (node) => {
    if (result) return
    if (ts.isJsxElement(node) && node.openingElement.tagName.getText() === tag) {
      const parts = []
      const collect = (children) => {
        for (const child of children) {
          if (ts.isJsxText(child)) parts.push(child.getText())
          else if (ts.isJsxElement(child)) collect(child.children)
        }
      }
      collect(node.children)
      result = usableText(parts.join(' '))
      return
    }
    ts.forEachChild(node, find)
  }
  find(scope)
  return result
}
function collectReferencedConstants(source, scope) {
  const identifiers = new Set()
  const visit = (node) => { if (ts.isIdentifier(node)) identifiers.add(node.text); ts.forEachChild(node, visit) }
  visit(scope)
  const roots = []
  for (const st of source.statements) {
    if (!ts.isVariableStatement(st)) continue
    for (const d of st.declarationList.declarations) {
      if (ts.isIdentifier(d.name) && identifiers.has(d.name.text) && d.initializer) roots.push(d.initializer)
    }
  }
  return roots
}
function extractStaticTexts(roots) {
  const values = []
  const pageShell = { title: '', description: '', permission: '' }
  const add = (s) => { const v = usableText(s); if (v) values.push(v) }
  const visit = (node) => {
    if (ts.isJsxText(node)) add(node.getText())
    if (ts.isJsxAttribute(node) && node.initializer && ts.isStringLiteral(node.initializer)) {
      const name = node.name.text
      if (TEXT_PROPS.has(name)) add(node.initializer.text)
      if (node.parent.parent.tagName?.getText() === 'PageShell' && ['title', 'description', 'permission'].includes(name)) {
        pageShell[name] = usableText(node.initializer.text)
      }
    }
    if (ts.isPropertyAssignment(node) && TEXT_PROPS.has(propName(node.name))) add(staticString(node.initializer))
    if (ts.isPropertyAssignment(node) && ['rings', 'rules'].includes(propName(node.name)) && ts.isArrayLiteralExpression(node.initializer)) {
      for (const el of node.initializer.elements) add(staticString(el))
    }
    ts.forEachChild(node, visit)
  }
  roots.forEach(visit)
  return { values: [...new Set(values)], pageShell }
}

const ALLOWED_TAGS = new Set(['p','br','h1','h2','h3','h4','h5','h6','ul','ol','li','blockquote','pre','code','em','strong','del','a','table','thead','tbody','tr','th','td','hr'])
const SAFE_URL = /^(https?:\/\/|\/|#)/i
function cleanNode(node) {
  if (!node) return null
  if (node.type === 'text') return node
  if (node.type !== 'element') return { type: 'fragment', children: (node.children || []).map(cleanNode).filter(Boolean) }
  if (!ALLOWED_TAGS.has(node.tagName)) {
    const kids = (node.children || []).map(cleanNode).filter(Boolean)
    return kids.length === 1 ? kids[0] : { type: 'fragment', children: kids }
  }
  const props = {}
  for (const [k, v] of Object.entries(node.properties || {})) {
    if (k.startsWith('on') || k === 'style' || k === 'className' || k === 'class') continue
    if (k === 'href') {
      const s = String(v ?? '')
      if (!SAFE_URL.test(s) || /^(javascript|data|vbscript):/i.test(s)) continue
      props[k] = s
    } else if ((node.tagName === 'th' || node.tagName === 'td') && (k === 'colspan' || k === 'rowspan') && /^\d{1,3}$/.test(String(v))) {
      props[k] = String(v)
    }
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
function serialize(nodes) {
  let html = ''
  for (const n of nodes) {
    if (n.type === 'text') { html += esc(n.value); continue }
    if (n.type !== 'element') continue
    const attrs = Object.entries(n.properties || {}).map(([k, v]) => ` ${k}="${escAttr(String(v))}"`).join('')
    if (n.tagName === 'br' || n.tagName === 'hr') { html += `<${n.tagName}${attrs} />`; continue }
    html += `<${n.tagName}${attrs}>${serialize(n.children || [])}</${n.tagName}>`
  }
  return html
}
function markdownToSafeHtml(md) {
  const processor = unified().use(remarkParse).use(remarkRehype)
  const tree = processor.runSync(processor.parse(md || ''))
  return serialize(flattenCleaned({ type: 'fragment', children: (tree.children || []).map(cleanNode).filter(Boolean) }))
}

async function apiGet(path) {
  let lastErr
  for (let attempt = 0; attempt < 4; attempt++) {
    await sleep(1050)
    const ac = new AbortController()
    const timer = setTimeout(() => ac.abort(), 30000)
    try {
      const r = await fetch(API_BASE + path, { signal: ac.signal, headers: { 'User-Agent': 'tdca-prerender/2' }, redirect: 'follow' })
      if (r.status === 429) { lastErr = new Error('HTTP 429 限流'); await sleep(65000); continue }
      if (!r.ok) throw new Error(`HTTP ${r.status} ${path}`)
      return await r.json()
    } catch (e) { lastErr = e } finally { clearTimeout(timer) }
    await sleep(1500)
  }
  throw new Error(`匿名公开取数失败（4 轮）${path}：${lastErr}`)
}

function headerOf(title, purpose) {
  return `<div id="shell52-static-page" data-shell52="001">\n<article>\n<h1>${esc(title)}</h1>\n<p class="shell52-purpose"><strong>用途：</strong>${esc(purpose)}</p>\n`
}
const FOOTER = '<footer><p>本页为构建期静态注入，仅列公开固定说明或匿名公开件；输入、提交、登录后数据与实时状态以站内实时页为准，本静态正文不收集信息。</p></footer>\n</article>\n</div>'

function buildStatic(def) {
  const full = join(siteRoot, def.file)
  if (!existsSync(full)) throw new Error(`组件真源不存在：${def.file}`)
  const source = ts.createSourceFile(full, readFileSync(full, 'utf-8'), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX)
  const scope = findFunction(source, def.symbol)
  if (!scope) throw new Error(`未找到导出组件 ${def.symbol}`)
  let roots = [scope, ...collectReferencedConstants(source, scope)]
  let channelEntries = []
  if (def.channel) {
    const channels = findTopLevelObject(source, 'CHANNELS')
    const selected = channels?.properties.find((p) => ts.isPropertyAssignment(p) && propName(p.name) === def.channel)
    if (!selected || !ts.isPropertyAssignment(selected)) throw new Error(`CHANNELS.${def.channel} 未找到`)
    roots = [selected.initializer, scope]
    const entries = selected.initializer.properties.find((p) => ts.isPropertyAssignment(p) && propName(p.name) === 'entries')
    if (entries && ts.isPropertyAssignment(entries) && ts.isArrayLiteralExpression(entries.initializer)) {
      for (const item of entries.initializer.elements) {
        if (!ts.isObjectLiteralExpression(item)) continue
        const fields = Object.fromEntries(item.properties.map((p) => [propName(p.name), ts.isPropertyAssignment(p) ? staticString(p.initializer) : '']))
        if (fields.to?.startsWith('/') && fields.label) channelEntries.push(fields)
      }
    }
  }
  const { values, pageShell } = extractStaticTexts(roots)
  const fallback = pageMeta.get(def.route) || {}
  const title = pageShell.title || (def.channel ? values.find((v) => TEXT_PROPS.has('title') && v) : '') || fallback.title || firstJsxText(scope, 'h1')
  const purpose = pageShell.description || (def.channel ? values.find((v) => v.includes('：') && v.endsWith('。')) : '') || fallback.description || firstJsxText(scope, 'p')
  if (!title || !purpose) throw new Error(`题名或用途句机取失败：title=${title || '空'} purpose=${purpose || '空'}`)
  const snippets = values.filter((v) => v !== title && v !== purpose && v !== pageShell.permission)
  let h = headerOf(title, purpose)
  h += '<p>静态说明来源：本页对应组件的公开固定文案；运行时接口数据、用户输入与登录后记录不在本段复制。</p>\n'
  if (pageShell.permission) h += `<p><strong>页面标注权限：</strong>${esc(pageShell.permission)}</p>\n`
  if (channelEntries.length) {
    h += `<h2>本频道公开入口（共 ${channelEntries.length} 面）</h2>\n<ul>\n`
    for (const e of channelEntries) h += `<li><a href="${escAttr(e.to)}">${esc(e.label)}</a>（${esc(e.to)}）</li>\n`
    h += '</ul>\n'
  }
  h += '<h2>页面公开说明</h2>\n<ul>\n'
  for (const value of snippets) h += `<li>${esc(value)}</li>\n`
  h += `</ul>\n${FOOTER}`
  return { route: def.route, title, purpose, html: h, source: `${def.file}#${def.symbol}${def.channel ? `:${def.channel}` : ''}` }
}

async function buildDocsHome() {
  const def = { route: '/docs', file: 'src/pages/Docs.tsx', symbol: 'DocsHome' }
  const built = buildStatic(def)
  const famSource = ts.createSourceFile('siteApi.ts', readFileSync(join(siteRoot, 'src/lib/siteApi.ts'), 'utf-8'), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX)
  const fam = findTopLevelObject(famSource, 'FAMILIES')
  if (!fam) throw new Error('FAMILIES 未找到')
  const rows = []
  for (const item of fam.elements) {
    if (!ts.isObjectLiteralExpression(item)) continue
    const fields = Object.fromEntries(item.properties.map((p) => [propName(p.name), ts.isPropertyAssignment(p) ? staticString(p.initializer) : '']))
    if (fields.key && fields.label && fields.desc) rows.push(fields)
  }
  if (!rows.length) throw new Error('FAMILIES 机取为空')
  let familyHtml = '<h2>文档族入口</h2>\n<ul>\n'
  for (const f of rows) familyHtml += `<li><a href="/docs/${escAttr(f.key)}">${esc(f.label)}</a>：${esc(f.desc)}</li>\n`
  familyHtml += '</ul>\n'
  const h = built.html.replace(FOOTER, familyHtml + FOOTER)
  return { ...built, html: h, source: `${def.file}#DocsHome + src/lib/siteApi.ts#FAMILIES` }
}

const FAMILY_LABEL = { help: '帮助', 'cop-library': '素材库', 'ops-guides': '操作指引', 'ext-rules': '外部规则' }
async function buildDocsFamily(family) {
  const data = await apiGet(`/api/public/docs/${family}`)
  if (data.family !== family || !Array.isArray(data.documents) || typeof data.count !== 'number' || data.documents.length !== data.count) {
    throw new Error(`docs/${family} 清单对账失败`)
  }
  const label = FAMILY_LABEL[family]
  const title = `${label}族文档`
  const purpose = `${label}族公开件索引：逐件列题名并链接同源公开正文，件数以匿名接口清单为准。`
  let h = headerOf(title, purpose)
  h += `<h2>公开件索引（共 ${data.count} 件）</h2>\n<ul>\n`
  for (const doc of data.documents) {
    if (!doc.slug || !doc.display_name) throw new Error(`docs/${family} 存在缺 slug／display_name 行`)
    const route = `/docs/${family}/${encodeURI(doc.slug)}`
    h += `<li><a href="${escAttr(route)}">${esc(doc.display_name)}</a></li>\n`
  }
  h += `</ul>\n${FOOTER}`
  return { route: `/docs/${family}`, title, purpose, html: h, source: `GET /api/public/docs/${family}` }
}

async function buildExtItem(slug) {
  const data = await apiGet(`/api/public/docs/ext-rules/${encodeURIComponent(slug)}`)
  if (!data.display_name || typeof data.content !== 'string' || !data.content.trim()) throw new Error(`ext-rules/${slug} 正文字段缺失`)
  const title = data.display_name
  const purpose = '外部规则族公开单件正文：构建期取匿名公开同源件并以白名单净化，便于无脚本直读。'
  const body = markdownToSafeHtml(data.content)
  if (!body) throw new Error(`ext-rules/${slug} 净化后正文为空`)
  const h = headerOf(title, purpose) + body + '\n' + FOOTER
  return { route: `/docs/ext-rules/${slug}`, title, purpose, html: h, source: 'GET /api/public/docs/ext-rules/{slug}' }
}

const SENSITIVE = [
  [/Bearer\s+[A-Za-z0-9._~-]{8,}/i, 'Bearer 凭据'],
  [/eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}/, 'JWT'],
  [/"(?:session_token|access_token|refresh_token|workflow_id|execution_id|nca_ref|hardware_signature|agent_id|owner_did)"\s*:/i, '私域字段值'],
  [/\b(?:OR|WF|EX|NCA)-[A-Z0-9-]{6,}\b/, '运行记录号'],
  [/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/i, '邮箱'],
  [/(?<!\d)1[3-9]\d{9}(?!\d)/, '手机号'],
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----/, '私钥'],
  [/AKID[A-Za-z0-9]{12,}/, '云凭据 AKID'],
  [/(?:^|[^A-Za-z0-9])sk-[A-Za-z0-9]{24,}/, '令牌 sk-'],
  [/(?:^|[^A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}/, 'GitHub 令牌'],
  [/password|passwd|secret/i, '凭据字样'],
  [/\/root\//, '本机路径 /root/'], [/(?<![A-Za-z])[A-Za-z]:[\\/]/, 'Windows 盘符路径'],
  [/tdca-cloud-deploy/i, '部署密钥名'],
  [/TDCA-(?:HANDOFF|EXEC|WITNESS|RULING)-/, '内部令号'], [/GSEQ-\d/, 'GSEQ'], [/L1-SI-\d/, '内部会话号'],
]
function scan(html, route) {
  for (const [re, label] of SENSITIVE) if (re.test(html)) errors.push(`${route} 私域／净面扫描命中：${label}（${re}）`)
}

const baseShell = readFileSync(join(dist, 'index.html'), 'utf-8')
if (!baseShell.includes('<div id="root"></div>')) {
  console.error('SHELL52 基壳不是空 #root，拒重复注入')
  process.exit(1)
}
function preparePage(built) {
  const route = built.route
  scan(built.html, route)
  const textOnly = built.html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, '')
  if (textOnly.length < 200) errors.push(`${route} 正文可见字符过少（${textOnly.length}）`)
  if (!built.html.includes(esc(built.purpose)) || !built.html.includes('用途：')) errors.push(`${route} 用途句未注入`)
  const pageFile = join(dist, route, 'index.html')
  const inSitemap = existsSync(pageFile)
  let page = inSitemap ? readFileSync(pageFile, 'utf-8') : baseShell
  if (!inSitemap && !['/docs/help', '/docs/cop-library', '/docs/ops-guides'].includes(route)) errors.push(`${route} 非令准三路却缺头壳`)
  if (!page.includes('<div id="root"></div>')) { errors.push(`${route} 非空 #root 或产物不存在`); return }
  if (!inSitemap) {
    const canonical = `https://tdca.com.cn${encodeURI(route)}/`
    page = page.replace(/<title>[^<]*<\/title>/, `<title>${esc(built.title)}</title>`)
    page = page.replace(/\s*<link rel="canonical"[^>]*>/g, '')
    page = page.replace(/\s*<meta property="og:(title|description|url)"[^>]*>/g, '')
    const inject = [
      `<meta name="description" content="${escAttr(built.purpose)}" />`,
      `<link rel="canonical" href="${escAttr(canonical)}" />`,
      `<meta property="og:title" content="${escAttr(built.title)}" />`,
      `<meta property="og:description" content="${escAttr(built.purpose)}" />`,
      `<meta property="og:url" content="${escAttr(canonical)}" />`,
    ].join('\n    ')
    page = /<meta name="description"[^>]*>/.test(page)
      ? page.replace(/<meta name="description"[^>]*>/, inject)
      : page.replace(/<\/head>/, `    ${inject}\n  </head>`)
  }
  page = page.replace('<div id="root"></div>', `<div id="root">\n${built.html}\n</div>`)
  scan(page, `${route}（全页）`)
  const bytesUtf8 = Buffer.byteLength(page, 'utf8')
  if (bytesUtf8 > MAX_ITEM_BYTES) errors.push(`${route} 单页 UTF-8 ${bytesUtf8} B 超 200 KB`)
  staged.push({ route, pageFile, page, purpose: built.purpose, title: built.title, source: built.source, bytesUtf8, chars: page.length, bodyTextChars: textOnly.length })
}

try { preparePage(await buildDocsHome()) } catch (e) { errors.push(`/docs 构造异常：${e.stack || e}`) }
try { preparePage(await buildDocsFamily('ext-rules')) } catch (e) { errors.push(`/docs/ext-rules 构造异常：${e.stack || e}`) }
for (const slug of EXT_SLUGS) {
  try { preparePage(await buildExtItem(slug)) } catch (e) { errors.push(`/docs/ext-rules/${slug} 构造异常：${e.stack || e}`) }
}
for (const def of STATIC_PAGES) {
  try { preparePage(buildStatic(def)) } catch (e) { errors.push(`${def.route} 构造异常：${e.stack || e}`) }
}
for (const family of ['help', 'cop-library', 'ops-guides']) {
  try { preparePage(await buildDocsFamily(family)) } catch (e) { errors.push(`/docs/${family} 构造异常：${e.stack || e}`) }
}

const actual = staged.map((s) => s.route).sort()
const expected = [...EXPECTED_ROUTES].sort()
if (JSON.stringify(actual) !== JSON.stringify(expected)) errors.push(`52 路闭集不符：实 staged ${actual.length}，缺 ${expected.filter((r) => !actual.includes(r)).join(',')}，多 ${actual.filter((r) => !expected.includes(r)).join(',')}`)
const mfFile = join(dist, 'prerender-routes-manifest.json')
if (!existsSync(mfFile)) errors.push('dist/prerender-routes-manifest.json 不存在')
if (errors.length) {
  console.error(`SHELL52-001 对账失败（fail-closed，未写盘）：staged=${staged.length}/52\n` + errors.join('\n'))
  process.exit(1)
}

for (const s of staged) {
  mkdirSync(dirname(s.pageFile), { recursive: true })
  writeFileSync(s.pageFile, s.page)
}
const mf = JSON.parse(readFileSync(mfFile, 'utf-8'))
mf.shell52_pages = {
  count: staged.length,
  routes: staged.map((s) => ({ route: s.route, bytes_utf8: s.bytesUtf8, bytes_chars: s.chars, body_text_chars: s.bodyTextChars, purpose: s.purpose, source: s.source })),
}
writeFileSync(mfFile, JSON.stringify(mf, null, 2))
for (const s of staged) console.log(`SHELL52-001 静态注入完成：${s.route} → ${s.bytesUtf8} B（UTF-8），正文可见字符 ${s.bodyTextChars}，用途句已注入`)
