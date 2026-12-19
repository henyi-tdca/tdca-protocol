// =============================================================================
// TDCA 制度水印
// 制度基线 · 运行态观测区块测试（六块齐 / 状态由接口数据驱动 / fail-closed / 三时点分离）
// =============================================================================
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { OverviewPage } from '@/pages/Overview'

vi.mock('cytoscape', () => {
  const fakeNode = () => ({ position: () => ({ x: 10, y: 10 }), id: () => 'n' })
  const fakeCore = {
    nodes: () => [fakeNode()],
    elements: () => ({ boundingBox: () => ({ x1: 0, y1: 0, x2: 100, y2: 100 }), nodes: () => [fakeNode()] }),
    ready: (cb: () => void) => cb(),
    destroy: () => {},
  }
  return { default: () => fakeCore }
})

function envelope(payload: unknown, dataNature: 'real' | 'simulated' = 'real') {
  return { data: payload, nca_watermark: 'sha256:test', ts: '2026-12-19T14:00:00Z', data_nature: dataNature }
}

const OVERVIEW_DATA = {
  total_deliveries: 128,
  total_tax_settled: '205.00',
  avg_latency_ms: 5.2,
  total_fused: 3,
  total_fail_closed: 7,
  tax_rates: { dispatch_tax: 0.02, royalty: 0.075, transaction_fee: 0.0075 },
  theta: 0.65,
  phi: 0.5,
  system: 'ECOCOG FROZEN',
}

function govPayload(overrides: Record<string, unknown> = {}) {
  return {
    as_of: '2026-12-19',
    generated_at: '2026-12-19T22:45:10+08:00',
    projection_built_at: '2026-12-19T22:17:54+08:00',
    data_nature: 'real',
    data_nature_note: '基线台账事实为真实读取投影；运行读数口径另见 runtime.data_nature。',
    baseline: {
      id: 'TDCA-BASELINE', name: '制度新基线', version: 'V2.1', effective_at: '2026-12-19',
      status: 'ACTIVE', status_label: '现行有效', fail_closed: false,
      status_reasons: ['今日 2026-12-19 未逾复审到期日 2027-01-05', '基线载柱 V2.1 与现行柱 V2.1 一致'],
      next_review: '2027-01-05', signed: true, digest: 'sha256:F6928C55615DA649', as_of: '2026-12-19',
    },
    pillar: {
      id: 'TDCA-STD-INSTITUTION-GOVERNANCE-001', version: 'V2.1', effective_at: '2026-12-05',
      current: true, baseline_pillar_version: 'V2.1', signed: true,
    },
    members: [
      { id: 'TDCA-STD-INSTITUTION-GOVERNANCE-001', name: '制度治理规范', role: '柱', version: 'V2.1', file_version: 'V2.1', effective: '2026-12-05', status: '现行', public: false },
      { id: 'TDCA-LIST-PROJECT-INSTITUTION-001', name: '工程—制度配对', role: '成员', version: 'COMPILED', file_version: 'V1.0-COMPILED', effective: '2026-09-19', status: '维持', public: false },
    ],
    counts: { current: 35, retired: null, pending: 1, name_conflicts: null },
    counts_meta: { ledger_version: 'V1.0', ledger_as_of: '2026-11-22', ledger_rows: 36, scope: '现行性登记台账在登行（非制度本体全量分母）', retired_note: '现行性台账未设退役状态栏', name_conflicts_note: '未设同名冲突栏' },
    last_check: { at: '2026-12-19', result: '上次对表日 2026-12-19；台账时点 2026-11-22', overdue_days: 0, days_since_last_check: 0, ledger_as_of: '2026-11-22' },
    triggers_hit: [],
    triggers: {
      'TR-1': { hit: null, basis: '分母未建立' },
      'TR-2': { hit: false, basis: '成员生效日晚于上次对表日 0 件' },
      'TR-3': { hit: false, basis: '公告 0 条' },
    },
    cycle_rule: { mode: '月度＋三触发', as_of: '2026-12-03' },
    readings: { inflation: null, ossification: 0, failure: null },
    readings_note: { inflation: '膨胀读数未建立', ossification: '距上次对表自然日数', failure: '失效读数未建立' },
    runtime: { deliveries: 128, tax_settled: '205.00', fused: 3, fail_closed: 7, theta: 0.65, data_nature: 'simulated' },
    provenance: {
      baseline: { as_of: '2026-12-19', source: '基线投影', endpoint: '/api/v1/governance/baseline' },
      runtime: { as_of: '2026-12-19T22:45:10+08:00', source: '运行快照', endpoint: '/api/v1/system/overview' },
    },
    can_prove: ['可核基线版本与摘要', '可核状态算法'],
    cannot_prove: ['未建立项不以 0 冒充', '件数不等于健康度'],
    sources: [{ label: '现行性登记台账（在登行口径）', sha256_16: '6C6ACCAC79AD3AA0', as_of: '2026-11-22', nca_registered: null }],
    ...overrides,
  }
}

function mockBoth(opts: { gov?: unknown; govFail?: boolean; allFail?: boolean } = {}) {
  const fn = vi.fn(async (url: string) => {
    if (opts.allFail) throw new Error('network down')
    if (url.includes('/api/v1/system/overview')) {
      return { ok: true, status: 200, json: async () => envelope(OVERVIEW_DATA, 'simulated') } as Response
    }
    if (url.includes('/api/v1/governance/baseline')) {
      if (opts.govFail) throw new Error('baseline unavailable')
      return { ok: true, status: 200, json: async () => envelope(opts.gov ?? govPayload(), 'real') } as Response
    }
    throw new Error(`unexpected url ${url}`)
  })
  vi.stubGlobal('fetch', fn)
  return fn
}

const SIX_IDS = [
  'gb-block-headline', 'gb-block-members', 'gb-block-readings',
  'gb-block-checks', 'gb-block-runtime', 'gb-block-boundary',
]

beforeEach(() => {
  localStorage.clear()
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('/overview 制度基线 · 运行态观测六块', () => {
  it('ACTIVE：六块齐、as_of 与 generated_at 分开、未建立不以 0 冒充、运行口径 simulated 透传', async () => {
    mockBoth()
    const { container } = render(<MemoryRouter><OverviewPage /></MemoryRouter>)
    await waitFor(() => {
      expect(screen.getByTestId('gb-status-badge').textContent).toContain('现行有效')
    })
    for (const id of SIX_IDS) expect(screen.getByTestId(id)).toBeTruthy()
    expect(screen.getByTestId('gov-baseline-section').getAttribute('data-status')).toBe('ACTIVE')
    expect(screen.getByTestId('gb-as-of').textContent).toBe('2026-12-19')
    expect(screen.getByTestId('gb-generated-at').textContent).toBe('2026-12-19T22:45:10+08:00')
    expect(screen.getByTestId('gb-data-nature').textContent).toBe('real')
    expect(screen.getByTestId('gb-reading-inflation').textContent).toContain('未建立')
    expect(screen.getByTestId('gb-reading-failure').textContent).toContain('未建立')
    expect(screen.getByTestId('gb-reading-ossification').textContent).toContain('0 天')
    expect(screen.getByTestId('gb-counts-row').textContent).toContain('退役计数：未建立')
    expect(screen.getByTestId('gb-counts-row').textContent).toContain('同名冲突：未建立')
    expect(screen.getByTestId('gb-counts-row').textContent).toContain('现行在登：35')
    expect(screen.getByTestId('gb-runtime-nature').textContent).toBe('simulated')
    expect(screen.getByTestId('gb-runtime-nature').parentElement?.querySelector('[data-testid="simulated-badge"]')).toBeTruthy()
    expect(screen.getByTestId('gb-can-prove').textContent).toContain('可核基线版本与摘要')
    expect(screen.getByTestId('gb-cannot-prove').textContent).toContain('件数不等于健康度')
    expect(container.textContent).not.toContain('100%')
    // 无交易入口、无排行：区块内链接全部为 /api/ 只读来源链接
    const section = screen.getByTestId('gov-baseline-section')
    const hrefs = Array.from(section.querySelectorAll('a')).map((a) => a.getAttribute('href') || '')
    expect(hrefs.length).toBeGreaterThan(0)
    for (const h of hrefs) expect(h.startsWith('/api/')).toBe(true)
  })

  it('EXPIRED 由接口数据驱动显红（不挂绿）', async () => {
    mockBoth({ gov: govPayload({ baseline: { ...govPayload().baseline, status: 'EXPIRED', status_label: '失效／红' } }) })
    render(<MemoryRouter><OverviewPage /></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('gb-status-badge').textContent).toContain('失效／红'))
    const badge = screen.getByTestId('gb-status-badge')
    expect(badge.className).toContain('bg-red-50')
    expect(badge.className).not.toContain('bg-green-50')
    expect(screen.getByTestId('gov-baseline-section').getAttribute('data-status')).toBe('EXPIRED')
  })

  it('UNESTABLISHED 缺数据显示未建立／未对表、fail-closed 且非绿', async () => {
    const base = govPayload()
    mockBoth({
      gov: govPayload({
        baseline: { ...base.baseline, status: 'UNESTABLISHED', status_label: '未建立／未对表', fail_closed: true, next_review: null },
        pillar: { ...base.pillar, current: null },
        counts: { current: null, retired: null, pending: null, name_conflicts: null },
        last_check: { ...base.last_check, at: null, overdue_days: null, result: '未对表' },
      }),
    })
    render(<MemoryRouter><OverviewPage /></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('gb-status-badge').textContent).toContain('未建立／未对表'))
    const badge = screen.getByTestId('gb-status-badge')
    expect(badge.textContent).toContain('[fail-closed]')
    expect(badge.className).not.toContain('bg-green-50')
    expect(screen.getByTestId('gb-counts-row').textContent).toContain('现行在登：未建立')
    expect(screen.getByTestId('gb-counts-row').textContent).not.toContain('现行在登：0')
  })

  it('基线接口单独失败不影响首页 KPI，且六块仍 fail-closed 渲染', async () => {
    mockBoth({ govFail: true })
    render(<MemoryRouter><OverviewPage /></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('home-kpi')).toBeTruthy())
    await waitFor(() => expect(screen.getByTestId('gov-baseline-section').getAttribute('data-fail-closed')).toBe('true'))
    for (const id of SIX_IDS) expect(screen.getByTestId(id).textContent).toContain('未建立')
  })

  it('全站接口失败：首页 fail-closed 与基线六块均不崩溃、不显假绿假 0', async () => {
    mockBoth({ allFail: true })
    render(<MemoryRouter><OverviewPage /></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('home-fail-closed')).toBeTruthy())
    await waitFor(() => expect(screen.getByTestId('gov-baseline-section').getAttribute('data-fail-closed')).toBe('true'))
    for (const id of SIX_IDS) {
      expect(screen.getByTestId(id)).toBeTruthy()
      expect(screen.getByTestId(id).textContent).toContain('[fail-closed]')
    }
  })
})
