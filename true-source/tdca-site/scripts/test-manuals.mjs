import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const site = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const manuals = [
  { id: 'public', path: 'public/manuals/public-user-guide-v1.md', demos: ['DEMO-01', 'DEMO-02'] },
  { id: 'contracting', path: 'public/manuals/contracting-user-guide-v1.md', demos: ['DEMO-03', 'DEMO-04'] },
  { id: 'agent', path: 'public/manuals/agent-integration-guide-v1.md', demos: ['DEMO-05', 'DEMO-06'] },
  { id: 'private', path: 'docs/site/manuals/private/admin-ops-guide-v1.md', demos: ['DEMO-07', 'DEMO-08'] },
]
const allDemos = manuals.flatMap((manual) => manual.demos)
const texts = new Map()
let assertions = 0
const check = (condition, message) => {
  assertions += 1
  assert.ok(condition, message)
}
const text = (path) => {
  if (!texts.has(path)) texts.set(path, readFileSync(join(site, path), 'utf8'))
  return texts.get(path)
}

for (const manual of manuals) {
  const body = text(manual.path)
  check(!body.startsWith('\uFEFF'), `${manual.path}: must not contain BOM`)
  check(!body.includes('\r'), `${manual.path}: must use LF line endings`)
  for (const field of ['版本：', '适用站点版本：', '适用角色：', '最近实核：', '负责人：', '变更记录：']) {
    check(body.includes(field), `${manual.path}: missing metadata ${field}`)
  }
  check(body.includes('未') && /(人测|受试者|未使用生产|未向生产|未执行生产|未登录生产)/.test(body), `${manual.path}: missing unverified boundary`)
}

for (const demo of allDemos) {
  const owner = manuals.find((manual) => manual.demos.includes(demo))
  const heading = `## ${demo}　`
  const mainCount = manuals.reduce((count, manual) => count + text(manual.path).split(heading).length - 1, 0)
  check(mainCount === 1, `${demo}: expected exactly one main demonstration heading`)
  const body = text(owner.path)
  const start = body.indexOf(heading)
  const end = body.indexOf('\n---', start)
  const section = body.slice(start, end === -1 ? undefined : end)
  for (const stage of ['**目标**', '**前置**', '**步骤**', '**预期结果**', '**失败处理**', '**边界**']) {
    check(section.includes(stage), `${demo}: missing six-part stage ${stage}`)
  }
  for (const suffix of ['desktop', '390']) {
    const relative = `assets/${demo.toLowerCase()}-${suffix}.svg`
    check(section.includes(relative), `${demo}: missing ${suffix} image link`)
    const assetPath = join(dirname(join(site, owner.path)), relative)
    const svg = readFileSync(assetPath, 'utf8')
    const dimensions = suffix === '390' ? ['width="390"', 'height="844"', 'viewBox="0 0 390 844"'] : ['width="1440"', 'height="900"', 'viewBox="0 0 1440 900"']
    for (const dimension of dimensions) check(svg.includes(dimension), `${demo}/${suffix}: wrong ${dimension}`)
    check(svg.includes('合成演练｜界面示意，非生产截图'), `${demo}/${suffix}: missing synthetic marker`)
    check(!svg.startsWith('\uFEFF') && !svg.includes('\r'), `${demo}/${suffix}: BOM or CR found`)
  }
  check(section.includes('```'), `${demo}: missing copyable non-sensitive example`)
  check(section.includes('未') && section.includes('合成'), `${demo}: missing synthetic/unverified result boundary`)
}

for (const manual of manuals.filter((entry) => entry.id !== 'private')) {
  const body = text(manual.path)
  for (const forbidden of ['docs/site/manuals/private/', 'admin-ops-guide', '.atomgit-token', 'tdca-cloud-deploy', 'BEGIN PRIVATE KEY', 'AKIA']) {
    check(!body.includes(forbidden), `${manual.path}: private/credential material leaked: ${forbidden}`)
  }
}

const publicAssets = readdirSync(join(site, 'public/manuals/assets')).filter((name) => name.endsWith('.svg'))
const privateAssets = readdirSync(join(site, 'docs/site/manuals/private/assets')).filter((name) => name.endsWith('.svg'))
check(publicAssets.length === 12, `expected 12 public SVG assets, got ${publicAssets.length}`)
check(privateAssets.length === 4, `expected 4 private SVG assets, got ${privateAssets.length}`)
const index = JSON.parse(text('docs/site/manual-index.json'))
check(index.manuals.length === 4, 'manual index: expected four manuals')
check(index.demos.length === 8, 'manual index: expected eight demos')
check(new Set(index.demos.map((demo) => demo.id)).size === 8, 'manual index: demo ids not unique')
for (const demo of index.demos) {
  const owner = manuals.find((manual) => manual.id === demo.manual)
  check(Boolean(owner), `${demo.id}: unknown owner manual`)
  check(owner.demos.includes(demo.id), `${demo.id}: wrong owner manual`)
}

console.log(`PASS manuals=4 demos=8 svg=16 six-part-sections=48 metadata=24 assertions=${assertions}`)
console.log('Boundary: static/manual checks only; no external human test, production login/write, deployment or server idempotency claim.')
