import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { AuthProvider } from '@/lib/auth-context'
import { RequireAuth } from '@/components/RequireAuth'
import { HumanSignPage } from '../pages/HumanSignPage'

const SESSION = 'TDCA-SES-local-fixture-only'
const CHECK_KEYS = ['matter', 'who', 'when', 'permission', 'responsibility', 'withdrawal']

function renderComponent() {
  sessionStorage.setItem('tdca_session_token', SESSION)
  return render(<MemoryRouter initialEntries={['/human-sign']}><HumanSignPage /></MemoryRouter>)
}

function renderGuarded() {
  return render(
    <AuthProvider><MemoryRouter initialEntries={['/human-sign']}><Routes>
      <Route path="/human-sign" element={<RequireAuth><HumanSignPage /></RequireAuth>} />
      <Route path="/auth" element={<div>登录引导页</div>} />
    </Routes></MemoryRouter></AuthProvider>,
  )
}

function fakeApi() {
  let sequence = 0
  const versions: Record<string, any[]> = {}
  const attachments: Record<string, any> = {}
  const calls: Array<{ url: string; method: string; body: any; auth: string | null }> = []
  const labels: Record<string, string> = { received: '已收', pending_sign: '待签', effective: '已生效', revoked: '已撤' }
  const summaryTexts = [
    '什么事：确认本回执所载事项。', '谁：当前登录本人亲自确认。', '何时：以服务器确认时间为准。',
    '可做不可做：只使本回执事项生效。', '责任：本人承担责任并保留哈希。', '如何撤：24小时内可撕回，过期追加更正。',
  ]

  function summary(row: any) {
    return {
      receipt_id: row.receipt_id, version: row.version, kind: row.kind, kind_label: row.kind === 'human_sign' ? '人类签署' : '裁决与本人确认',
      state: row.state, status: labels[row.state], title: row.fields.title, object_text: row.fields.object_text,
      deadline: row.fields.deadline, action: row.action, created_at: '2027-01-01T00:00:00+00:00', content_sha256: String(row.version).padStart(16, 'a'),
      can_withdraw: row.state === 'effective', withdraw_deadline: '2027-01-02T00:00:00+00:00',
    }
  }
  function append(row: any) {
    const list = versions[row.receipt_id] || (versions[row.receipt_id] = [])
    const next = { ...row, version: list.length + 1, nca_ref: `NCA-UI-${++sequence}` }
    list.push(next)
    return next
  }
  function project(rid: string) {
    const list = versions[rid]
    const cur = list[list.length - 1]
    return {
      ...summary(cur), outcome: 'ok', fields: cur.fields, opinion_label: cur.fields.opinion === 'agree' ? '同意' : cur.fields.opinion === 'disagree' ? '不同意' : '附条件',
      attachments: cur.fields.attachment_ids.map((id: string) => attachments[id]), nca_ref: cur.nca_ref,
      summary: summaryTexts.map((text, i) => ({ key: CHECK_KEYS[i], text })),
      history: list.map(summary), notice: '撕回只撤回本提交件；授权 revoke 不受 24 小时窗限制。',
    }
  }
  function addFields(kind: string, body: any) {
    return {
      kind, title: body.title || '', object_text: body.object_text || '', opinion: body.opinion || '', note: body.note || '',
      deadline: body.deadline || '', attachment_ids: body.attachment_ids || [],
    }
  }
  const mockFetch = vi.fn(async (input: any, init: any = {}) => {
    const url = String(input)
    const method = init.method || 'GET'
    const body = init.body ? JSON.parse(init.body) : {}
    calls.push({ url, method, body, auth: init.headers?.Authorization || null })
    let out: any = { outcome: 'ok' }
    if (url.endsWith('/templates')) out = { templates: [
      { kind: 'human_sign', label: '人类签署', tier: 'A' }, { kind: 'ruling_confirm', label: '裁决与本人确认', tier: 'A' },
    ] }
    else if (url.endsWith('/todos')) out = { todos: Object.keys(versions).map(project).filter((x) => x.state === 'received' || x.state === 'pending_sign') }
    else if (url.endsWith('/attachments') && method === 'POST') {
      const id = 'AT-UI-1'
      const a = { attachment_id: id, filename: body.filename, size_bytes: 4, sha256: 'abcd1234abcd1234abcd1234' }
      attachments[id] = a
      out = { ...a, storage: 'private' }
    }
    else if (url.endsWith('/receipts') && method === 'POST') {
      const rid = 'HW-UITEST0001'
      append({ receipt_id: rid, kind: body.kind, fields: addFields(body.kind, body), state: 'received', action: 'receive' })
      out = project(rid)
    }
    else if (url.includes('/confirm')) {
      const rid = url.split('/receipts/')[1].split('/')[0]
      const cur = versions[rid][versions[rid].length - 1]
      append({ ...cur, state: 'effective', action: 'confirm' })
      out = project(rid)
    }
    else if (url.includes('/amend')) {
      const rid = url.split('/receipts/')[1].split('/')[0]
      const cur = versions[rid][versions[rid].length - 1]
      append({ ...cur, fields: addFields(cur.kind, body), state: 'pending_sign', action: 'amend' })
      out = project(rid)
    }
    else if (url.includes('/withdraw')) {
      const rid = url.split('/receipts/')[1].split('/')[0]
      const cur = versions[rid][versions[rid].length - 1]
      append({ ...cur, state: 'revoked', action: 'withdraw' })
      out = project(rid)
    }
    else if (url.includes('/receipts/')) {
      const rid = decodeURIComponent(url.split('/receipts/')[1])
      out = versions[rid] ? project(rid) : { detail: '不存在' }
    }
    return { ok: !out.detail, status: out.detail ? 404 : 200, json: async () => out }
  })
  return { mockFetch, calls }
}

describe('HUMANWRITE 人类签署页', () => {
  beforeEach(() => {
    localStorage.clear()
    sessionStorage.clear()
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
  })
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('RequireAuth 匿名重定向且不请求私域数据，登录后可见待办', async () => {
    const api = fakeApi()
    vi.stubGlobal('fetch', api.mockFetch)
    renderGuarded()
    expect(await screen.findByText('登录引导页')).toBeInTheDocument()
    expect(api.calls.length).toBe(0)
    cleanup()

    localStorage.setItem('tdca_auth_did', 'DID:local')
    localStorage.setItem('tdca_auth_token', SESSION)
    sessionStorage.setItem('tdca_session_token', SESSION)
    renderGuarded()
    expect(await screen.findByText('人类签署页')).toBeInTheDocument()
    expect(screen.getByText('本人待签事项')).toBeInTheDocument()
    await waitFor(() => expect(api.calls.length).toBeGreaterThanOrEqual(2))
    expect(api.calls.every((c) => c.auth === SESSION)).toBe(true)
  })

  it('两类模板、字段说明示例、客户端校验、附件与六项确认门槛', async () => {
    const api = fakeApi()
    vi.stubGlobal('fetch', api.mockFetch)
    const user = userEvent.setup()
    renderComponent()
    await waitFor(() => expect(api.calls.length).toBeGreaterThanOrEqual(2))
    await user.click(screen.getByRole('button', { name: '发起裁决与本人确认' }))
    expect(screen.getByLabelText('签署类型')).toHaveValue('ruling_confirm')
    expect(screen.getByText(/说明：写清文件、方案或事项及版本/)).toBeInTheDocument()
    expect(screen.getByText(/合法示例：场景接入方案 V1.2/)).toBeInTheDocument()

    await user.click(screen.getByTestId('human-sign-save'))
    expect(screen.getByRole('alert')).toHaveTextContent('题名')
    await user.type(screen.getByLabelText('签署事项题名'), '裁决结果本人确认')
    await user.type(screen.getByLabelText('被签对象'), '裁决书 V3')
    await user.click(screen.getByLabelText('附条件'))
    await user.click(screen.getByTestId('human-sign-save'))
    expect(screen.getByRole('alert')).toHaveTextContent('条件或备注必填')
    await user.type(screen.getByLabelText('条件或备注'), '仅限本次公开验收范围')
    await user.upload(screen.getByLabelText('附件'), new File(['test'], 'evidence.pdf', { type: 'application/pdf' }))
    expect(await screen.findByText(/evidence.pdf（4 字节/)).toBeInTheDocument()

    await user.click(screen.getByTestId('human-sign-save'))
    expect(await screen.findByTestId('human-sign-receipt-id')).toHaveTextContent('HW-UITEST0001')
    const confirmButton = screen.getByTestId('human-sign-confirm-submit')
    expect(confirmButton).toBeDisabled()
    for (const key of CHECK_KEYS.slice(0, 5)) await user.click(screen.getByLabelText(`确认 ${key}`))
    expect(confirmButton).toBeDisabled()
    await user.click(screen.getByLabelText('确认 withdrawal'))
    expect(confirmButton).toBeEnabled()
    await user.click(confirmButton)
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已生效'))

    const saveCall = api.calls.find((c) => c.url.endsWith('/human-sign/receipts') && c.method === 'POST')!
    expect(saveCall.body.attachment_ids).toEqual(['AT-UI-1'])
    expect(saveCall.body.kind).toBe('ruling_confirm')
  })

  it('回执查询、追加更正、撕回留痕与授权 revoke 入口分离', async () => {
    const api = fakeApi()
    vi.stubGlobal('fetch', api.mockFetch)
    const user = userEvent.setup()
    renderComponent()
    await waitFor(() => expect(api.calls.length).toBeGreaterThanOrEqual(2))
    await user.type(screen.getByLabelText('签署事项题名'), '场景签署')
    await user.type(screen.getByLabelText('被签对象'), '场景方案 V1')
    await user.click(screen.getByLabelText('同意'))
    await user.click(screen.getByTestId('human-sign-save'))
    await screen.findByTestId('human-sign-receipt-id')
    for (const key of CHECK_KEYS) await user.click(screen.getByLabelText(`确认 ${key}`))
    await user.click(screen.getByTestId('human-sign-confirm-submit'))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已生效'))

    await user.click(screen.getByTestId('human-sign-amend'))
    const titleInput = screen.getByLabelText('签署事项题名')
    await user.clear(titleInput)
    await user.type(titleInput, '场景签署（更正）')
    await user.click(screen.getByTestId('human-sign-save'))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('待签'))
    for (const key of CHECK_KEYS) await user.click(screen.getByLabelText(`确认 ${key}`))
    await user.click(screen.getByTestId('human-sign-confirm-submit'))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已生效'))

    await user.click(screen.getByTestId('human-sign-withdraw'))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已撤'))
    const history = screen.getByText('本人历史版本（只增不改）').nextElementSibling!
    expect(within(history).getAllByRole('listitem')).toHaveLength(5)
    expect(screen.getByRole('link', { name: /前往原智能体代办授权入口/ })).toHaveAttribute('href', '/delegation')

    fireEvent.change(screen.getByLabelText('查询回执号'), { target: { value: 'HW-UITEST0001' } })
    await user.click(screen.getByRole('button', { name: '查询状态' }))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已撤'))
    const nonReceiptCalls = api.calls.filter((c) => !c.url.startsWith('/api/v1/human-sign'))
    expect(nonReceiptCalls).toHaveLength(0)
  })

  it('D-1（HUMANWRITE-010 A1+B1）：已撤件附件显「已作废留档」徽标，未撤不显且下载行为不变', async () => {
    const api = fakeApi()
    const baseFetch = api.mockFetch
    URL.createObjectURL = vi.fn(() => 'blob:mock-download')
    URL.revokeObjectURL = vi.fn()
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    const wrappedFetch = vi.fn(async (input: any, init: any = {}) => {
      const url = String(input)
      if (url.includes('/attachments/') && (init.method || 'GET') === 'GET') {
        api.calls.push({ url, method: 'GET', body: {}, auth: init.headers?.Authorization || null })
        return { ok: true, status: 200, blob: async () => new Blob(['test']) }
      }
      return baseFetch(input, init)
    })
    vi.stubGlobal('fetch', wrappedFetch)
    const user = userEvent.setup()
    renderComponent()
    await waitFor(() => expect(api.calls.length).toBeGreaterThanOrEqual(2))

    // 建单（已收）并上传附件：未撤件 ⛔ 显徽标
    await user.upload(screen.getByLabelText('附件'), new File(['test'], '留档凭证.txt', { type: 'text/plain' }))
    await user.type(screen.getByLabelText('签署事项题名'), '附件徽标验收件')
    await user.type(screen.getByLabelText('被签对象'), '留档方案 V1')
    await user.click(screen.getByLabelText('同意'))
    await user.click(screen.getByTestId('human-sign-save'))
    await screen.findByTestId('human-sign-receipt-id')
    expect(await screen.findByRole('button', { name: /取回 留档凭证.txt/ })).toBeInTheDocument()
    expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已收')
    expect(screen.queryByTestId('human-sign-void-badge')).toBeNull()

    // 确认至已生效（仍未撤）：仍不显徽标
    for (const key of CHECK_KEYS) await user.click(screen.getByLabelText(`确认 ${key}`))
    await user.click(screen.getByTestId('human-sign-confirm-submit'))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已生效'))
    expect(screen.queryByTestId('human-sign-void-badge')).toBeNull()

    // 撕回至已撤：显徽标且下载按钮仍在、可点击走原下载接口（B1 下载行为不变）
    await user.click(screen.getByTestId('human-sign-withdraw'))
    await waitFor(() => expect(screen.getByTestId('human-sign-status')).toHaveTextContent('已撤'))
    const badge = screen.getByTestId('human-sign-void-badge')
    expect(badge).toHaveTextContent('已作废留档')
    expect(screen.queryByRole('alert')).toBeNull()

    await user.click(screen.getByRole('button', { name: /取回 留档凭证.txt/ }))
    await waitFor(() => expect(wrappedFetch.mock.calls.some(([u]) => String(u).includes('/api/v1/human-sign/attachments/AT-UI-1'))).toBe(true))
    expect(screen.getByTestId('human-sign-void-badge')).toHaveTextContent('已作废留档')
    expect(screen.queryByRole('alert')).toBeNull()
  })
})
