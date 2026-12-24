// 合规检查公开查询面测试（CCHKAPP-OUT-001）
// 覆盖：14 行规则表、正式免责句与「检查不等于裁定」、八项判定口径、报告回指与三步哈希说明、
// 完整 App 壳下路由可达且无沙盒标识/六标键、数据源失败 fail-soft 不展示猜测结果、路由与 sitemap 对账。
import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { readFileSync } from 'node:fs'
import App from '../App'
import { CchkPublicPage } from '../pages/CchkPublicPage'
import PAGE_META from '../pages/page-meta.json'
import {
  CCHK_DISCLAIMER, CCHK_NOT_VERDICT, CCHK_FORMAL_FACE_NOTE, CCHK_RATE_LIMIT_TEXT,
  CCHK_AUTH_NOTES, CCHK_SEMANTICS, CCHK_STATES, CCHK_ON_FAIL, CCHK_VERIFY_NOTES,
  CCHK_AS_OF_NOTE, CCHK_TRACEABILITY_NOTE, CCHK_HASH_STEPS, CCHK_RINGS,
} from '../lib/cchkPublicCopy.mjs'

vi.mock('@/lib/TopologyEngine', () => ({
  TopologyEngine: () => null,
  hashAgentId: (s: string) => `h-${s}`,
}))

const repoRoot = process.cwd().replace(/\\/g, '/').replace(/\/true-source\/tdca-site\/?$/, '/')
const mdText = readFileSync(repoRoot + 'docs/regulations/合规规则包规则索引（compliance-core·v0.3.0）.md', 'utf-8')

const R_KEYS = ['rule_id', 'title', 'law_source', 'article', 'version', 'verification_level', 'on_fail', 'owner', 'element_class', 'law_layer', 'applies_to'] as const
const fixtureRules = mdText.split(/\r?\n/)
  .filter((l) => l.startsWith('| CCHK-') && l.endsWith('|'))
  .map((l) => {
    const cells = l.slice(1, -1).split('|').map((s) => s.trim())
    const base = Object.fromEntries(R_KEYS.map((k, i) => [k, cells[i]])) as Record<string, string>
    return {
      ...base,
      rule_api: `/api/public/cchk/rules/${base.rule_id}`,
      source_doc_url: '/api/public/docs/regulation/doc',
      source_doc_page: '/docs/regulation/doc',
    }
  })

const digest = 'sha256:57007c7d07a1ee5ffc98b08f723a1cbc4242514069a3e4a99b693a79dcf43427'
const basePayload = {
  pack: 'compliance-core',
  rule_pack_version: '0.3.0',
  pack_status: 'frozen-effective',
  rule_count: fixtureRules.length,
  digest,
  source: {
    family: 'regulation', doc_filename: '合规规则包规则索引（compliance-core·v0.3.0）.md',
    doc_slug: '合规规则包规则索引（compliance-core·v0.3.0）',
    doc_sha256: 'a'.repeat(64), doc_sha256_16: '3131A0E9071FDF2F',
    doc_api_url: '/api/public/docs/regulation/doc', doc_page_url: '/docs/regulation/doc',
  },
  disclaimer: CCHK_DISCLAIMER,
  check_not_verdict: CCHK_NOT_VERDICT,
  formal_face_note: CCHK_FORMAL_FACE_NOTE,
  rate_limit: { limit_per_minute: 60, window_seconds: 60, scope: 'scope', over_limit_status: 429, text: CCHK_RATE_LIMIT_TEXT },
}

const rulesPayload = {
  ...basePayload, online_check: false, auth: '匿名只读',
  endpoint_paths: ['/api/public/cchk/rules', '/api/public/cchk/check-result-spec'],
  rules: fixtureRules,
}

const specPayload = {
  ...basePayload, online_check: false,
  semantics: CCHK_SEMANTICS, states: CCHK_STATES, on_fail_levels: CCHK_ON_FAIL,
  on_fail_counts: { yellow: 12, red: 2 }, verification_level_counts: { mirror: 7, verified: 7 },
  verification_notes: CCHK_VERIFY_NOTES, rings: CCHK_RINGS,
  auth_boundary: { principle: '鉴权三分：读、写、签分离', notes: CCHK_AUTH_NOTES, anonymous_read: true, write_route_defined: false },
  report_spec: {
    report_schema_version: 'cchk-report/0.3', disclaimer: CCHK_DISCLAIMER, check_not_verdict: CCHK_NOT_VERDICT,
    as_of_note: CCHK_AS_OF_NOTE,
    header_fields: [{ name: 'report_sha256', meaning: '报告完整性摘要' }],
    result_fields: [{ name: 'rule', meaning: '规则号：凭此值回指条文与法源' }],
    coverage_fields: [{ name: 'coverage', meaning: '覆盖环数比，分母恒为 14' }],
    visibility_levels: [{ level: 'L0', audience: '任意第三方', content: '结论与哈希' }],
    traceability: CCHK_TRACEABILITY_NOTE, traceability_template: '/api/public/cchk/rules/{rule_id}',
    traceability_example_url: '/api/public/cchk/rules/CCHK-CON-001',
    hash_verify_steps: CCHK_HASH_STEPS,
    uncovered_note: '未覆盖是一等状态', boundary_note: '不匿名在线接收个案检查材料',
  },
}

function stubOkFetch() {
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input)
    if (url.includes('/api/public/cchk/check-result-spec')) {
      return { ok: true, status: 200, json: async () => specPayload } as Response
    }
    if (url.includes('/api/public/cchk/rules')) {
      return { ok: true, status: 200, json: async () => rulesPayload } as Response
    }
    return { ok: true, status: 200, json: async () => ({ items: [], count: 0, total: 0, status: 'ok' }) } as Response
  }))
}

function assertCleanDom(html: string) {
  expect(html.toLowerCase()).not.toContain('simulated')
  expect(html).not.toContain('⛔')
  expect(html).not.toContain('演习·业务模拟')
  for (const k of ['institution_nature', 'business_nature', 'legal_effect', 'external_subject', 'external_verification', 'ownership_truth']) {
    expect(html).not.toContain(k)
  }
  for (const tok of ['TDCA-', 'GSEQ', 'L1SI', 'MOU', '价格', '定价', '收费', '资费', '档位', '付费', '分成', '¥', '￥']) {
    expect(html).not.toContain(tok)
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('CCHKAPP-OUT-001 合规检查公开查询面', () => {
  it('页面组件渲染 14 行 11 列、正式免责句、八项口径与报告说明，且无沙盒标识与内部编号', async () => {
    stubOkFetch()
    const { container } = render(<CchkPublicPage />)
    await waitFor(() => expect(screen.getAllByTestId('cchk-rule-row')).toHaveLength(14))
    expect(screen.getByTestId('cchk-rule-count').textContent).toContain('14 条')
    expect(screen.getByTestId('cchk-disclaimer').textContent).toBe(CCHK_DISCLAIMER)
    expect(screen.getByTestId('cchk-not-verdict').textContent).toContain('检查不等于裁定')
    expect(screen.getAllByTestId('cchk-semantics-item')).toHaveLength(8)
    const firstRowCells = screen.getAllByTestId('cchk-rule-row')[0].querySelectorAll('td')
    expect(firstRowCells).toHaveLength(11)
    expect(screen.getByTestId('cchk-section-report').textContent).toContain('report_sha256')
    expect(screen.getByTestId('cchk-section-report').textContent).toContain('三步')
    expect(screen.getByTestId('cchk-section-report').textContent).toContain(CCHK_HASH_STEPS[1])
    expect(screen.queryByTestId('simulated-badge')).toBeNull()
    assertCleanDom(container.innerHTML)
    // 与页面显示的规则号可点指向单条规则只读接口
    const link = screen.getByText('CCHK-CON-001').closest('a')
    expect(link?.getAttribute('href')).toBe('/api/public/cchk/rules/CCHK-CON-001')
  })

  it('完整 App 壳内 /cchk 路由可达且整壳无沙盒标识', async () => {
    stubOkFetch()
    const { container } = render(
      <MemoryRouter initialEntries={['/cchk']}>
        <App />
      </MemoryRouter>,
    )
    await waitFor(() => expect(screen.queryByTestId('route-loading')).toBeNull(), { timeout: 10000 })
    await waitFor(() => expect(screen.getAllByTestId('cchk-rule-row')).toHaveLength(14))
    expect(screen.getByRole('heading', { name: '合规检查公开查询' })).toBeInTheDocument()
    expect(screen.queryByTestId('simulated-badge')).toBeNull()
    assertCleanDom(container.innerHTML)
  }, 20000)

  it('接口不可用时 fail-soft 提示且不渲染任何猜测规则行', async () => {
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.includes('/api/public/cchk/')) return { ok: false, status: 503, json: async () => ({ detail: 'x' }) } as Response
      return { ok: true, status: 200, json: async () => ({ items: [], count: 0, status: 'ok' }) } as Response
    }))
    render(<CchkPublicPage />)
    await waitFor(() => expect(screen.getByTestId('cchk-error')).toBeInTheDocument())
    expect(screen.queryByTestId('cchk-rules-table')).toBeNull()
    expect(screen.queryByText('CCHK-CON-001')).toBeNull()
    expect(screen.getByTestId('cchk-disclaimer').textContent).toBe(CCHK_DISCLAIMER)
  })

  it('路由表、sitemap 与预渲染清单对账（各仅新增一次 /cchk）', () => {
    expect(PAGE_META).toHaveLength(40)
    const appSrc = readFileSync(repoRoot + 'true-source/tdca-site/src/App.tsx', 'utf-8')
    expect(appSrc.split('<Route path="/cchk" element={<CchkPublicPage />} />')).toHaveLength(2)
    const sitemap = readFileSync(repoRoot + 'deploy/ops-files/public-static/sitemap.xml', 'utf-8')
    expect(sitemap.split('<loc>https://tdca.com.cn/cchk</loc>')).toHaveLength(2)
    const prerenderSrc = readFileSync(repoRoot + 'true-source/tdca-site/scripts/prerender-routes.mjs', 'utf-8')
    expect(prerenderSrc).toContain("'/cchk'")
  })
})
