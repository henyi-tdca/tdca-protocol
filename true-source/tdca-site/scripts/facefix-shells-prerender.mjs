// =============================================================================
// FACEFIX-001 段①：人面壳构建期预渲染独立模块
// 受令依据：人面壳预渲染与写法对齐施工令（FACEFIX-001）硬约束 1／3／4／5／6。
// 机制：postbuild 阶段由 prerender-routes.mjs 末尾独立块 await import 调用；
//   只向 dist/<route>/index.html 的空 <div id="root"></div> 注入静态正文与用途句。
// 边界：
//   - 不改 PAGESTATIC_PAGES 锁定表、不改 SITEMAP_ROUTES、不改接口字段与行为；
//   - 不调用任何需令牌接口、不调用任何写接口；不碰快照数据；
//   - 对账断言／单页 ≤200 KB（UTF-8 字节与字符双口径）／净面自扫任一不过即
//     fail-closed（process.exit(1)），不写半套；
//   - manifest 仅在 prerender-routes-manifest.json 增 facefix_shells 键，不改既有键。
// =============================================================================
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { unified } from 'unified'
import remarkParse from 'remark-parse'
import remarkRehype from 'remark-rehype'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const dist = join(siteRoot, 'dist')
const API_BASE = (process.env.TDCA_PRERENDER_API_BASE || 'https://tdca.com.cn').replace(/\/+$/, '')
const MAX_ITEM_BYTES = 200 * 1024

const errors = []
const sleep = (ms) => new Promise((s) => setTimeout(s, ms))
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escAttr = (s) => esc(s).replace(/"/g, '&quot;')
const decodeEntities = (s) => String(s ?? '').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&quot;/g, '"').replace(/&amp;/g, '&')

// 本模块独立净面自扫（凭据／本机路径／内部交办令与会话编号／工具署名；⛔ 依赖外部扫描函数内部实现）
const FRAGMENT_SENSITIVE = [
  [/Bearer\s+[A-Za-z0-9._-]{12,}/i, 'Bearer 凭据'],
  [/AKID[A-Za-z0-9]{12,}/, '云凭据 AKID'],
  [/(?:^|[^A-Za-z0-9])sk-[A-Za-z0-9]{24,}/, '令牌 sk-'],
  [/(?:^|[^A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}/, 'GitHub 令牌'],
  [/password|passwd|secret/i, '凭据字样'],
  [/\/root\//, '本机路径 /root/'],
  [/[A-Za-z]:[\\/]/, 'Windows 盘符路径'],
  [/tdca-cloud-deploy/, '部署密钥名'],
  [/TDCA-(?:HANDOFF|EXEC|WITNESS|RULING)-/, '内部交办／裁决令号'],
  [/GSEQ-\d/, '内部流水号 GSEQ'],
  [/L1-SI-\d/, '内部会话号'],
  [/reasonix/i, '内部工具署名'],
]
function scanFragment(html, where) {
  for (const [re, label] of FRAGMENT_SENSITIVE) {
    if (re.test(html)) errors.push(`${where} 净面自扫命中：${label}（正则 ${re}）`)
  }
}

async function apiGet(path) {
  let lastErr
  for (let attempt = 0; attempt < 4; attempt++) {
    await sleep(1050) // 同件级 1.05 s 节拍，守网关 60 次/分窗口
    const ac = new AbortController()
    const timer = setTimeout(() => ac.abort(), 30000)
    try {
      const r = await fetch(API_BASE + path, { signal: ac.signal, headers: { 'User-Agent': 'tdca-prerender/2' }, redirect: 'follow' })
      if (r.status === 429) { lastErr = new Error('HTTP 429 限流'); await sleep(65000); continue }
      if (!r.ok) throw new Error(`HTTP ${r.status} ${path}`)
      const body = await r.json()
      // 信封兼容：与前端 useApiGet／api.get 解包口径一致
      return (body && typeof body === 'object' && body.data && body.nca_watermark) ? body.data : body
    } catch (e) {
      lastErr = e
    } finally {
      clearTimeout(timer)
    }
    await sleep(1500)
  }
  throw new Error(`取数失败（4 轮重试）${path}：${lastErr}`)
}

function pageShellText(relFile, prop) {
  const p = join(siteRoot, relFile)
  if (!existsSync(p)) { errors.push(`组件真源不存在：${relFile}`); return '' }
  const src = readFileSync(p, 'utf-8')
  const re = new RegExp(`<PageShell[\\s\\S]*?${prop}="([^"]*)"`)
  const m = src.match(re)
  if (!m || !m[1].trim()) { errors.push(`组件 ${relFile} 未取到 PageShell ${prop}`); return '' }
  return decodeEntities(m[1].trim())
}

function headerOf(title, purpose) {
  return `<div id="facefix-static-page" data-facefix="001">\n<article>\n<h1>${esc(title)}</h1>\n<p class="facefix-purpose"><strong>用途：</strong>${esc(purpose)}</p>\n`
}
const FOOTER = `<footer><p>本页为构建期静态注入（公开匿名口径），输入、提交与实时交互以站内实时页为准。</p></footer>\n</article>\n</div>`

// markdown → 白名单 HTML（与件级预渲染同一管线：unified + remark-parse + remark-rehype，白名单剥壳）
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
    } else if ((node.tagName === 'th' || node.tagName === 'td') && (k === 'colspan' || k === 'rowspan')) {
      if (/^\d{1,3}$/.test(String(v))) props[k] = String(v)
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
const escText = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escA = (s) => escText(s).replace(/"/g, '&quot;')
function serialize(nodes) {
  let html = ''
  for (const n of nodes) {
    if (n.type === 'text') { html += escText(n.value); continue }
    if (n.type !== 'element') continue
    const attrs = Object.entries(n.properties || {}).map(([k, v]) => ` ${k}="${escA(String(v))}"`).join('')
    if (n.tagName === 'br' || n.tagName === 'hr') { html += `<${n.tagName}${attrs} />`; continue }
    html += `<${n.tagName}${attrs}>${serialize(n.children || [])}</${n.tagName}>`
  }
  return html
}
function markdownToSafeHtml(md) {
  const tree = unified().use(remarkParse).use(remarkRehype).runSync(unified().use(remarkParse).parse(md || ''))
  const cleaned = flattenCleaned({ type: 'fragment', children: (tree.children || []).map(cleanNode).filter(Boolean) })
  return serialize(cleaned)
}

// ── 取数缓存（多页同源接口只取一次）──
const dataCache = {}
async function cachedGet(key, path) {
  if (!(key in dataCache)) {
    try { dataCache[key] = await apiGet(path) }
    catch (e) { errors.push(`${key} 取数失败：${e.message}`); dataCache[key] = null }
  }
  return dataCache[key]
}

// ── 各页片段构造器（全部同源机取；⛔ 手编题面或手抄条款）──
async function buildSearch() {
  const purpose = pageShellText('src/pages/SearchPage.tsx', 'description')
  const colFile = join(siteRoot, 'public/search-index.seg.column.json')
  if (!existsSync(colFile)) { errors.push('public/search-index.seg.column.json 不存在'); return '' }
  const col = JSON.parse(readFileSync(colFile, 'utf-8'))
  const entries = Array.isArray(col.entries) ? col.entries : []
  if (entries.length === 0) { errors.push('栏目索引 entries 为空'); return '' }
  const siFile = join(siteRoot, 'public/search-index.json')
  const si = existsSync(siFile) ? JSON.parse(readFileSync(siFile, 'utf-8')) : null
  let h = headerOf('全站检索', purpose)
  h += `<p>静态索引口径：共 ${si && typeof si.total === 'number' ? si.total : '—'} 条索引记录；以下为站内栏目直达索引（共 ${entries.length} 个栏目）。</p>\n`
  h += `<h2>栏目索引（共 ${entries.length} 项）</h2>\n<ul>\n`
  for (const e of entries) {
    const url = String(e.url || '')
    const title = String(e.title || '').trim()
    if (!url.startsWith('/') || /^\/\//.test(url) || !title) { errors.push(`栏目索引条目字段异常：${JSON.stringify(e).slice(0, 80)}`); continue }
    h += `<li><a href="${escAttr(url)}">${esc(title)}</a></li>\n`
  }
  h += `</ul>\n<p>机读索引文件（同源公开）：<a href="/search-index.json">/search-index.json</a>；输入关键词的实时检索排序以站内检索页（浏览器本地检索）为准。</p>\n${FOOTER}`
  return { html: h, purpose }
}

async function buildTerms() {
  const purpose = pageShellText('src/pages/TermsPage.tsx', 'description')
  const d = await cachedGet('terms', '/api/v1/knowledge/terms')
  if (!d || !Array.isArray(d.terms)) return ''
  const rows = d.terms
  if (typeof d.total !== 'number' || rows.length !== d.total) errors.push(`terms 条数 ${rows.length} ≠ total ${d.total}`)
  for (const t of rows) if (typeof t.term !== 'string' || typeof t.def !== 'string' || !t.term.trim()) errors.push('terms 存在空词名或缺 def 行')
  let h = headerOf('术语检索', purpose)
  h += `<p>匿名面词表（词与释义两列，照接口返回直列，⛔ 出内部 id 列）；共 ${rows.length} 条。</p>\n<ul>\n`
  for (const t of rows) h += `<li><strong>${esc(t.term)}</strong>：${esc(t.def)}</li>\n`
  h += `</ul>\n<p>${esc(d.note || '')}</p>\n<p>机读面（同源）：<a href="/api/v1/knowledge/terms">/api/v1/knowledge/terms</a>（支持 <code>?q=</code> 服务端过滤）。</p>\n${FOOTER}`
  return { html: h, purpose }
}

async function buildRegister() {
  const purpose = pageShellText('src/pages/Register.tsx', 'description')
  const rcFile = join(siteRoot, 'src/lib/register-contract.ts')
  const src = readFileSync(rcFile, 'utf-8')
  const zm = src.match(/export const CONTRACT_ZH_TEXT = `([\s\S]*?)`/)
  const vm = src.match(/export const CONTRACT_VERSION = '([^']+)'/)
  const im = src.match(/export const CONTRACT_ID = '([^']+)'/)
  if (!zm || !vm || !im) { errors.push('register-contract.ts 协议常量机取失败'); return '' }
  const paras = zm[1].split('\n').map((s) => s.trim().replace(/^>\s*/, '')).filter(Boolean)
  if (paras.length < 5) { errors.push(`协议中文正文段落异常（${paras.length}）`); return '' }
  let h = headerOf('注册（人类账号）', purpose)
  h += `<h2>缔约注册协议（中文人读版展示副本）</h2>\n<p>协议编号 ${esc(im[1])} ｜ 版本 ${esc(vm[1])} ｜ 协议勾选确认与账号创建以站内注册表单（实时提交）为准，静态页不收集任何信息。</p>\n`
  for (const p of paras) h += `<p>${esc(p)}</p>\n`
  h += FOOTER
  return { html: h, purpose }
}

async function buildRegistrations() {
  // 该组件用自定义 header（非 PageShell）：用途句取第一阶段由 SUPPLEMENT 真源写入的本页 meta description
  const shellHtml = readFileSync(join(dist, 'registrations', 'index.html'), 'utf-8')
  const metaM = shellHtml.match(/<meta name="description" content="([^"]*)"/)
  if (!metaM || !metaM[1].trim()) { errors.push('/registrations meta description 未取到'); return '' }
  const purpose = decodeEntities(metaM[1].trim())
  const compSrc = readFileSync(join(siteRoot, 'src/pages/RegistrationsPage.tsx'), 'utf-8')
  if (!compSrc.includes('权限：公开（匿名只读）')) errors.push('RegistrationsPage.tsx 公开匿名只读权限原句漂移')
  const d = await cachedGet('registrations', '/api/public/registrations')
  if (!d || !Array.isArray(d.items)) return ''
  const items = d.items
  if (typeof d.count !== 'number' || items.length !== d.count) errors.push(`registrations 条数 ${items.length} ≠ count ${d.count}`)
  for (const r of items) {
    for (const f of ['record_id', 'title', 'registered_at']) if (typeof r[f] !== 'string' || !r[f].trim()) errors.push(`registrations 行缺字段 ${f}`)
  }
  let h = headerOf('登记查询 · 公开留痕', purpose)
  if (d.face) h += `<p>面名称（照源）：${esc(d.face)}</p>\n`
  h += `<h2>公开登记记录（共 ${items.length} 条）</h2>\n<ul>\n`
  for (const r of items) h += `<li>${esc(r.record_id)} ｜ ${esc(r.title)} ｜ 登记日 ${esc(r.registered_at.slice(0, 10))}</li>\n`
  h += `</ul>\n`
  if (d.proof_boundary) {
    h += `<h2>证明边界（照源）</h2>\n<p>${esc(d.proof_boundary.provable || '')}</p>\n<p>${esc(d.proof_boundary.not_provable || '')}</p>\n`
  }
  h += `<p>机读面（同源，匿名只读）：<a href="/api/public/registrations">/api/public/registrations</a></p>\n${FOOTER}`
  return { html: h, purpose }
}

async function buildSandbox() {
  const purpose = pageShellText('src/pages/SandboxPage.tsx', 'description')
  const sb = await cachedGet('sandboxDomain', '/api/v1/three-state/sandbox')
  const sea = await cachedGet('seaStatus', '/api/v1/sandbox/sea-status')
  if (!sb || !sb.feasible_domain || !Array.isArray(sb.dimensions)) { errors.push('three-state/sandbox 结构缺字段'); return '' }
  if (!sea || !Array.isArray(sea.sea)) { errors.push('sea-status 结构缺 sea 数组'); return '' }
  let h = headerOf('沙盒准入（L2 前置反应釜）', purpose)
  h += `<p>${esc(sb.purpose || '')}</p>\n<h2>可行域三来源</h2>\n<ul>\n`
  for (const key of ['source_one', 'source_two', 'gate']) {
    const v = sb.feasible_domain[key]
    if (!v || typeof v.name !== 'string' || typeof v.detail !== 'string') { errors.push(`feasible_domain.${key} 缺 name/detail`); continue }
    h += `<li><strong>${esc(v.name)}</strong>（${esc(key)}）：${esc(v.detail)}</li>\n`
  }
  h += `</ul>\n<h2>四维分项读数</h2>\n`
  for (const d of sb.dimensions) {
    if (typeof d.name !== 'string' || !Array.isArray(d.reads)) { errors.push('dimensions 项缺 name/reads'); continue }
    h += `<h3>${esc(d.name)}（${esc(d.key)}）</h3>\n<ul>\n`
    for (const r of d.reads) h += `<li>${esc(r)}</li>\n`
    h += `</ul>\n`
  }
  h += `<h2>SEA 五要件状态（匿名实读）</h2>\n<p>all_green 原值：${esc(String(sea.all_green))}</p>\n<ul>\n`
  for (const s of sea.sea) h += `<li>${esc(s.requirement)} ｜ 状态原值 <code>${esc(s.status)}</code> ｜ ${esc(s.note)}</li>\n`
  h += `</ul>\n<p>${esc(sea.note || '')}</p>\n`
  h += `<p>入盒申请须证书与登录态，不在匿名静态页展开；机读面（同源，匿名只读）：<a href="/api/v1/three-state/sandbox">/api/v1/three-state/sandbox</a>、<a href="/api/v1/sandbox/sea-status">/api/v1/sandbox/sea-status</a>。</p>\n${FOOTER}`
  return { html: h, purpose }
}

async function buildDocsFamily(family, label, h1Title) {
  const purposeByFamily = {
    whitepapers: '白皮书族公开件索引：逐件列题名、版本、字节与源摘要，可直达已预渲染单件正文页。',
    papers: '论文族公开件索引：逐件列题名、版本、字节与源摘要，可直达已预渲染单件正文页。',
    notice: '说明与通知族公开件索引：另编非制度件，逐件可直达已预渲染单件正文页。',
  }
  const d = await cachedGet(`docs_${family}`, `/api/public/docs/${family}`)
  if (!d || !Array.isArray(d.documents)) return ''
  if (d.family !== family || typeof d.count !== 'number' || d.documents.length !== d.count) {
    errors.push(`docs/${family} 对账失败：family=${d.family} documents=${d.documents.length} count=${d.count}`)
  }
  for (const doc of d.documents) {
    for (const f of ['slug', 'display_name', 'sha256_16']) if (typeof doc[f] !== 'string' || !doc[f].trim()) errors.push(`docs/${family} 缺字段 ${f}`)
    if (typeof doc.bytes !== 'number') errors.push(`docs/${family} 缺 bytes`)
  }
  let h = headerOf(h1Title, purposeByFamily[family] || label)
  h += `<h2>公开件索引（共 ${d.count} 件）</h2>\n<ul>\n`
  for (const doc of d.documents) {
    const itemRoute = `/docs/${family}/${encodeURI(doc.slug)}/`
    h += `<li><a href="${escAttr(itemRoute)}">${esc(doc.display_name)}</a> ｜ 版本：${esc(doc.version || '未标注')} ｜ ${doc.bytes} B ｜ 源 sha256_16 ${esc(doc.sha256_16)}</li>\n`
  }
  h += `</ul>\n<p>机读面（同源，匿名只读）：<a href="/api/public/docs/${family}">/api/public/docs/${family}</a>（逐件正文：/api/public/docs/${family}/{slug}）</p>\n${FOOTER}`
  return { html: h, purpose: purposeByFamily[family] }
}

async function buildAcademy() {
  const purpose = pageShellText('src/pages/AcademyPage.tsx', 'description')
  const d = await cachedGet('terms', '/api/v1/knowledge/terms')
  if (!d || !Array.isArray(d.terms)) return ''
  const rows = d.terms
  if (typeof d.total !== 'number' || rows.length !== d.total) errors.push(`academy 引 terms 条数不符：${rows.length} ≠ ${d.total}`)
  let h = headerOf('知识学院', purpose)
  h += `<h2>公开学习入口</h2>\n<ul>\n<li><a href="/academy/outline/">教材目录（纲要）</a>：五卷 35 册编排目录（静态全文可直读）</li>\n<li><a href="/academy/drill/">教学演练</a>：三场景练习说明与题面（纯前端练习，不保存记录）</li>\n<li><a href="/terms/">术语检索</a>：站内术语注册表词与释义检索</li>\n</ul>\n`
  h += `<h2>术语导读（注册表共 ${rows.length} 条，全量词与释义如下同源列出）</h2>\n<ul>\n`
  for (const t of rows) h += `<li><strong>${esc(t.term)}</strong>：${esc(t.def)}</li>\n`
  h += `</ul>\n${FOOTER}`
  return { html: h, purpose }
}

function buildAcademyOutline() {
  const purpose = pageShellText('src/pages/academy/AcademyOutlinePage.tsx', 'description')
  const mdFile = join(siteRoot, 'src/pages/academy/outline.md')
  if (!existsSync(mdFile)) { errors.push('academy/outline.md 不存在'); return '' }
  const body = markdownToSafeHtml(readFileSync(mdFile, 'utf-8'))
  const h = headerOf('教材目录（纲要）', purpose) + body + '\n' + FOOTER
  return { html: h, purpose }
}

function buildAcademyDrill() {
  const purpose = pageShellText('src/pages/academy/AcademyDrillPage.tsx', 'description')
  const src = readFileSync(join(siteRoot, 'src/pages/academy/AcademyDrillPage.tsx'), 'utf-8')
  const talk = src.match(/const TALK = '([^']+)'/)?.[1]
  const sit = src.match(/const SITUATION =\s*'([^']+)'/)?.[1]
  const elements = [...src.matchAll(/\{ code: '(E\d)', name: '([^']+)', desc: '([^']+)' \}/g)].map((m) => ({ code: m[1], name: m[2], desc: m[3] }))
  const chapters = [...src.matchAll(/\{ no: (\d+), title: '([^']+)'/g)].map((m) => ({ no: Number(m[1]), title: m[2] }))
  const nosave = src.match(/<p\s+data-testid="drill-nosave"[^>]*>([\s\S]*?)<\/p>/)?.[1]
  if (!talk || !sit || elements.length !== 4 || chapters.length !== 3 || !nosave) {
    errors.push(`教学演练源常量机取漂移：talk=${!!talk} sit=${!!sit} elements=${elements.length} chapters=${chapters.length} nosave=${!!nosave}`)
    return ''
  }
  // 组件内纯静态 <p> 文案（不含 JS 表达式与标签者），原句机取不改写
  const purePs = [...src.matchAll(/<p[^>]*>([^<{]+)<\/p>/g)].map((m) => m[1].replace(/\s+/g, ' ').trim()).filter((s) => s.length >= 12)
  let h = headerOf('教学演练', purpose)
  h += `<p><strong>${esc(talk)}</strong></p>\n<p>${esc(nosave.replace(/\s+/g, ' ').trim())}</p>\n`
  h += `<h2>章目录（与场景对应）</h2>\n<ul>\n`
  for (const c of chapters) h += `<li>第 ${c.no} 章　${esc(c.title)}</li>\n`
  h += `</ul>\n<h2>四要素（授权件四要件）</h2>\n<ul>\n`
  for (const el of elements) h += `<li><strong>${esc(el.code)} ${esc(el.name)}</strong>：${esc(el.desc)}</li>\n`
  h += `</ul>\n<h2>练习情形（三场景共用题面）</h2>\n<p>${esc(sit)}</p>\n`
  h += `<h2>各场景操作说明（照页内原句）</h2>\n<ul>\n`
  for (const p of purePs) h += `<li>${esc(p)}</li>\n`
  h += `</ul>\n${FOOTER}`
  return { html: h, purpose }
}

// ── 主流程：全量先构造、全量先校验，全部通过才统一写盘（⛔ 半套落盘）──
const plan = [
  { route: '/search', build: buildSearch },
  { route: '/terms', build: buildTerms },
  { route: '/register', build: buildRegister },
  { route: '/registrations', build: buildRegistrations },
  { route: '/sandbox', build: buildSandbox },
  { route: '/docs/whitepapers', build: () => buildDocsFamily('whitepapers', '白皮书', '白皮书族文档') },
  { route: '/docs/papers', build: () => buildDocsFamily('papers', '论文', '论文族文档') },
  { route: '/docs/notice', build: () => buildDocsFamily('notice', '说明与通知', '说明与通知族文档') },
  { route: '/academy', build: buildAcademy },
  { route: '/academy/outline', build: buildAcademyOutline },
  { route: '/academy/drill', build: buildAcademyDrill },
]

const staged = []
for (const item of plan) {
  try {
    const built = await item.build()
    if (!built || !built.html) { if (!errors.some((e) => e.startsWith(item.route))) errors.push(`${item.route} 片段构造为空`); continue }
    const frag = built.html
    scanFragment(frag, item.route)
    const textOnly = frag.replace(/<[^>]+>/g, ' ').replace(/\s+/g, '')
    if (textOnly.length < 200) errors.push(`${item.route} 正文可见字符过少（${textOnly.length}）`)
    if (!frag.includes(built.purpose) || !frag.includes('用途：')) errors.push(`${item.route} 用途句未注入`)

    const pageFile = join(dist, item.route, 'index.html')
    if (!existsSync(pageFile)) { errors.push(`${item.route} 头壳文件不存在（须先经 SITEMAP_ROUTES 生成）：${pageFile}`); continue }
    let page = readFileSync(pageFile, 'utf-8')
    if (!page.includes('<div id="root"></div>')) { errors.push(`${item.route} 非空 #root 锚点或已注入（拒重复注入）`); continue }
    page = page.replace('<div id="root"></div>', `<div id="root">\n${frag}\n</div>`)
    const utf8Bytes = Buffer.byteLength(page, 'utf8')
    if (utf8Bytes > MAX_ITEM_BYTES) { errors.push(`${item.route} 单页 UTF-8 ${utf8Bytes} B 超 200 KB 上限`); continue }
    staged.push({ route: item.route, pageFile, page, purpose: built.purpose, bytesUtf8: utf8Bytes, chars: page.length, bodyTextChars: textOnly.length })
  } catch (e) {
    errors.push(`${item.route} 构造异常：${e && e.stack ? e.stack : e}`)
  }
}

if (errors.length || staged.length !== plan.length) {
  console.error(`FACEFIX-001 段①壳预渲染对账失败（fail-closed，未写盘）：staged=${staged.length}/${plan.length}\n` + errors.join('\n'))
  process.exit(1)
}

const mfFile = join(dist, 'prerender-routes-manifest.json')
if (!existsSync(mfFile)) { console.error('dist/prerender-routes-manifest.json 不存在'); process.exit(1) }
const mf = JSON.parse(readFileSync(mfFile, 'utf-8'))
for (const s of staged) writeFileSync(s.pageFile, s.page)
mf.facefix_shells = {
  count: staged.length,
  routes: staged.map((s) => ({ route: s.route, bytes_utf8: s.bytesUtf8, bytes_chars: s.chars, body_text_chars: s.bodyTextChars, purpose: s.purpose })),
}
writeFileSync(mfFile, JSON.stringify(mf, null, 2))
for (const s of staged) console.log(`FACEFIX-001 静态注入完成：${s.route} → ${s.bytesUtf8} B（UTF-8），正文可见字符 ${s.bodyTextChars}，用途句已注入`)
