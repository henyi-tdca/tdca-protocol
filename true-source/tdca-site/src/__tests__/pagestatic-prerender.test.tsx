// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: PAGESTATIC-001（L1SI249）＋PAGESTATIC2-001（L1SI249）＋PAGEGROUP3-001（L1SI250）＋PAGEGROUP4-001（L1SI257）真静态化构建对账
// 约束矩阵: PAGESTATIC-001 §三/§四 ｜ PAGESTATIC2-001 §二（/status 只许入五项）
//   ｜ PAGEGROUP3-001 §一（三页数据源＝在册匿名机读面·slug 自编码·simulated 随文标注）
//   ｜ PAGEGROUP4-001 §二（四页数据源＝在册匿名机读面·/library 按族报计数呈现·⛔ 以列表接口 0 代族报）
//   ① 清单十页恰为前两组＋组三＋组四（⛔ 六页以外夹带）② 各页已入 sitemap 与头壳清单（⛔ 新增公开面）
//   ③ 数据源为在册匿名机读面（⛔ 私域、⛔ 登录面）④ /node-net ⛔ 依赖 dual-channel 表值（slug 写死自编码）
// =============================================================================
import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { PAGESTATIC_PAGES } from '../../scripts/pagestatic-pages.mjs'
import PAGE_META from '@/pages/page-meta.json'

const repoRoot = process.cwd().replace(/\\/g, '/').replace(/\/true-source\/tdca-site\/?$/, '/')
const prerenderSrc = readFileSync(repoRoot + 'true-source/tdca-site/scripts/prerender-routes.mjs', 'utf-8')
const sitemap = readFileSync(repoRoot + 'deploy/ops-files/public-static/sitemap.xml', 'utf-8')

describe('PAGESTATIC-001/PAGESTATIC2-001/PAGEGROUP3-001/PAGEGROUP4-001 十页真静态化清单', () => {
  it('清单恰十页：前三组六页＋组四 /dual-channel /announcements /docs/regulation /library（⛔ 夹带）', () => {
    expect(PAGESTATIC_PAGES.map((p) => p.route).sort()).toEqual(
      ['/acceptance', '/announcements', '/docs/regulation', '/dual-channel', '/formal', '/library',
       '/market-sim', '/negativespace', '/node-net', '/status'])
  })

  it('十页数据源＝在册匿名机读面（⛔ 登录面 conclusion/list、⛔ 私域）', () => {
    const apis = PAGESTATIC_PAGES.map((p) => p.api).sort()
    expect(apis).toEqual([
      '/api/public/docs/regulation',
      '/api/public/docs/regulation/%E4%B8%9A%E5%8A%A1%E7%AB%AF%E8%8A%82%E7%82%B9%E6%8E%A5%E5%85%A5%E4%B8%8E%E5%90%8C%E6%9E%84%E5%A5%91%E7%BA%A6%E6%9D%A1%E4%BE%8B%EF%BC%88%E6%9C%BA%E8%AF%BB%E7%89%88%C2%B7%E5%AF%B9%E5%A4%96%E5%85%AC%E5%BC%80%E7%89%88%C2%B7V1.0%EF%BC%89',
      '/api/v1/acceptance/verdicts',
      '/api/v1/announcements/list',
      '/api/v1/dual-channel',
      '/api/v1/formal/conclusion/catalog',
      '/api/v1/health',
      '/api/v1/library/families',
      '/api/v1/market-sim/chains',
      '/api/v1/three-state/negative-space',
    ])
    expect(prerenderSrc).not.toContain('/api/v1/formal/conclusion/list')
  })

  it('/node-net 之 slug 自编码入清单（⛔ 依赖 dual-channel 表值——说明括注剥离另案在册，不等它）', () => {
    const nn = PAGESTATIC_PAGES.find((p) => p.route === '/node-net')
    expect(nn?.api).toContain('/api/public/docs/regulation/%')
    expect(nn?.api).not.toContain('（')
    expect(decodeURIComponent(nn?.api ?? '')).toContain('业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）')
  })

  it('market-sim 之 simulated 随文标注锚点在档（硬约束）', () => {
    expect(prerenderSrc).toContain('全链 SIMULATED')
    expect(prerenderSrc).toContain('mk.simulated !== true')
  })

  it('/library 按族报计数呈现锚点在档（组四硬判据：adapt「族报 18／库列表 0」⛔ 以列表接口 0 代族报）', () => {
    expect(prerenderSrc).toContain('族报计数：')
    expect(prerenderSrc).toContain('lf.items.length !== lf.total')
    for (const p of PAGESTATIC_PAGES.filter((x) => x.kind === 'libraryfamilies')) {
      expect(p.api).toBe('/api/v1/library/families')
    }
  })

  it('十页各带用途句（令 §四 判据②）', () => {
    for (const p of PAGESTATIC_PAGES) expect(p.purposeLine.length).toBeGreaterThan(10)
  })

  it('十页已入 sitemap 与头壳 SITEMAP_ROUTES（⛔ 新增公开面；组四四页系既有头壳真静态化）', () => {
    expect(PAGE_META).toHaveLength(40)
    expect(prerenderSrc).toContain('src/pages/page-meta.json')
    for (const p of PAGESTATIC_PAGES) {
      expect(sitemap).toContain(`<loc>https://tdca.com.cn${p.route}</loc>`)
      expect(prerenderSrc).toContain(`'${p.route}'`)
    }
  })

  it('fail-closed 对账锚点在档（格数 15／条数对齐／条例 23 条与 id 连续／组四四页条数件数族数／敏感扫描）', () => {
    expect(prerenderSrc).toContain('!== 15')
    expect(prerenderSrc).toContain('页级静态化失败')
    expect(prerenderSrc).toContain('s3Scan(page, pg.route)')
    expect(prerenderSrc).toContain('!== 23')
    expect(prerenderSrc).toContain('node-net 条文 id 不连续')
    expect(prerenderSrc).toContain('acceptance 条数')
    expect(prerenderSrc).toContain('market-sim 条数')
    expect(prerenderSrc).toContain('dual-channel 缺字段')
    expect(prerenderSrc).toContain('announcements 条数')
    expect(prerenderSrc).toContain('docs/regulation 件数')
    expect(prerenderSrc).toContain('library 族数')
  })
})
