// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: PAGESTATIC-001（L1SI249）两页真静态化构建对账
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI249-PAGESTATIC-001 §三/§四
//   ① 两页清单恰为 /formal 与 /negativespace（⛔ 两页以外夹带）
//   ② 两页已入 sitemap 与头壳清单（真静态化 ⛔ 新增公开面）
//   ③ 数据源为在册匿名机读面（⛔ 私域、⛔ 登录面）
// =============================================================================
import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { PAGESTATIC_PAGES } from '../../scripts/pagestatic-pages.mjs'

const repoRoot = process.cwd().replace(/\\/g, '/').replace(/\/true-source\/tdca-site\/?$/, '/')
const prerenderSrc = readFileSync(repoRoot + 'true-source/tdca-site/scripts/prerender-routes.mjs', 'utf-8')
const sitemap = readFileSync(repoRoot + 'deploy/ops-files/public-static/sitemap.xml', 'utf-8')

describe('PAGESTATIC-001 两页真静态化清单', () => {
  it('清单恰两页：/formal 与 /negativespace（⛔ 夹带）', () => {
    expect(PAGESTATIC_PAGES.map((p) => p.route).sort()).toEqual(['/formal', '/negativespace'])
  })

  it('两页数据源＝在册匿名机读面（⛔ 登录面 conclusion/list、⛔ 私域）', () => {
    const apis = PAGESTATIC_PAGES.map((p) => p.api).sort()
    expect(apis).toEqual(['/api/v1/formal/conclusion/catalog', '/api/v1/three-state/negative-space'])
    expect(prerenderSrc).not.toContain('/api/v1/formal/conclusion/list')
  })

  it('两页各带用途句（令 §四 判据②）', () => {
    for (const p of PAGESTATIC_PAGES) expect(p.purposeLine.length).toBeGreaterThan(10)
  })

  it('两页已入 sitemap 与头壳 SITEMAP_ROUTES（⛔ 新增公开面）', () => {
    for (const p of PAGESTATIC_PAGES) {
      expect(sitemap).toContain(`<loc>https://tdca.com.cn${p.route}</loc>`)
      expect(prerenderSrc).toContain(`'${p.route}'`)
    }
  })

  it('fail-closed 对账锚点在档（格数 15／条数对齐／敏感扫描）', () => {
    expect(prerenderSrc).toContain('!== 15')
    expect(prerenderSrc).toContain('页级静态化失败')
    expect(prerenderSrc).toContain('s3Scan(page, pg.route)')
  })
})
