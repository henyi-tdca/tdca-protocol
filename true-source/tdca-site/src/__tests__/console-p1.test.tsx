// =============================================================================
// TDCA 制度水印
// FC-ID: KIMI-WEB-DB-TASK-001-M5 + 批1-P1 | 目标函数: 用户控制台 P1 前端测试（me.tsx 扩充面）
// 约束矩阵: 批 1 开工令（人类通道控制台骨架：权属栏 / 判定历史 / AI 意图导航 / 活动产物分页）
// =============================================================================
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { MePage } from '@/pages/MeConsole'
import { AuthProvider } from '@/lib/auth-context'
// TEST-ADAPT-001：SessionsCard 消费 useAuth()（#162 起），裸渲染必崩——
// 照单B已确立之 MemoryRouter 同款做法，补 AuthProvider 包裹（只补包裹，断言一字未动）。

function envelope(payload: unknown, nature = 'real') {
  return { data: payload, nca_watermark: 'sha256:test', ts: '2026-10-09T00:00:00Z', data_nature: nature }
}

const ME_PAYLOAD = {
  session: { username: 'tester', role: 'viewer', expires_at: '2026-10-09T13:30:00+00:00' },
  pending_count: 0,
  my_agents: [],
  my_pending_sign: [],
  my_decided: [],
  my_sandbox: [],
  my_governance: [],
  my_assets: [],
  my_grants: [],
  my_ownership: [
    { record_id: 'OR-SELF-001', work_title: '自研引擎 V1', jurisdiction_branch: 'cn', status: 'registered', nca_ref: 'NCA-OR-001', data_provenance: 'real', created_at: '2026-10-09T00:00:00Z' },
  ],
  my_config_records: [],
  my_points: { balance: 0, data_provenance: 'simulated', note: 't' },
  my_nca: [
    { nca_id: 'NCA-1', action: 'user_register_contract', artifact_path: null, sha256_8: 'aa', ts: '2026-10-09T00:00:00Z' },
  ],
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

describe('用户控制台 P1（me.tsx 扩充面）', () => {
  it('权属栏渲染本人登记行＋状态标注（后端已本人过滤，前端照单渲染）', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    const { container } = render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-ownership')).toBeTruthy())
    expect(screen.getByTestId('me-ownership').textContent).toContain('OR-SELF-001')
    expect(screen.getByTestId('me-ownership').textContent).toContain('自研引擎 V1')
    expect(screen.getByTestId('me-ownership').textContent).toContain('🟢 已登记')
    expect(container.querySelector('[data-record="OR-SELF-001"]')).toBeTruthy()
  })

  it('判定历史只列 CLUSTER_ADMIT* 行，其余 action 不进该区', async () => {
    mockByUrl({
      '/api/v1/me/dashboard': {
        ...ME_PAYLOAD,
        my_nca: [
          { nca_id: 'NCA-1', action: 'user_register_contract', artifact_path: null, sha256_8: 'aa', ts: '2026-10-09T00:00:00Z' },
          { nca_id: 'NCA-D1', action: 'CLUSTER_ADMIT_DENY', artifact_path: null, sha256_8: 'bb', ts: '2026-10-09T00:01:00Z' },
          { nca_id: 'NCA-A1', action: 'CLUSTER_ADMIT', artifact_path: null, sha256_8: 'cc', ts: '2026-10-09T00:02:00Z' },
        ],
      },
    })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-admits')).toBeTruthy())
    const admits = screen.getByTestId('me-admits')
    expect(admits.querySelector('[data-action="CLUSTER_ADMIT_DENY"]')).toBeTruthy()
    expect(admits.querySelector('[data-action="CLUSTER_ADMIT"]')).toBeTruthy()
    expect(admits.textContent).toContain('❌ 未准入')
    expect(admits.textContent).toContain('✅ 准入')
    expect(admits.textContent).not.toContain('user_register_contract')
  })

  it('AI 意图导航：输入 → 命中规则表 → 渲染标题＋直达链接（零模型外呼）', async () => {
    mockByUrl({
      '/api/v1/me/dashboard': ME_PAYLOAD,
      '/api/v1/intent': { matched: true, route: '/toolshelf', title: '工具货架', action: '查询', guide: ['g1', 'g2'], alternatives: [] },
    })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-assistant')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-assistant-input'), { target: { value: '我要上架工具' } })
    fireEvent.click(screen.getByTestId('me-assistant-go'))
    await waitFor(() => expect(screen.getByTestId('me-assistant-result')).toBeTruthy())
    expect(screen.getByTestId('me-assistant-result').textContent).toContain('工具货架')
    expect(screen.getByTestId('me-assistant-route').getAttribute('href')).toBe('/toolshelf')
  })

  it('活动产物分页：点「加载更多」追加 /me/nca 明细并显示总数', async () => {
    mockByUrl({
      '/api/v1/me/dashboard': ME_PAYLOAD,
      '/api/v1/me/nca': {
        total: 3,
        items: [
          { nca_id: 'NCA-2', action: 'ownership_register', artifact_path: 'p2', sha256_8: 'dd', ts: '2026-10-09T01:00:00Z' },
          { nca_id: 'NCA-3', action: 'sandbox_apply', artifact_path: 'p3', sha256_8: 'ee', ts: '2026-10-09T02:00:00Z' },
        ],
      },
    })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-nca')).toBeTruthy())
    expect(screen.getByTestId('me-nca').textContent).not.toContain('NCA-2')
    fireEvent.click(screen.getByTestId('me-nca-more'))
    await waitFor(() => expect(screen.getByTestId('me-nca').textContent).toContain('NCA-2'))
    expect(screen.getByTestId('me-nca').textContent).toContain('NCA-3')
    expect(screen.getByTestId('me-nca').textContent).toContain('共 3 条')
    expect(screen.queryByTestId('me-nca-more')).toBeNull() // 已显齐 → 按钮消失
  })

  it('频道直达条渲染九频道入口', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    const { container } = render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-channels')).toBeTruthy())
    expect(container.querySelectorAll('[data-testid^="me-ch-"]').length).toBe(9)
  })

  // ---- 页内改密入口（2026-10-09 最小实现令；随本件并入，未新建测试文件） ----
  const PWD_OK = { changed: true, username: 'tester', other_sessions_revoked: 2, nca_ref: 'NCA-PWD-001', note: '密码已更换' }

  const fetchMockPwd = (postStatus = 200, postPayload: unknown = PWD_OK) =>
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url.includes('/api/v1/me/dashboard')) {
        return { ok: true, status: 200, json: async () => envelope(ME_PAYLOAD) } as Response
      }
      if (url.includes('/api/v1/me/password')) {
        return {
          ok: postStatus >= 200 && postStatus < 300,
          status: postStatus,
          json: async () => (postStatus < 300 ? envelope(postPayload) : { detail: '服务端拒绝' }),
        } as Response
      }
      return { ok: false, status: 404, json: async () => ({ detail: 'not found' }) } as Response
    })

  const pwdCalls = (f: ReturnType<typeof fetchMockPwd>) =>
    f.mock.calls.filter((c) => String(c[0]).includes('/api/v1/me/password'))

  it('改密正例：提交打 POST /api/v1/me/password（body 旧密/新密两字段），成功提示含存证号并清空输入', async () => {
    const f = fetchMockPwd()
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pwd')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-pwd-old'), { target: { value: 'old-pass-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-new'), { target: { value: 'new-pass-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-confirm'), { target: { value: 'new-pass-1' } })
    fireEvent.click(screen.getByTestId('me-pwd-submit'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).toContain('NCA-PWD-001'))
    const calls = pwdCalls(f)
    expect(calls.length).toBe(1)
    expect(String(calls[0][0])).toContain('/api/v1/me/password')
    expect((calls[0][1] as RequestInit).method).toBe('POST')
    expect(JSON.parse(String((calls[0][1] as RequestInit).body))).toEqual({ old_password: 'old-pass-1', new_password: 'new-pass-1' })
    expect((screen.getByTestId('me-pwd-old') as HTMLInputElement).value).toBe('')
    expect((screen.getByTestId('me-pwd-new') as HTMLInputElement).value).toBe('')
  })

  it('改密弱密前端拦截：不发请求，提示强度口径（至少 8 位且含字母与数字）', async () => {
    const f = fetchMockPwd()
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pwd')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-pwd-old'), { target: { value: 'old-pass-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-new'), { target: { value: 'short1' } })
    fireEvent.change(screen.getByTestId('me-pwd-confirm'), { target: { value: 'short1' } })
    fireEvent.click(screen.getByTestId('me-pwd-submit'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).toContain('至少 8 位'))
    expect(pwdCalls(f).length).toBe(0)
  })

  it('改密两次新密码不一致：不发请求，提示不一致', async () => {
    const f = fetchMockPwd()
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pwd')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-pwd-old'), { target: { value: 'old-pass-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-new'), { target: { value: 'abc12345' } })
    fireEvent.change(screen.getByTestId('me-pwd-confirm'), { target: { value: 'abc12346' } })
    fireEvent.click(screen.getByTestId('me-pwd-submit'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).toContain('不一致'))
    expect(pwdCalls(f).length).toBe(0)
  })

  it('改密服务端 400（旧密错误口径）：提示旧密码核验未通过，不触发会话清退语义', async () => {
    const f = fetchMockPwd(400)
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pwd')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-pwd-old'), { target: { value: 'old-pass-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-new'), { target: { value: 'abc12345' } })
    fireEvent.change(screen.getByTestId('me-pwd-confirm'), { target: { value: 'abc12345' } })
    fireEvent.click(screen.getByTestId('me-pwd-submit'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).toContain('旧密码核验未通过'))
    expect(pwdCalls(f).length).toBe(1)
  })

  it('改密服务端 401（会话面）：提示会话已失效、引导重新登录', async () => {
    const f = fetchMockPwd(401)
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pwd')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-pwd-old'), { target: { value: 'wrong-old-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-new'), { target: { value: 'abc12345' } })
    fireEvent.change(screen.getByTestId('me-pwd-confirm'), { target: { value: 'abc12345' } })
    fireEvent.click(screen.getByTestId('me-pwd-submit'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).toContain('会话已失效'))
  })

  it('改密服务端 403（中间件会话无效/已吊销）：与 401 同口径提示会话已失效（F-1/F-2，消除双口径）', async () => {
    const f = fetchMockPwd(403)
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-pwd')).toBeTruthy())
    fireEvent.change(screen.getByTestId('me-pwd-old'), { target: { value: 'wrong-old-1' } })
    fireEvent.change(screen.getByTestId('me-pwd-new'), { target: { value: 'abc12345' } })
    fireEvent.change(screen.getByTestId('me-pwd-confirm'), { target: { value: 'abc12345' } })
    fireEvent.click(screen.getByTestId('me-pwd-submit'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).toContain('会话已失效'))
    await waitFor(() => expect(screen.getByTestId('me-pwd-msg').textContent).not.toContain('稍后重试'))
  })

  it('账户管理栏目（件A）：标题在位，账户信息/忘记密码指引/改密卡同栏聚合，待签批独立成卡不丢', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    const { container } = render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-account')).toBeTruthy())
    // 栏目标题
    expect(screen.getByTestId('me-account').textContent).toContain('账户管理')
    // 三件套同栏：账户信息（me-session）与改密卡（me-pwd）都在栏目节点内
    const accountEl = screen.getByTestId('me-account')
    expect(accountEl.querySelector('[data-testid="me-session"]')).toBeTruthy()
    expect(accountEl.querySelector('[data-testid="me-pwd"]')).toBeTruthy()
    // 忘记密码指引（B0 零后端文案口径；管理员邮箱为创始人明示的站点公示联系方式）
    const guide = screen.getByTestId('me-account-guide')
    expect(guide.textContent).toContain('联系站点管理员人工重置')
    expect(guide.textContent).toContain('无自助重置通道')
    expect(guide.textContent).toContain('xuantan0703@agent.qq.com')
    expect(guide.querySelector('a[href="mailto:xuantan0703@agent.qq.com"]')).toBeTruthy()
    // 待签批卡移出栏目但仍渲染（红签口径不变）
    expect(accountEl.querySelector('[data-testid="me-pending-card"]')).toBeNull()
    expect(container.querySelector('[data-testid="me-pending-card"]')).toBeTruthy()
    expect(screen.getByTestId('me-pending-card').textContent).toContain('0 件')
  })

  // ---- 登录会话（可增项第 1 件：看＋踢本人会话）----
  const SESS_ROWS = [
    { sid: 'sid-current-01', created_at: '2026-10-09T08:00:00+00:00', expires_at: '2026-10-09T10:00:00+00:00', is_current: true, is_revoked: false, is_expired: false },
    { sid: 'sid-old-000002', created_at: '2026-10-08T08:00:00+00:00', expires_at: '2026-10-08T10:00:00+00:00', is_current: false, is_revoked: true, is_expired: false },
  ]

  const fetchMockSess = (revokeStatus = 200, revokeAllStatus = 200) =>
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url.includes('/api/v1/me/dashboard')) {
        return { ok: true, status: 200, json: async () => envelope(ME_PAYLOAD) } as Response
      }
      if (url.includes('/api/v1/me/sessions/revoke-all')) {
        return {
          ok: revokeAllStatus >= 200 && revokeAllStatus < 300,
          status: revokeAllStatus,
          json: async () => (revokeAllStatus < 300
            ? envelope({ revoked: 1, nca_ref: 'NCA-SA-001', note: '本人全部会话已吊销' })
            : { detail: '服务端拒绝' }),
        } as Response
      }
      if (url.includes('/api/v1/me/sessions/revoke')) {
        return {
          ok: revokeStatus >= 200 && revokeStatus < 300,
          status: revokeStatus,
          json: async () => (revokeStatus < 300
            ? envelope({ revoked: true, sid: 'sid-current-01', nca_ref: 'NCA-SR-001', note: '指定会话已吊销' })
            : { detail: '会话不存在或已失效' }),
        } as Response
      }
      if (url.includes('/api/v1/me/sessions')) {
        return { ok: true, status: 200, json: async () => envelope({ sessions: SESS_ROWS }) } as Response
      }
      return { ok: false, status: 404, json: async () => ({ detail: 'not found' }) } as Response
    })

  it('登录会话卡（看）：列表渲染 sid/时间/状态标记；已吊销行禁用吊销钮；全部吊销与「退出登录」文案区分', async () => {
    vi.stubGlobal('fetch', fetchMockSess())
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    // 等列表行渲染（骨架常驻，须等数据到达后再断言行）
    await waitFor(() => expect(screen.getByTestId('me-sess-revoke-sid-current-01')).toBeTruthy())
    const card = screen.getByTestId('me-sessions')
    expect(card.textContent).toContain('sid-current-01')
    expect(card.textContent).toContain('sid-old-000002')
    expect(card.textContent).toContain('当前会话')
    expect(card.textContent).toContain('已吊销')
    expect(card.textContent).toContain('退出登录')          // 文案区分说明在位
    expect(screen.getByTestId('me-sess-revoke-all')).toBeTruthy()
    // 当前行可吊销；已吊销历史行禁用
    expect((screen.getByTestId('me-sess-revoke-sid-current-01') as HTMLButtonElement).disabled).toBe(false)
    expect((screen.getByTestId('me-sess-revoke-sid-old-000002') as HTMLButtonElement).disabled).toBe(true)
  })

  it('登录会话卡（踢指定正例）：POST /me/sessions/revoke body 恰 {sid}，成功后提示并刷新列表', async () => {
    const f = fetchMockSess()
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-sess-revoke-sid-current-01')).toBeTruthy())
    fireEvent.click(screen.getByTestId('me-sess-revoke-sid-current-01'))
    await waitFor(() => expect(screen.getByTestId('me-sessions-msg').textContent).toContain('指定会话已吊销'))
    const calls = f.mock.calls.filter((c) => String(c[0]).includes('/api/v1/me/sessions/revoke') && !String(c[0]).includes('revoke-all'))
    expect(calls.length).toBe(1)
    expect(JSON.parse(String(calls[0][1]?.body))).toEqual({ sid: 'sid-current-01' })
  })

  it('登录会话卡（踢指定 404）：提示「会话不存在或已失效」（不可见处理口径如实透出）', async () => {
    vi.stubGlobal('fetch', fetchMockSess(404))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-sess-revoke-sid-current-01')).toBeTruthy())
    fireEvent.click(screen.getByTestId('me-sess-revoke-sid-current-01'))
    await waitFor(() => expect(screen.getByTestId('me-sessions-msg').textContent).toContain('会话不存在或已失效'))
  })

  it('登录会话卡（踢全部）：POST /me/sessions/revoke-all 空体，提示含「请重新登录」（当前会话已废，不再刷新列表）', async () => {
    const f = fetchMockSess(200, 200)
    vi.stubGlobal('fetch', f)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-sess-revoke-all')).toBeTruthy())
    fireEvent.click(screen.getByTestId('me-sess-revoke-all'))
    await waitFor(() => expect(screen.getByTestId('me-sessions-msg').textContent).toContain('请重新登录'))
    const calls = f.mock.calls.filter((c) => String(c[0]).includes('/api/v1/me/sessions/revoke-all'))
    expect(calls.length).toBe(1)
    expect(JSON.parse(String(calls[0][1]?.body))).toEqual({})
  })

  // ---- 用量统计（可增项第 2 件：本人 NCA 按日计数，+08 日界）----
  const USAGE_PAYLOAD = {
    days: 30, timezone: '+08', total: 3,
    daily: [
      { date: '2026-10-09', count: 2, by_action: { user_action_x: 2 } },
      { date: '2026-10-08', count: 1, by_action: { user_action_y: 1 } },
    ],
    data_provenance: 'simulated',
  }

  it('用量统计卡（看）：日计数/总数/+08 口径渲染；simulated 数据显 SIMULATED 角标（ID92）', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD, '/api/v1/me/usage': USAGE_PAYLOAD })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-usage').textContent).toContain('近 30 天共'))
    const card = screen.getByTestId('me-usage')
    expect(card.textContent).toContain('近 30 天共')
    expect(card.textContent).toContain('3')
    expect(card.textContent).toContain('2026-10-09')
    expect(card.textContent).toContain('user_action_x×2')
    expect(card.textContent).toContain('+08')
    expect(card.querySelector('[data-testid="simulated-badge"]')).toBeTruthy()
  })

  it('用量统计卡（加载失败）：接口非 2xx 出内联提示（fail-closed 不猜测）', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ME_PAYLOAD })
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (url.includes('/api/v1/me/usage')) {
        return { ok: false, status: 401, json: async () => ({ detail: '未登录' }) } as Response
      }
      if (url.includes('/api/v1/me/dashboard')) {
        return { ok: true, status: 200, json: async () => envelope(ME_PAYLOAD) } as Response
      }
      return { ok: false, status: 404, json: async () => ({ detail: 'not found' }) } as Response
    }))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-usage-msg').textContent).toContain('加载失败'))
  })

  // ---- 账户信息栏升级版（可增项第 3 件：当前登录卡 → 账户信息卡；只展示不编辑）----
  const ACCT_PAYLOAD = {
    ...ME_PAYLOAD,
    session: { ...ME_PAYLOAD.session, created_at: '2026-10-09T16:00:00+00:00',
               created_at_display: '2026-10-10 00:00:00', created_at_parse_ok: true },
  }

  it('账户信息卡（看）：用户名/角色中文标签/建号时间 +08；入口指向登录会话与用量统计；无编辑控件', async () => {
    mockByUrl({ '/api/v1/me/dashboard': ACCT_PAYLOAD, '/api/v1/me/usage': USAGE_PAYLOAD })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-acct-created').textContent).toContain('2026-10-10 00:00:00'))
    const card = screen.getByTestId('me-session')
    expect(card.textContent).toContain('账户信息')
    expect(card.textContent).toContain('tester')
    expect(card.textContent).toContain('访客')            // 角色中文标签沿用
    expect(screen.getByTestId('me-acct-created').textContent).toContain('+08')
    expect(screen.getByTestId('me-acct-links-sessions')).toBeTruthy()   // 入口：登录会话卡
    expect(screen.getByTestId('me-acct-links-usage')).toBeTruthy()      // 入口：用量统计卡
    // 无编辑控件：卡内零 input/textarea/select；无改用户名/邮箱类文案
    expect(card.querySelectorAll('input, textarea, select').length).toBe(0)
    expect(card.textContent).not.toContain('修改用户名')
    expect(card.textContent).not.toContain('邮箱')
  })

  it('账户信息卡（降级）：created_at 不可解析 ⟹ 原值如实展示并注明（不猜测不伪造）', async () => {
    mockByUrl({ '/api/v1/me/dashboard': { ...ME_PAYLOAD,
      session: { ...ME_PAYLOAD.session, created_at: 'not-a-date',
                 created_at_display: null, created_at_parse_ok: false } },
      '/api/v1/me/usage': USAGE_PAYLOAD })
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-acct-created').textContent).toContain('not-a-date'))
    const el = screen.getByTestId('me-acct-created')
    expect(el.textContent).toContain('无法解析')
    expect(el.textContent).not.toContain('2026-10-10')   // 未伪造 +08 值
  })
})

describe('HUMANWRITE-010 D-2：/me 人类签署待办计数 C1（红签零变）', () => {
  afterEach(() => { cleanup() })
  const hsRoutes = (todosImpl: () => Promise<any>) => vi.fn(async (url: string) => {
    if (String(url).includes('/api/v1/me/dashboard')) {
      return { ok: true, status: 200, json: async () => envelope({ ...ME_PAYLOAD, pending_count: 2, my_pending_sign: [
        { request_id: 'AR-1', agent_id: 'AG-1', request_type: 'cluster_admit', urgency: null, reason: 'r1', ts: '2026-10-09T00:00:00Z' },
        { request_id: 'AR-2', agent_id: 'AG-1', request_type: 'cluster_admit', urgency: null, reason: 'r2', ts: '2026-10-09T00:00:01Z' },
      ] }) } as Response
    }
    if (String(url).includes('/api/v1/human-sign/todos')) return todosImpl()
    return { ok: false, status: 404, json: async () => ({ detail: 'not found' }) } as Response
  })

  it('正常取 todos.count 显示「签署待办 N 件 · 去签署 →」跳 /human-sign，红签计数与跳转不变', async () => {
    vi.stubGlobal('fetch', hsRoutes(async () => ({ ok: true, status: 200, json: async () => ({ outcome: 'ok', todos: [{}, {}, {}], count: 3 }) })))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    const card = await screen.findByTestId('me-human-sign-todo')
    expect(card.textContent).toContain('签署待办 3 件 · 去签署')
    expect(screen.getByTestId('me-human-sign-entry').getAttribute('href')).toBe('/human-sign')
    const redCard = screen.getByTestId('me-pending-card')
    expect(redCard.textContent).toContain('2 件')
    expect(within(redCard).getByRole('link', { name: /去签批/ }).getAttribute('href')).toBe('/attestation/dynamic')
  })

  it('加载中不闪 0（pending 期间无计数文本），resolve 后才显示真实 N', async () => {
    let release!: (v: any) => void
    const pending = new Promise((r) => { release = r })
    vi.stubGlobal('fetch', hsRoutes(() => pending))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-human-sign-entry')).toBeTruthy())
    expect(screen.queryByTestId('me-human-sign-todo')).toBeNull()
    expect(screen.getByTestId('me-human-sign-entry').textContent).not.toContain('0 件')
    release({ ok: true, status: 200, json: async () => ({ outcome: 'ok', todos: [{}], count: 1 }) })
    await waitFor(() => expect(screen.getByTestId('me-human-sign-todo').textContent).toContain('签署待办 1 件'))
  })

  it('todos 接口 HTTP 失败或网络异常均降级只显入口卡（无计数、无报错横幅）', async () => {
    vi.stubGlobal('fetch', hsRoutes(async () => ({ ok: false, status: 500, json: async () => ({ detail: 'boom' }) })))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-human-sign-entry')).toBeTruthy())
    await waitFor(() => expect(screen.getByTestId('me-pending-card').textContent).toContain('2 件'))
    expect(screen.getByTestId('me-human-sign-entry').textContent).not.toContain('签署待办')
    expect(screen.getByTestId('me-human-sign-entry').getAttribute('href')).toBe('/human-sign')
    cleanup()
    vi.stubGlobal('fetch', hsRoutes(async () => { throw new Error('network down') }))
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-human-sign-entry')).toBeTruthy())
    await waitFor(() => expect(screen.getByTestId('me-pending-card').textContent).toContain('2 件'))
    expect(screen.queryByTestId('me-human-sign-todo')).toBeNull()
  })

  it('切号后清旧 state：不沿用上一账号计数，只显示新账号计数', async () => {
    const fetchA = vi.fn(async (url: string) => {
      if (String(url).includes('/api/v1/me/dashboard')) return { ok: true, status: 200, json: async () => envelope({ ...ME_PAYLOAD, session: { ...ME_PAYLOAD.session, username: 'userA' } }) } as Response
      if (String(url).includes('/api/v1/human-sign/todos')) return { ok: true, status: 200, json: async () => ({ outcome: 'ok', count: 7 }) } as Response
      return { ok: false, status: 404, json: async () => ({}) } as Response
    })
    vi.stubGlobal('fetch', fetchA)
    const first = render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-human-sign-todo').textContent).toContain('7 件'))
    first.unmount()
    cleanup()

    let releaseB!: (v: any) => void
    const pendingB = new Promise((r) => { releaseB = r })
    sessionStorage.setItem('tdca_session_token', 'TOKEN-USER-B')
    const fetchB = vi.fn(async (url: string) => {
      if (String(url).includes('/api/v1/me/dashboard')) return { ok: true, status: 200, json: async () => envelope({ ...ME_PAYLOAD, session: { ...ME_PAYLOAD.session, username: 'userB' } }) } as Response
      if (String(url).includes('/api/v1/human-sign/todos')) return pendingB
      return { ok: false, status: 404, json: async () => ({}) } as Response
    })
    vi.stubGlobal('fetch', fetchB)
    render(<MemoryRouter><AuthProvider><MePage /></AuthProvider></MemoryRouter>)
    await waitFor(() => expect(screen.getByTestId('me-human-sign-entry')).toBeTruthy())
    expect(screen.queryByTestId('me-human-sign-todo')).toBeNull()
    expect(screen.getByTestId('me-human-sign-entry').textContent).not.toContain('7')
    releaseB({ ok: true, status: 200, json: async () => ({ outcome: 'ok', count: 1 }) })
    await waitFor(() => expect(screen.getByTestId('me-human-sign-todo').textContent).toContain('签署待办 1 件'))
  })
})
