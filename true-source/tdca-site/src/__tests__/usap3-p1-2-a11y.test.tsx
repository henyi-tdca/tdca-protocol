// USAP3-001 / P1-2：全局壳、核心表单、检索与撤销的键盘及无障碍基础回归。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import axe from 'axe-core'
import { SiteLayout } from '@/components/SiteLayout'
import { TopNav } from '@/components/TopNav'
import { UseUploadPage } from '@/pages/use/UseUploadPage'
import { UseAgentPage } from '@/pages/use/UseAgentPage'
import { DelegationPubPage } from '@/pages/DelegationPubPage'
import { SearchPage } from '@/pages/SearchPage'

vi.mock('@/lib/auth-context', () => ({ useAuth: () => ({ isAuthenticated: false }) }))
vi.mock('@/components/IntentBar', () => ({ IntentBar: () => <div>意图直达</div> }))
vi.mock('@/components/AuthStatus', () => ({ AuthStatus: () => <div>未登录</div> }))
vi.mock('@/components/ProcessNav', () => ({ ProcessNav: () => <nav aria-label="协作流程导航"><a href="/start">新手指引</a></nav> }))
vi.mock('@/components/RightRail', () => ({
  RightRail: () => <div>我的与助手</div>,
  MeCard: () => <div>我的</div>,
  AssistantPanel: () => <div>AI 助手</div>,
}))

const okJson = (payload: unknown) => ({ ok: true, status: 200, json: async () => payload }) as Response

async function seriousAndCritical(container: HTMLElement) {
  const result = await axe.run(container, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
  })
  return result.violations.filter((row) => row.impact === 'serious' || row.impact === 'critical')
}

beforeEach(() => {
  localStorage.clear()
  sessionStorage.clear()
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('USAP3 P1-2 全局键盘与折叠语义', () => {
  it('跳至正文指向唯一 main，四个折叠按钮同步 aria-expanded', async () => {
    const user = userEvent.setup()
    const { container } = render(<MemoryRouter><SiteLayout><h1>测试正文</h1></SiteLayout></MemoryRouter>)
    const skip = screen.getByRole('link', { name: '跳至正文' })
    expect(skip).toHaveAttribute('href', '#main-content')
    expect(screen.getByRole('main')).toHaveAttribute('id', 'main-content')
    expect(screen.getByRole('main')).toHaveAttribute('tabindex', '-1')

    for (const testid of ['process-nav-toggle', 'mobile-me-toggle', 'mobile-assistant-toggle']) {
      expect(screen.getByTestId(testid)).toHaveAttribute('aria-expanded', 'false')
    }
    expect(screen.getByTestId('right-rail-toggle')).toHaveAttribute('aria-expanded', 'true')
    const toggle = screen.getByTestId('process-nav-toggle')
    toggle.focus()
    await user.keyboard('{Enter}')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(document.getElementById(toggle.getAttribute('aria-controls')!)).not.toBeNull()
    expect(await seriousAndCritical(container)).toEqual([])
  })

  it('频道折叠可由键盘展开并关联面板', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><TopNav /></MemoryRouter>)
    const toggle = screen.getByTestId('topnav-mobile-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    toggle.focus()
    await user.keyboard('{Enter}')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByTestId('topnav-mobile-panel')).toHaveAttribute('id', 'topnav-mobile-panel')
  })
})

describe('USAP3 P1-2 核心表单标签与错误播报', () => {
  it('上传页文件框有可访问标签，自动扫描严重／致命为 0', async () => {
    const { container } = render(<MemoryRouter><UseUploadPage /></MemoryRouter>)
    expect(screen.getByLabelText('选择素材文件')).toHaveAttribute('type', 'file')
    expect(screen.getByTestId('use-upload-submit')).toBeDisabled()
    expect(await seriousAndCritical(container)).toEqual([])
  })

  it('代办登记空态有 alert，内联文件框有标签，自动扫描严重／致命为 0', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => okJson({ data: {}, nca_watermark: 'test', ts: '', data_nature: 'real' })))
    const { container } = render(<MemoryRouter initialEntries={['/use/agent']}><UseAgentPage /></MemoryRouter>)
    expect(screen.getByRole('alert').textContent).toContain('还没有收件')
    expect(screen.getByLabelText('选择素材文件')).toHaveAttribute('type', 'file')
    expect(await seriousAndCritical(container)).toEqual([])
  })
})

describe('USAP3 P1-2 键盘核心任务', () => {
  it('仅键盘提交检索，族筛选暴露 aria-pressed，严重／致命扫描为 0', async () => {
    const user = userEvent.setup()
    const doc = {
      spec: 'TDCA-SEARCH-INDEX-V2', generated_at: '', generated_by: 'synthetic-test', sources: {},
      counts: { 制度: 1 }, total: 1,
      entries: [{ title: '配置权测试件', family: '制度', summary: '键盘检索', keywords: [], url: '/docs/regulation/test', version: 'V1', nature: 'real', body: '' }],
    }
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.includes('search-index.json')) return okJson(doc)
      if (url.includes('search-index.seg.articles.json')) return okJson({ entries: [] })
      return { ok: false, status: 404, json: async () => ({}) } as Response
    }))
    const { container } = render(<MemoryRouter initialEntries={['/search']}><SearchPage /></MemoryRouter>)
    const input = await screen.findByTestId('search-input')
    input.focus()
    await user.keyboard('配置权{Enter}')
    await screen.findByTestId('search-result')
    expect(screen.getByTestId('search-family-制度')).toHaveAttribute('aria-pressed', 'false')
    expect(screen.getByTestId('search-family-全部')).toHaveAttribute('aria-pressed', 'true')
    expect(await seriousAndCritical(container)).toEqual([])
  })

  it('条件卡字段有标签，仅键盘撤销后状态区播报结果', async () => {
    const user = userEvent.setup()
    sessionStorage.setItem('tdca_session_token', 'TDCA-SES-synthetic')
    let revoked = false
    const state = {
      has_active_delegation: true,
      delegation: { term_start: null, term_end: null, scope_text: '场景登记类事项' },
      cards: [{ card_id: 'CARD-TEST', latest_version: 1, version_count: 1 }],
      history: [],
    }
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (url.includes('/api/v1/delegation/revoke') && init?.method === 'POST') {
        revoked = true
        return okJson({ revoked: true })
      }
      if (url.includes('/api/v1/delegation/state')) return okJson({ ...state, has_active_delegation: !revoked })
      return { ok: false, status: 404, json: async () => ({ detail: 'unexpected' }) } as Response
    }))
    const { container } = render(<MemoryRouter><DelegationPubPage /></MemoryRouter>)
    const revoke = await screen.findByTestId('delegation-revoke-btn')
    expect(screen.getByLabelText('起始时间（ISO，可留空）')).toBeInTheDocument()
    expect(screen.getByLabelText('我有（have JSON）')).toBeInTheDocument()
    revoke.focus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(revoked).toBe(true))
    expect(await screen.findByRole('status')).toHaveTextContent('已一键撤销')
    expect(await seriousAndCritical(container)).toEqual([])
  })
})
