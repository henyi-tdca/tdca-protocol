// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: F1 页面接线测试（审计透明，拆自 pages-f1）
// 约束矩阵: FRAMEWORK-001 §四 + A-7 契约
// 拆搬说明：旧 pages-f1.test.tsx 按页拆为 8 件，本件为审计透明 1 用例，字句未改。
// =============================================================================
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import { AuditPage } from '@/pages/AuditPage'

function envelope(payload: unknown) {
  return { data: payload, nca_watermark: 'sha256:test', ts: '2026-08-12T00:00:00Z', data_nature: 'simulated' }
}

function mockApi(pathPart: string, payload: unknown, fail = false) {
  const fn = vi.fn(async (url: string, _init?: RequestInit) => {
    if (fail) throw new Error('network down')
    if (!url.includes(pathPart)) throw new Error(`unexpected url ${url}`)
    return { ok: true, status: 200, json: async () => envelope(payload) } as Response
  })
  vi.stubGlobal('fetch', fn)
  return fn
}

beforeEach(() => {
  localStorage.clear()
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('F1 橱窗层页面接线 · 审计透明', () => {
  it('审计透明：A-7 公共账本事件渲染（只读）', async () => {
    // B1NARROW-001-AMEND-2：公开面收窄后行只留件号/链字段/哈希（金额与时间戳移出公开面）
    mockApi('/api/v1/audit/ledger-public', {
      events: [
        { event_id: 'EV-001', type: 'TAX_SETTLE', rec_hash: 'DEADBEEFCAFE1234', prev_hash: 'F8775F3EB906E389' },
      ],
      total: 1,
      note: '公开面只列件号、链字段与逐件哈希；金额不公开，依件号另查',
    })
    render(<AuditPage />)
    await waitFor(() => expect(screen.getByTestId('audit-ledger')).toBeInTheDocument())
    expect(screen.getByText('EV-001')).toBeInTheDocument()
    // AMEND-2 §四：列序 事件号／类型／哈希；哈希列取 rec_hash 前段；页首声明金额不公开
    expect(screen.getByText('DEADBEEF')).toBeInTheDocument()
    expect(screen.getByText('本页只列件号、链字段与哈希；金额不公开')).toBeInTheDocument()
    expect(screen.queryByText('金额')).not.toBeInTheDocument()
    // L1SI206：审计页新增公开存证自查块（自带查询按钮），无按钮断言收窄至记录生成账本块内
    expect(within(screen.getByTestId('audit-ledger')).queryByRole('button')).not.toBeInTheDocument()
  })
})
