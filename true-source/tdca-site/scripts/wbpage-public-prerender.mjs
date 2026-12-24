// =============================================================================
// WBPAGE-001：/workbuddy 公共说明段构建期预渲染
// 只从 WorkbuddyPage.tsx 的 PageShell 与五个静态段标题机取公开文字；
// 不读取会话、不调用接口、不执行工作流、不注入 DSL 示例或任何运行时数据。
// App.tsx 的 RequireAuth 与 WorkbuddyPage.tsx 保持逐字不动；静态说明位于守卫外，
// 登录后的工作流、状态、签名和日志仍由原有私域页面动态获取。
// =============================================================================
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const dist = join(siteRoot, 'dist')
const sourceFile = join(siteRoot, 'src/pages/WorkbuddyPage.tsx')
const shellFile = join(dist, 'index.html')
const outFile = join(dist, 'workbuddy', 'index.html')
const manifestFile = join(dist, 'prerender-routes-manifest.json')
const errors = []
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escAttr = (s) => esc(s).replace(/"/g, '&quot;')
const decode = (s) => String(s ?? '').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&quot;/g, '"').replace(/&amp;/g, '&')

if (!existsSync(sourceFile) || !existsSync(shellFile) || !existsSync(manifestFile)) {
  console.error('WBPAGE-001 预渲染输入缺失，fail-closed 未写盘')
  process.exit(1)
}
const source = readFileSync(sourceFile, 'utf-8')
function pageShellProp(prop) {
  const m = source.match(new RegExp(`<PageShell[\\s\\S]*?${prop}="([^"]*)"`))
  if (!m || !m[1].trim()) { errors.push(`PageShell ${prop} 机取失败`); return '' }
  return decode(m[1].trim())
}
const title = pageShellProp('title')
const purpose = pageShellProp('description')
const permission = pageShellProp('permission')
const sectionHeadings = [...source.matchAll(/<h3\b[^>]*>([\s\S]*?)<\/h3>/g)]
  .map((m) => decode(m[1].replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim()))
  .filter(Boolean)
if (sectionHeadings.length !== 5) errors.push(`静态段标题实数 ${sectionHeadings.length} ≠ 5`)
if (!source.includes("api.post") || !source.includes("api.get")) errors.push('动态数据调用锚点缺失，拒绝误认纯静态页')

let fragment = `<div id="wbpage-public" data-wbpage="001">\n<article>\n<h1>${esc(title)}</h1>\n`
fragment += `<p class="wbpage-purpose"><strong>用途：</strong>${esc(purpose)}</p>\n`
fragment += `<p><strong>访问边界：</strong>${esc(permission)}</p>\n`
fragment += `<h2>页面结构（公共说明）</h2>\n<ol>\n`
for (const heading of sectionHeadings) fragment += `<li>${esc(heading)}</li>\n`
fragment += `</ol>\n<p>以上只说明页面用途与结构。登录后的工作流、执行状态、签名请求和日志读数仍由原页面按本人会话动态获取；本公共说明不收集输入，也不展示任何运行时记录。</p>\n`
fragment += `<p><a href="/auth">前往登录</a>；未登录时的页面跳转与登录后的权限判断仍由站内原守卫执行。</p>\n</article>\n</div>`

// 私域／凭据／他人数据形态扫描：任一命中即整件不写。
const forbidden = [
  [/Bearer\s+[A-Za-z0-9._~-]{8,}/i, 'Bearer 值'],
  [/eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}/, 'JWT 形值'],
  [/"(?:session_token|access_token|refresh_token|workflow_id|execution_id|nca_ref|hardware_signature)"\s*:/i, '私域字段值'],
  [/\b(?:OR|WF|EX|NCA)-[A-Z0-9-]{6,}\b/, '运行时记录号'],
  [/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/, '邮箱'],
  [/(?<!\d)1[3-9]\d{9}(?!\d)/, '手机号形'],
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----/, '私钥块'],
]
for (const [re, label] of forbidden) if (re.test(fragment)) errors.push(`公共说明私域扫描命中：${label}`)
if (!fragment.includes('用途：') || !fragment.includes('页面结构（公共说明）')) errors.push('用途句或结构说明缺失')
if (errors.length) {
  console.error(`WBPAGE-001 对账失败，fail-closed 未写盘：\n${errors.join('\n')}`)
  process.exit(1)
}

let page = readFileSync(shellFile, 'utf-8')
if (!page.includes('<div id="root"></div>')) {
  console.error('WBPAGE-001 根壳不是空 #root，拒绝覆盖既有正文')
  process.exit(1)
}
page = page.replace(/<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`)
page = page.replace(/\s*<link rel="canonical"[^>]*>/g, '')
page = page.replace(/\s*<meta property="og:(title|description|url)"[^>]*>/g, '')
const canonical = 'https://tdca.com.cn/workbuddy/'
const meta = [
  `<meta name="description" content="${escAttr(purpose)}" />`,
  `<link rel="canonical" href="${canonical}" />`,
  `<meta property="og:title" content="${escAttr(title)}" />`,
  `<meta property="og:description" content="${escAttr(purpose)}" />`,
  `<meta property="og:url" content="${canonical}" />`,
].join('\n    ')
if (/<meta name="description"[^>]*>/.test(page)) page = page.replace(/<meta name="description"[^>]*>/, meta)
else page = page.replace(/<\/head>/, `    ${meta}\n  </head>`)
page = page.replace('<div id="root"></div>', `<div id="root">\n${fragment}\n</div>`)
const bytes = Buffer.byteLength(page, 'utf8')
const visible = fragment.replace(/<[^>]+>/g, ' ').replace(/\s+/g, '').length
if (bytes > 200 * 1024 || visible < 200) {
  console.error(`WBPAGE-001 体量／正文闸失败：${bytes} B，${visible} 字符；未写盘`)
  process.exit(1)
}

mkdirSync(dirname(outFile), { recursive: true })
writeFileSync(outFile, page)
const manifest = JSON.parse(readFileSync(manifestFile, 'utf-8'))
manifest.wbpage_public = {
  route: '/workbuddy', source: 'src/pages/WorkbuddyPage.tsx',
  render_layer: 'guard-external static public summary', guard_changed: false,
  sections: sectionHeadings, bytes_utf8: bytes, body_text_chars: visible,
  private_credential_other_data_hits: 0,
}
writeFileSync(manifestFile, JSON.stringify(manifest, null, 2))
console.log(`WBPAGE-001 公共说明静态注入完成：/workbuddy → ${bytes} B（UTF-8），正文 ${visible} 字符，五段结构，私域扫描 0`)
