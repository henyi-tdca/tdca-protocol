// =============================================================================
// USAP0-001 / P0-4：十条核心任务路由构建期直出。
// 七条 SHELL52 页面只补“谁可用／下一步／哪些须登录”H2 指引，不新增 H1；
// /use/upload、/use/agent、/delegation 注入唯一 H1、用途句与公开核心正文。
// 不改 App 路由、SITEMAP_ROUTES、认证接口或运行时数据；全部先验后写，fail-closed。
// =============================================================================
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'
import { USAP0_P04_PAGES, renderFullStatic, renderGuidance } from './usap0-p04-pages.mjs'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const dist = join(siteRoot, 'dist')
const MAX_ITEM_BYTES = 200 * 1024
const errors = []
const staged = []
const esc = (value) => String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escAttr = (value) => esc(value).replace(/"/g, '&quot;')
const pageFileOf = (route) => join(dist, route === '/' ? 'index.html' : `${route.slice(1)}/index.html`)
const count = (html, re) => (html.match(re) || []).length
const textOnly = (html) => html.replace(/<script\b[\s\S]*?<\/script>/gi, ' ').replace(/<style\b[\s\S]*?<\/style>/gi, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim()
const headTitle = (html) => html.match(/<title>([^<]*)<\/title>/)?.[1] || ''
const headDescription = (html) => html.match(/<meta name="description" content="([^"]*)"[^>]*>/)?.[1] || ''

const pageMetaRows = JSON.parse(readFileSync(join(siteRoot, 'src/pages/page-meta.json'), 'utf-8'))
const pageMeta = new Map(pageMetaRows.map((row) => [row.path, row]))
const delegationFile = pageFileOf('/delegation')
if (!existsSync(delegationFile)) errors.push('/delegation 独立头壳不存在')
const emptyShell = existsSync(delegationFile) ? readFileSync(delegationFile, 'utf-8') : ''
if (!emptyShell.includes('<div id="root"></div>')) errors.push('/delegation 头壳不是空 #root，不能作为三页基壳')

function applyHead(shell, title, description, route) {
  const canonical = `https://tdca.com.cn${route === '/' ? '/' : `${route}/`}`
  let page = shell
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`)
    .replace(/\s*<meta name="description"[^>]*>/g, '')
    .replace(/\s*<link rel="canonical"[^>]*>/g, '')
    .replace(/\s*<meta property="og:(title|description|url)"[^>]*>/g, '')
  const inject = [
    `<meta name="description" content="${escAttr(description)}" />`,
    `<link rel="canonical" href="${escAttr(canonical)}" />`,
    `<meta property="og:title" content="${escAttr(title)}" />`,
    `<meta property="og:description" content="${escAttr(description)}" />`,
    `<meta property="og:url" content="${escAttr(canonical)}" />`,
  ].join('\n    ')
  return page.replace(/<\/head>/, `    ${inject}\n  </head>`)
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
  [/\/root\//, '本机路径'], [/(?<![A-Za-z])[A-Za-z]:[\\/]/, '本机盘符路径'],
  [/tdca-cloud-deploy/i, '部署密钥名'],
  [/TDCA-(?:HANDOFF|EXEC|WITNESS|RULING)-/, '内部令号'], [/GSEQ-\d/, '内部序号'], [/L1-SI-\d/, '内部会话号'],
]
function scan(html, route) {
  for (const [re, label] of SENSITIVE) if (re.test(html)) errors.push(`${route} 私域／净面扫描命中：${label}`)
}

function checkPage(page, route, fragment, mode) {
  if (count(page, /<title>/g) !== 1 || !headTitle(page)) errors.push(`${route} 直出标题不是恰一份`)
  if (count(page, /<meta name="description"/g) !== 1 || !headDescription(page)) errors.push(`${route} meta description 不是恰一份`)
  if (count(page, /<link rel="canonical"/g) !== 1) errors.push(`${route} canonical 不是恰一份`)
  for (const key of ['og:title', 'og:description', 'og:url']) {
    if (count(page, new RegExp(`<meta property="${key}"`, 'g')) !== 1) errors.push(`${route} ${key} 不是恰一份`)
  }
  if (count(page, /<h1\b[^>]*>/g) !== 1) errors.push(`${route} H1 数 ${count(page, /<h1\b[^>]*>/g)} ≠ 1`)
  if (page.includes('<div id="root"></div>')) errors.push(`${route} 仍是通用空壳`)
  if (textOnly(page).length < 200) errors.push(`${route} 可见正文不足 200 字`)
  for (const answer of ['purpose', 'who', 'next', 'login']) {
    if (count(page, new RegExp(`data-usap0-p04-answer="${answer}"`, 'g')) !== 1) errors.push(`${route} 四问标记 ${answer} 不是恰一份`)
  }
  if (!page.includes('用途：') || !page.includes('谁可用：') || !page.includes('下一步：') || !page.includes('哪些须登录：')) {
    errors.push(`${route} 用途／谁可用／下一步／登录边界未完整直出`)
  }
  if (count(fragment, /<h1\b[^>]*>/g) !== (mode === 'full' ? 1 : 0)) errors.push(`${route} 新增片段 H1 数不符合 ${mode} 模式`)
  if (mode === 'full' && /<(?:form|input|button|textarea|select)\b/i.test(fragment)) errors.push(`${route} 静态说明片冒充可操作表单`)
  scan(fragment, `${route}（公开片段）`)
  scan(page, `${route}（全页）`)
  const bytesUtf8 = Buffer.byteLength(page, 'utf8')
  if (bytesUtf8 > MAX_ITEM_BYTES) errors.push(`${route} 单页 UTF-8 ${bytesUtf8} B 超 200 KB`)
  return bytesUtf8
}

const expectedRoutes = ['/', '/start', '/about', '/docs', '/help', '/channel', '/verify', '/use/upload', '/use/agent', '/delegation']
const actualRoutes = USAP0_P04_PAGES.map((page) => page.route)
if (USAP0_P04_PAGES.length !== 10 || new Set(actualRoutes).size !== 10 || JSON.stringify(actualRoutes) !== JSON.stringify(expectedRoutes)) {
  errors.push(`十路由闭集或顺序不符：${actualRoutes.join(',')}`)
}
if (USAP0_P04_PAGES.filter((page) => page.mode === 'guide').length !== 7 || USAP0_P04_PAGES.filter((page) => page.mode === 'full').length !== 3) {
  errors.push('七条补指引＋三条完整正文之模式数不符')
}

for (const def of USAP0_P04_PAGES) {
  const pageFile = pageFileOf(def.route)
  if (!existsSync(pageFile) && def.mode === 'guide') { errors.push(`${def.route} SHELL52 静态页不存在`); continue }
  let page = ''
  let fragment = ''
  let title = ''
  if (def.mode === 'guide') {
    page = readFileSync(pageFile, 'utf-8')
    title = headTitle(page)
    if (!page.includes('<div id="shell52-static-page"')) { errors.push(`${def.route} 非 SHELL52 静态正文`); continue }
    if (page.includes('data-usap0-p04="001"')) { errors.push(`${def.route} 已有 P0-4 指引，拒重复注入`); continue }
    if (!page.includes('<p class="shell52-purpose">') || !page.includes('<footer>')) { errors.push(`${def.route} 用途句或页脚锚点缺失`); continue }
    fragment = renderGuidance(def)
    page = page.replace('<p class="shell52-purpose">', '<p class="shell52-purpose" data-usap0-p04-answer="purpose">')
    page = page.replace('<footer>', `${fragment}\n<footer>`)
  } else {
    if (!def.preconditions?.length || !def.steps?.length || !def.boundaries?.length) { errors.push(`${def.route} 完整正文要素缺失`); continue }
    let purpose = ''
    if (def.metaSource === 'page-meta') {
      const row = pageMeta.get(def.route)
      if (!row || !row.title || !row.description || !String(row.permission).includes('登录 DID')) { errors.push(`${def.route} page-meta 题名／用途／登录权限真源漂移`); continue }
      title = row.title
      purpose = row.description
    } else {
      title = headTitle(emptyShell)
      purpose = headDescription(emptyShell)
    }
    if (!title || !purpose) { errors.push(`${def.route} 独立题名或用途句为空`); continue }
    fragment = renderFullStatic(def, title, purpose)
    page = applyHead(emptyShell, title, purpose, def.route)
    page = page.replace('<div id="root"></div>', `<div id="root">\n${fragment}\n</div>`)
  }
  const bytesUtf8 = checkPage(page, def.route, fragment, def.mode)
  staged.push({ def, pageFile, page, title, bytesUtf8 })
}

const titles = staged.map((item) => item.title)
if (staged.length === 10 && new Set(titles).size !== 10) errors.push(`十路由直出标题不唯一：去重 ${new Set(titles).size}/10`)
const manifestFile = join(dist, 'prerender-routes-manifest.json')
if (!existsSync(manifestFile)) errors.push('prerender-routes-manifest.json 不存在')
if (errors.length) {
  console.error(`USAP0-001 / P0-4 对账失败（fail-closed，十页均未写盘）：staged=${staged.length}/10\n${errors.join('\n')}`)
  process.exit(1)
}

for (const item of staged) {
  mkdirSync(dirname(item.pageFile), { recursive: true })
  writeFileSync(item.pageFile, item.page)
}
const manifest = JSON.parse(readFileSync(manifestFile, 'utf-8'))
manifest.usap0_p04 = {
  count: staged.length,
  routes: staged.map(({ def, title, bytesUtf8, page }) => ({
    route: def.route,
    mode: def.mode,
    title,
    bytes_utf8: bytesUtf8,
    sha256: createHash('sha256').update(page, 'utf8').digest('hex'),
  })),
}
writeFileSync(manifestFile, JSON.stringify(manifest, null, 2))
for (const item of staged) console.log(`USAP0 P0-4 直出完成：${item.def.route} ${item.bytesUtf8} B UTF-8（${item.def.mode}）`)
console.log('USAP0 P0-4：十路由闭集、唯一标题／H1、用途句、四问正文、净面扫描与 200 KB 上限全部通过')
