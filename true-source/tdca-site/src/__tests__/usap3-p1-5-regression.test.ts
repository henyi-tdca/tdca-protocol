// USAP3-001 / P1-5：持续回归的结构、死链与隐私边界单元测试。
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { isPublicNcaId } from '../../scripts/openapi-live-reads.mjs'
import {
  CORE_ROUTES,
  PUBLIC_MANUALS,
  SANDBOX_READS,
  extractMarkdownLinks,
  inspectCoreHtml,
  resolveManualLink,
  scanReportPrivacy,
} from '../../scripts/usability-regression-lib.mjs'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '../..')
const validPage = () => `<!doctype html><html><head><title>测试页</title><meta name="description" content="用途"><link rel="canonical" href="https://tdca.com.cn/"></head><body><main><h1>测试页</h1><p data-usap0-p04-answer="purpose">用途</p><p data-usap0-p04-answer="who">谁可用</p><p data-usap0-p04-answer="next">下一步</p><p data-usap0-p04-answer="login">登录边界</p><p>${'公开说明正文。'.repeat(40)}</p></main></body></html>`

describe('USAP3 P1-5 核心页直出回归', () => {
  it('十条 P0 路由闭集不变，合规直出页通过', () => {
    expect(CORE_ROUTES).toEqual(['/', '/start', '/about', '/docs', '/help', '/channel', '/verify', '/use/upload', '/use/agent', '/delegation'])
    expect(inspectCoreHtml(validPage())).toEqual([])
  })

  it('空壳、缺 H1 与缺四问均 fail-closed', () => {
    const errors = inspectCoreHtml('<html><head><title>空壳</title></head><body><div id="root"></div></body></html>')
    expect(errors).toContain('仍是空 root')
    expect(errors).toContain('H1 不是恰一份')
    expect(errors.some(error => error.includes('四问标记'))).toBe(true)
  })
})

describe('USAP3 P1-5 手册死链回归', () => {
  it('提取并去重 Markdown 链接，忽略锚点和邮件链接', () => {
    const body = '![桌面](assets/a.svg) [移动](assets/a.svg) [正文](/docs) [锚点](#next) [邮件](mailto:invalid@example.com)'
    expect(extractMarkdownLinks(body)).toEqual(['assets/a.svg', '/docs'])
  })

  it('相对图片解析到手冊同源路径，站外或凭据 URL 拒绝自动放行', () => {
    expect(resolveManualLink('assets/demo-01-desktop.svg#step', 'public-user-guide-v1.md')).toBe('/manuals/assets/demo-01-desktop.svg')
    expect(() => resolveManualLink('https://example.com/dead-link', 'public-user-guide-v1.md')).toThrow('非同源')
    expect(() => resolveManualLink('https://name:value@tdca.com.cn/private', 'public-user-guide-v1.md')).toThrow('非同源')
  })

  it('三本公开手册与十二条示范图闭集稳定', () => {
    expect(PUBLIC_MANUALS).toHaveLength(3)
    for (const manual of PUBLIC_MANUALS) {
      const body = readFileSync(join(siteRoot, 'public/manuals', manual), 'utf8')
      expect(extractMarkdownLinks(body)).toHaveLength(4)
    }
  })
})

describe('USAP3 P1-5 隐私与沙盒边界', () => {
  it('版本、固定路由、状态和耗时报告隐私复扫零命中', () => {
    const report = { source_version: '811472094f544703a47a7b0c0f8008aee58967fb', results: [{ route: '/docs', status: 200, duration_ms: 31 }] }
    expect(scanReportPrivacy(report)).toEqual([])
  })

  it('任务正文、素材正文、凭据和个人信息字段即命中', () => {
    expect(scanReportPrivacy('{"condition_card":"synthetic"}')).toContain('private-field')
    expect(scanReportPrivacy('{"material_body":"synthetic"}')).toContain('private-field')
    expect(scanReportPrivacy('Authorization: Bearer abcdefgh12345678')).toContain('authorization-value')
    expect(scanReportPrivacy('person@example.com')).toContain('email-value')
  })

  it('NCA 动态路径只接受完整编号，拒绝状态词和水印', () => {
    expect(isPublicNcaId('NCA-WEB-b6766ba93421')).toBe(true)
    expect(isPublicNcaId('已存证')).toBe(false)
    expect(isPublicNcaId('sha256:043c17b2b51c6917ceb29d1ffc5566dd')).toBe(false)
  })

  it('沙盒关键链恰为三个既有匿名 GET，与 OpenAPI 真源一致', () => {
    expect(SANDBOX_READS).toEqual(['/api/v1/market-sim/chains', '/api/v1/sandbox/sea-status', '/api/v1/three-state/sandbox'])
    const spec = JSON.parse(readFileSync(join(siteRoot, 'public/openapi.json'), 'utf8'))
    expect(Object.keys(spec.paths).filter(path => /sandbox|market-sim/.test(path)).sort()).toEqual([...SANDBOX_READS].sort())
    for (const path of SANDBOX_READS) {
      expect(spec.paths[path].get).toBeDefined()
      expect(spec.paths[path].post).toBeUndefined()
    }
  })
})
