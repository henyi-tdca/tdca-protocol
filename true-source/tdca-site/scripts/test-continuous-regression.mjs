// USAP3-001 / P1-5：统一只读持续回归入口。
// 默认离线核本地 dist；--live 增加匿名 GET。⛔ POST／登录态／凭据／遥测采集／自动修复／部署。
import { spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  CORE_ROUTES,
  PUBLIC_MANUALS,
  SANDBOX_READS,
  anonymousGet,
  extractMarkdownLinks,
  inspectCoreHtml,
  readLocalCorePage,
  resolveManualLink,
  scanReportPrivacy,
} from './usability-regression-lib.mjs'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const live = process.argv.slice(2).includes('--live')
const checks = []
const assert = (condition, message) => { if (!condition) throw new Error(message) }

async function runCheck(name, category, action) {
  const started = performance.now()
  try {
    const details = await action()
    checks.push({ name, category, status: 'passed', duration_ms: Math.round(performance.now() - started), details })
    console.log(`PASS ${name}`)
  } catch (error) {
    checks.push({ name, category, status: 'failed', duration_ms: Math.round(performance.now() - started), error: String(error?.message || '未知检查错误').slice(0, 300) })
    console.error(`FAIL ${name}: ${error?.message || error}`)
  }
}

function runNode(script, args = []) {
  const result = spawnSync(process.execPath, [join(siteRoot, 'scripts', script), ...args], {
    cwd: siteRoot,
    stdio: 'inherit',
    timeout: 180000,
  })
  if (result.error) throw result.error
  assert(result.status === 0, `${script} 退出码 ${result.status ?? '超时'}`)
  return { exit_code: result.status }
}

await runCheck('manual-static', 'manual', () => runNode('test-manuals.mjs'))
await runCheck('openapi-contract', 'public-read', () => runNode('test-openapi-contracts.mjs', live ? ['--live'] : []))
await runCheck('p0-a11y-prerender', 'core-page', () => runNode('test-a11y-prerender.mjs'))

await runCheck('core-pages-dist', 'core-page', () => {
  for (const route of CORE_ROUTES) {
    const errors = inspectCoreHtml(readLocalCorePage(siteRoot, route))
    assert(errors.length === 0, `${route} 本地直出结构不符：${errors.join('、')}`)
  }
  return { pages: CORE_ROUTES.length, empty_shells: 0 }
})

if (live) {
  await runCheck('core-pages-live', 'core-page', async () => {
    const pages = []
    for (const route of CORE_ROUTES) {
      const path = route === '/' ? '/' : `${route}/`
      const result = await anonymousGet(path)
      assert(result.status === 200, `${route} HTTP ${result.status}`)
      const errors = inspectCoreHtml(result.text)
      assert(errors.length === 0, `${route} 实网直出结构不符：${errors.join('、')}`)
      pages.push({ route, status: result.status, duration_ms: result.durationMs })
    }
    return { pages: pages.length, results: pages }
  })

  await runCheck('manual-links-live', 'manual', async () => {
    const checked = []
    for (const manual of PUBLIC_MANUALS) {
      const manualPath = `/manuals/${manual}`
      const source = await anonymousGet(manualPath)
      assert(source.status === 200, `${manualPath} HTTP ${source.status}`)
      const links = extractMarkdownLinks(source.text).map(target => resolveManualLink(target, manual))
      for (const path of links) {
        const result = await anonymousGet(path)
        assert(result.status === 200, `手册死链 ${path} HTTP ${result.status}`)
        if (path.endsWith('.svg')) assert(result.text.includes('<svg'), `手册 SVG 非有效直出 ${path}`)
        checked.push({ route: path, status: result.status, duration_ms: result.durationMs })
      }
    }
    return { manuals: PUBLIC_MANUALS.length, urls: checked.length, dead_links: 0, results: checked }
  })

  await runCheck('sandbox-public-chain', 'sandbox', async () => {
    const reads = []
    for (const path of SANDBOX_READS) {
      const result = await anonymousGet(path)
      assert(result.status === 200, `${path} HTTP ${result.status}`)
      try { JSON.parse(result.text) } catch { throw new Error(`${path} 未返回 JSON`) }
      reads.push({ route: path, status: result.status, duration_ms: result.durationMs })
    }
    return { reads: SANDBOX_READS.length, write_requests: 0, results: reads }
  })
}

const report = {
  schema: 'TDCA-USAP3-P1-5-REGRESSION-V1',
  generated_at: new Date().toISOString(),
  source_version: process.env.GITHUB_SHA || 'local',
  mode: live ? 'anonymous-live-and-local' : 'local-only',
  status: checks.every(check => check.status === 'passed') ? 'passed' : 'failed',
  personal_data_collected: false,
  write_requests: 0,
  checks,
}
const privacyHits = scanReportPrivacy(report)
report.checks.push({ name: 'report-privacy-rescan', category: 'privacy', status: privacyHits.length ? 'failed' : 'passed', duration_ms: 0, details: { hits: privacyHits.length, labels: privacyHits } })
if (privacyHits.length) report.status = 'failed'
report.summary = {
  passed: report.checks.filter(check => check.status === 'passed').length,
  failed: report.checks.filter(check => check.status === 'failed').length,
  privacy_hits: privacyHits.length,
}

mkdirSync(join(siteRoot, 'dist'), { recursive: true })
const reportPath = join(siteRoot, 'dist', 'usability-regression-report.json')
writeFileSync(reportPath, JSON.stringify(report, null, 2) + '\n')
console.log(`${report.status === 'passed' ? 'PASS' : 'FAIL'} USAP3 P1-5：checks=${report.summary.passed}/${report.checks.length}；privacy_hits=${privacyHits.length}；write_requests=0；personal_data_collected=false`)
console.log('Boundary: 仅固定公域匿名 GET 与本地只读检查；失败只出报告，不自动修复、不部署；不替代长期成功率与真人任务验收。')
if (report.status !== 'passed') process.exitCode = 1
