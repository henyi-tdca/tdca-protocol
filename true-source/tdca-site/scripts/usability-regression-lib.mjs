// USAP3-001 / P1-5：无个人数据采集的持续回归工具。
// 仅匿名 GET 与本地构建产物检查；不接收任务正文、素材正文、凭据或个人资料。
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { USAP0_P04_ROUTES } from './usap0-p04-pages.mjs'

export const PUBLIC_ORIGIN = 'https://tdca.com.cn'
export const CORE_ROUTES = Object.freeze([...USAP0_P04_ROUTES])
export const PUBLIC_MANUALS = Object.freeze([
  'public-user-guide-v1.md',
  'contracting-user-guide-v1.md',
  'agent-integration-guide-v1.md',
])
export const SANDBOX_READS = Object.freeze([
  '/api/v1/market-sim/chains',
  '/api/v1/sandbox/sea-status',
  '/api/v1/three-state/sandbox',
])

const count = (text, re) => (text.match(re) || []).length
const visibleText = (html) => html
  .replace(/<script\b[\s\S]*?<\/script>/gi, ' ')
  .replace(/<style\b[\s\S]*?<\/style>/gi, ' ')
  .replace(/<[^>]+>/g, ' ')
  .replace(/\s+/g, ' ')
  .trim()

// 返回结构错误，不返回正文，避免把页面内容带入报告或日志。
export function inspectCoreHtml(html) {
  const errors = []
  if (count(html, /<title>/g) !== 1) errors.push('title 不是恰一份')
  if (count(html, /<meta name="description"/g) !== 1) errors.push('description 不是恰一份')
  if (count(html, /<link rel="canonical"/g) !== 1) errors.push('canonical 不是恰一份')
  if (count(html, /<h1\b[^>]*>/g) !== 1) errors.push('H1 不是恰一份')
  if (html.includes('<div id="root"></div>')) errors.push('仍是空 root')
  if (visibleText(html).length < 200) errors.push('可见正文不足 200 字')
  for (const answer of ['purpose', 'who', 'next', 'login']) {
    if (count(html, new RegExp(`data-usap0-p04-answer="${answer}"`, 'g')) !== 1) {
      errors.push(`四问标记 ${answer} 不是恰一份`)
    }
  }
  return errors
}

export function extractMarkdownLinks(markdown) {
  const links = []
  const re = /!?\[[^\]]*\]\(([^)]+)\)/g
  for (const match of markdown.matchAll(re)) {
    let target = match[1].trim()
    if (target.startsWith('<')) target = target.slice(1, target.indexOf('>'))
    else target = target.split(/\s+["']/)[0]
    if (!target || target.startsWith('#') || /^(?:mailto|tel):/i.test(target)) continue
    links.push(target)
  }
  return [...new Set(links)]
}

export function resolveManualLink(target, manualPath) {
  const url = new URL(target, `${PUBLIC_ORIGIN}/manuals/${manualPath}`)
  if (url.protocol !== 'https:' || url.origin !== PUBLIC_ORIGIN || url.username || url.password) {
    throw new Error('手册出现非同源或带凭据链接，须人工复核，不自动放行')
  }
  url.hash = ''
  return `${url.pathname}${url.search}`
}

const PRIVATE_PATTERNS = [
  [/Bearer\s+[A-Za-z0-9._~-]{8,}/i, 'authorization-value'],
  [/eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}/, 'jwt'],
  [/"(?:condition_card|conditionCard|material_body|materialBody|session_token|access_token|refresh_token|owner_did|phone|email|real_name|id_card)"\s*:/i, 'private-field'],
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----/, 'private-key'],
  [/(?:^|[^A-Za-z0-9])sk-[A-Za-z0-9]{24,}/, 'secret-token'],
  [/(?:^|[^A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}/, 'github-token'],
  [/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/i, 'email-value'],
  [/(?<!\d)1[3-9]\d{9}(?!\d)/, 'phone-value'],
  [/\/root\/|(?<![A-Za-z])[A-Za-z]:[\\/]/, 'local-path'],
]

export function scanReportPrivacy(report) {
  const serialized = typeof report === 'string' ? report : JSON.stringify(report)
  return PRIVATE_PATTERNS.filter(([re]) => re.test(serialized)).map(([, label]) => label)
}

export function readLocalCorePage(siteRoot, route) {
  const relative = route === '/' ? 'index.html' : `${route.slice(1)}/index.html`
  return readFileSync(join(siteRoot, 'dist', relative), 'utf8')
}

export async function anonymousGet(path, { timeoutMs = 20000, maxBytes = 512 * 1024 } = {}) {
  if (typeof path !== 'string' || !path.startsWith('/') || path.startsWith('//') || path.includes('\\')) {
    throw new Error('匿名读取路径不合规')
  }
  const url = new URL(path, PUBLIC_ORIGIN)
  if (url.origin !== PUBLIC_ORIGIN || url.username || url.password) throw new Error('匿名读取只允许固定公域源')
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  const started = performance.now()
  try {
    const response = await fetch(url, {
      method: 'GET',
      redirect: 'follow',
      credentials: 'omit',
      cache: 'no-store',
      headers: { Accept: 'text/html, application/json, text/markdown, image/svg+xml', 'User-Agent': 'TDCA-USAP3-Anonymous-Regression/1.0' },
      signal: controller.signal,
    })
    const final = new URL(response.url)
    if (final.origin !== PUBLIC_ORIGIN || final.username || final.password) throw new Error('匿名读取跳出了固定公域源')
    const declared = Number(response.headers.get('content-length') || 0)
    if (declared > maxBytes) throw new Error('匿名读取响应超过大小上限')
    const text = await response.text()
    if (Buffer.byteLength(text, 'utf8') > maxBytes) throw new Error('匿名读取正文超过大小上限')
    return { status: response.status, text, durationMs: Math.round(performance.now() - started) }
  } finally {
    clearTimeout(timer)
  }
}
