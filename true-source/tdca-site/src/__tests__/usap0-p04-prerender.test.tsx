// USAP0-001 / P0-4：十路由静态直出闭集与公开边界回归。
import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { USAP0_P04_PAGES, renderFullStatic, renderGuidance } from '../../scripts/usap0-p04-pages.mjs'

const siteRoot = process.cwd().replace(/\\/g, '/').replace(/\/$/, '')
const prerenderSrc = readFileSync(`${siteRoot}/scripts/prerender-routes.mjs`, 'utf-8')
const buildSrc = readFileSync(`${siteRoot}/scripts/usap0-p04-prerender.mjs`, 'utf-8')
const appSrc = readFileSync(`${siteRoot}/src/App.tsx`, 'utf-8')
const pageMeta = JSON.parse(readFileSync(`${siteRoot}/src/pages/page-meta.json`, 'utf-8'))

describe('USAP0-001 / P0-4 十路由直出', () => {
  it('闭集恰十条且顺序锁定：七条补指引、三条完整正文', () => {
    expect(USAP0_P04_PAGES.map((page) => page.route)).toEqual([
      '/', '/start', '/about', '/docs', '/help', '/channel', '/verify',
      '/use/upload', '/use/agent', '/delegation',
    ])
    expect(new Set(USAP0_P04_PAGES.map((page) => page.route)).size).toBe(10)
    expect(USAP0_P04_PAGES.filter((page) => page.mode === 'guide')).toHaveLength(7)
    expect(USAP0_P04_PAGES.filter((page) => page.mode === 'full').map((page) => page.route)).toEqual([
      '/use/upload', '/use/agent', '/delegation',
    ])
  })

  it('七条既有 SHELL52 正文只增 H2 四问指引，不增 H1', () => {
    for (const page of USAP0_P04_PAGES.filter((item) => item.mode === 'guide')) {
      const fragment = renderGuidance(page)
      expect(fragment).not.toMatch(/<h1\b/)
      expect(fragment.match(/<h2>/g)).toHaveLength(1)
      for (const answer of ['who', 'next', 'login']) {
        expect(fragment).toContain(`data-usap0-p04-answer="${answer}"`)
      }
      expect(fragment).toContain('谁可用：')
      expect(fragment).toContain('下一步：')
      expect(fragment).toContain('哪些须登录：')
    }
  })

  it('三条空 root 页完整直出唯一 H1、用途句、前置条件、顺序与四问', () => {
    for (const page of USAP0_P04_PAGES.filter((item) => item.mode === 'full')) {
      const fragment = renderFullStatic(page, '测试唯一题名', '测试用途句，说明本页公开能力。')
      expect(fragment.match(/<h1>/g)).toHaveLength(1)
      expect(fragment).toContain('用途：')
      expect(fragment).toContain('前置条件与公开说明')
      expect(fragment).toContain('办理顺序')
      expect(fragment).toContain('公开边界')
      for (const answer of ['purpose', 'who', 'next', 'login']) {
        expect(fragment.match(new RegExp(`data-usap0-p04-answer="${answer}"`, 'g'))).toHaveLength(1)
      }
      expect(fragment).not.toMatch(/<(?:form|input|button|textarea|select)\b/i)
      expect(fragment).toContain('无脚本时')
    }
  })

  it('use 两页沿用 page-meta 题名用途与登录权限；代办页不复制候裁期限断言', () => {
    for (const route of ['/use/upload', '/use/agent']) {
      const row = pageMeta.find((item) => item.path === route)
      const def = USAP0_P04_PAGES.find((item) => item.route === route)
      expect(def?.metaSource).toBe('page-meta')
      expect(row?.title).toBeTruthy()
      expect(row?.description).toBeTruthy()
      expect(row?.permission).toContain('登录 DID')
    }
    const delegation = USAP0_P04_PAGES.find((item) => item.route === '/delegation')
    expect(delegation?.metaSource).toBe('existing-head')
    expect(renderFullStatic(delegation, '智能体代办 · 条件判读入口', '公开说明')).not.toContain('过期自动失效')
    expect(renderFullStatic(delegation, '智能体代办 · 条件判读入口', '公开说明')).toContain('本人条件卡')
  })

  it('构建链在 SHELL52 后执行，保留 71 条 sitemap 对账且不改 App 路由', () => {
    expect(prerenderSrc).toContain("await import('./shell52-pages-prerender.mjs')")
    expect(prerenderSrc).toContain("await import('./usap0-p04-prerender.mjs')")
    expect(prerenderSrc.indexOf("await import('./shell52-pages-prerender.mjs')")).toBeLessThan(prerenderSrc.indexOf("await import('./usap0-p04-prerender.mjs')"))
    expect(prerenderSrc).toContain('SITEMAP_ROUTES.length !== 71')
    for (const route of ['/use/upload', '/use/agent', '/delegation']) {
      expect(appSrc.match(new RegExp(`path="${route}"`, 'g'))).toHaveLength(1)
    }
  })

  it('构建器带唯一性、四问、私域扫描、200 KB、manifest 与全功前写盘硬门槛', () => {
    expect(buildSrc).toContain('H1 数')
    expect(buildSrc).toContain('直出标题不是恰一份')
    expect(buildSrc).toContain('四问标记')
    expect(buildSrc).toContain('私域／净面扫描命中')
    expect(buildSrc).toContain('超 200 KB')
    expect(buildSrc).toContain('十页均未写盘')
    expect(buildSrc).toContain('manifest.usap0_p04')
    expect(buildSrc.indexOf('if (errors.length)')).toBeLessThan(buildSrc.indexOf('for (const item of staged)'))
  })
})
