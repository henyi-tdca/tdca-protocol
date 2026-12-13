// =============================================================================
// TDCA 制度水印
// FC-ID: KIMI-WEB-DB-TASK-001-M5 | 目标函数: M5 双后台前端测试（/me + /agents/:id + 路由注册）
// 约束矩阵: M5-PLAN §五 验收⑤（两页渲染 + meta 注册 + 登录引导）
// =============================================================================
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { MePage } from '@/pages/MeConsole'
import { AuthProvider } from '@/lib/auth-context'
// TEST-ADAPT-001：SessionsCard 消费 useAuth()（#162 起），裸渲染必崩——
// 照单B已确立之 MemoryRouter 同款做法，补 AuthProvider 包裹（只补包裹，断言一字未动）。
import { AgentDashboardPage } from '@/pages/AgentDashboard'
// 注（TEST-FILES-UNIFY-001）：旧件自 @/pages/pages 导入 PAGE_META＋PAGE_COMPONENTS；新树注册表
// （@/pages/PagesIndex）仅导出 PAGE_META（新壳路由直挂 App.tsx，无组件注册表）⟹ PAGE_COMPONENTS
// 两断言用例随旧树挂账另案（照三项裁定③口径：非删用例，其主体未随面搬），本条只验 meta 路由表。
import { PAGE_META } from '@/pages/PagesIndex'

function envelope(payload: unknown, nature = 'real') {
  return { data: payload, nca_watermark: 'sha256:test', ts: '2026-08-21T00:00:00Z', data_nature: nature }
}

const ME_PAYLOAD = {
  session: { username: 'founder', role: 'founder', expires_at: '2026-08-21T13:30:00+00:00' },
  pending_count: 2,
  my_agents: [
    { agent_id: 'AGENT-GENIE', name: 'Genie 效用精灵', five_role: 'mu', status: 'active', attestation_state: 'valid', audit_count: 3, data_provenance: 'simulated' },
  ],
  my_pending_sign: [
    { request_id: 'DAR-001', agent_id: 'AGENT-GENIE', request_type: 'scene_extension', urgency: 'urgent', reason: '扩展场景', ts: '2026-08-21T00:00:00Z' },
    { request_id: 'DAR-002', agent_id: 'AGENT-GENIE', request_type: 'meta', urgency: 'normal', reason: '', ts: '2026-08-21T00:00:00Z' },
  ],
  my_decided: [],
  my_sandbox: [{ apply_id: 'SBX-ab12', result: 'pending', ts: '2026-08-21T00:00:00Z' }],
  my_governance: [],
  note: 'test',
}

const AGENT_PAYLOAD = {
  profile: {
    agent_id: 'AGENT-GENIE', name: 'Genie 效用精灵', endpoint: 'tdca-utility-genie',
    capability: '正和满意解/效用计量', status: 'active', tdid: 'tdid:genie',
    five_role: 'mu', scene: 'tax', attestation_state: 'valid', audit_count: 3,
    owner_display: '创始人', created_at: '2026-08-20T00:00:00+00:00', data_provenance: 'simulated',
  },
  mou: [{ period: '2026-08', mou_inbound: 19000, mou_outbound: 1500, mou_total: 20500, note: 'n', ts: '2026-08-20T00:00:00Z' }],
  tax_events: [{ event_id: 'EVT-CASE002-01', type: 'dispatch_tax', amount: 4000, tax_rate_bp: 200, call_id: 'C1', nca_ref: 'NCA-SEED-001', ts: '2026-08-20T00:00:00Z' }],
  attestations: [{ request_id: 'DAR-001', request_type: 'scene_extension', urgency: 'urgent', status: 'pending', decided_by: null, reason: '扩展', nca_ref: null, ts: '2026-08-21T00:00:00Z' }],
  nca_chain: [{ nca_id: 'NCA-SEED-001', action: 'TaskLodge', actor: 'seed', prev_nca: 'GENESIS', ts: '2026-08-20T00:00:00Z' }],
  note: 'test',
}

function mockByUrl(routes: Record<string, unknown>) {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    for (const [part, payload] of Object.entries(routes)) {
      if (url.includes(part)) return { ok: true, status: 200, json: async () => envelope(payload) } as Response
    }
    return { ok: false, status: 404, json: async () => ({ detail: 'not found' }) } as Response
  }))
}

beforeEach(() => { localStorage.clear(); sessionStorage.clear() })
afterEach(() => { vi.unstubAllGlobals() })

describe('M5 双后台', () => {
  it('路由注册：meta 路由表为在册十一面（/me 与 /agents/:id 为 App.tsx 直挂路由，随后续批次入册）', () => {
    // 对齐令 SITE-TESTFIX-001（甲组）：新树注册表（@/pages/PagesIndex）在册口径＝
    // 「本批四面＋新版既有四面，未迁面不登记」（件内并轨注记自陈）；
    // /me、/agents/:id 仍在 App.tsx 直挂（路由照存），不在登记表面——旧断言「均在 meta 路由表」滞后。
    // MIGRATE 批1（L1SI206）追加 /search 检索面：8→9。
    // MIGRATE 批2（L1SI206）追加 /channel/my 与 /channel/register 通道两面：9→11。
    // MIGRATE 批3（L1SI206）追加严选与节点八面＋/channel 总入口：11→20。
    // MIGRATE 批4（L1SI206）追加 /lab 与 /demo 演练实验两面：20→22。
    const paths = PAGE_META.map((m) => m.path)
    expect(PAGE_META).toHaveLength(40) /* UXWRITE-B4KICK-005：+1（/academy/drill 教学演练） */ /* MERGEALL-001 D组：+1（/closed-loop-settlement 闭环结算专栏） */ /* 追平批B1：+4（/rules /help /negativespace /academy/outline） */ /* 用组批：+2（/use/upload /use/agent） */ /* 追平批B2：+4（/five-orders /official-assets /status /terms） */ /* 追平批B3：+1（/start/three-questions） */ /* 追平批B4：+1（/verify） */ /* SMALL2-001：+2（/me/compile /me/privacy 入册） */
    for (const p of ['/overview', '/about', '/pages', '/announcements', '/', '/register', '/review', '/docs', '/search', '/channel/my', '/channel/register', '/channel', '/curation', '/contribute', '/public-face', '/private', '/nodes', '/me/node', '/me/node/net', '/disclosure', '/lab', '/demo']) {
      expect(paths).toContain(p)
    }
  })

  it('/me 未登录（401 fail）→ 登录引导提示', async () => {
    vi.stubGlobal('fetch', vi.fn(async () =>
      ({ ok: false, status: 401, json: async () => ({ detail: '未登录' }) }) as Response))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-login-required')).toBeTruthy())
  })

  it('/me 登录后渲染：红签待办置顶 + 我的智能体行', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pending-card').textContent).toContain('2 件'))
    expect(screen.getByTestId('me-agents').textContent).toContain('Genie 效用精灵')
    expect(screen.getByTestId('me-pending-list').textContent).toContain('DAR-001')
    expect(screen.getByTestId('me-sandbox').textContent).toContain('SBX-ab12')
  })

  it('/me 会话卡渲染最近缔约存证号（REGISTER-002 F4 前端展示，RR 复验 P3 修复）', async () => {
    mockByUrl({
      '/api/v1/me/dashboard': {
        ...ME_PAYLOAD,
        session: { ...ME_PAYLOAD.session, last_register_nca_id: 'NCA-WEB-test0123ab' },
      },
    })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-register-nca').textContent).toContain('NCA-WEB-test0123ab'))
  })

  it('/me 无注册存证（如种子 founder）→ 不渲染存证行', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-session')).toBeTruthy())
    expect(screen.queryByTestId('me-register-nca')).toBeNull()
  })

  it('/me 运营者角色 → 渲染运营管理入口（货架/工单/公告三直达）', async () => {
    mockByUrl({
      '/api/v1/me/dashboard': {
        ...ME_PAYLOAD,
        session: { ...ME_PAYLOAD.session, role: 'operator' },
      },
    })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-operator')).toBeTruthy())
    expect(screen.getByTestId('me-op-link-toolshelf')).toBeTruthy()
    expect(screen.getByTestId('me-op-link-ops')).toBeTruthy()
    expect(screen.getByTestId('me-op-link-announcements')).toBeTruthy()
  })

  it('/me 访客角色 → 不渲染运营管理入口', async () => {
    mockByUrl({
      '/api/v1/me/dashboard': {
        ...ME_PAYLOAD,
        session: { ...ME_PAYLOAD.session, role: 'viewer' },
      },
    })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-session')).toBeTruthy())
    expect(screen.queryByTestId('me-operator')).toBeNull()
  })

  it('/agents/:id 渲染：画像 + MOU 合计（分→元）+ 脱敏归属', async () => {
    mockByUrl({ '/api/v1/agents/AGENT-GENIE/dashboard': AGENT_PAYLOAD })
    render(
      <MemoryRouter initialEntries={['/agents/AGENT-GENIE']}>
        <Routes><Route path="/agents/:id" element={<AgentDashboardPage />} /></Routes>
      </MemoryRouter>,
    )
    await waitFor(() => expect(screen.getByTestId('agent-dash-profile').textContent).toContain('Genie 效用精灵'))
    expect(screen.getByTestId('agent-dash-mou-total').textContent).toContain('¥205.00')
    expect(screen.getByTestId('agent-dash-profile').textContent).toContain('创始人')
    expect(screen.getByTestId('agent-dash-profile').textContent).not.toContain('owner_username')
    expect(screen.getByTestId('agent-dash-nca').textContent).toContain('NCA-SEED-001')
  })

  it('/agents/:id 不存在（404 fail）→ 兜底提示 + 返回链接', async () => {
    mockByUrl({})
    render(
      <MemoryRouter initialEntries={['/agents/AGENT-NOPE']}>
        <Routes><Route path="/agents/:id" element={<AgentDashboardPage />} /></Routes>
      </MemoryRouter>,
    )
    await waitFor(() => expect(screen.getByTestId('agent-dash-404').textContent).toContain('没有找到'))
  })
})
