// 批 2 骨架自证：两轴落位、频道首页就位、/ops 管理员入口归位
// SITEFIX-001（L1SI238）处二丙案改判据：匿名态顶导不含 /ops 入口；登录后显、指向 /ops（不加门）
import { describe, expect, it } from 'vitest'
import { render, screen, waitFor} from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import App from '../App'

async function renderAt(path: string) {
  const __r = render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
  await waitFor(() => { expect(screen.queryByTestId('route-loading')).not.toBeInTheDocument() })
  return __r
}

describe('批 2 骨架：全局壳与两轴', () => {
  it('任一页顶部有频道横轴、左侧有协作流程竖列', async () => {
    await renderAt('/about')
    expect(screen.getByTestId('app-nav')).toBeInTheDocument()
    const nav = screen.getByTestId('process-nav')
    expect(nav).toBeInTheDocument()
    expect(screen.getByText('门户')).toBeInTheDocument()
    expect(screen.getByText('工具与运维')).toBeInTheDocument()
    expect(nav.textContent).toContain('争议裁决')
  })

  it('全局细横条二件保留（意图直达＋登录状态）', async () => {
    await renderAt('/about')
    expect(screen.getByTestId('intent-bar')).toBeInTheDocument()
    expect(screen.getByTestId('auth-login-link')).toBeInTheDocument()
  })

  it('SITEFIX-001 丙案：匿名态顶导不含指向 /ops 的链接', async () => {
    localStorage.clear()
    await renderAt('/about')
    expect(screen.queryByTestId('nav-admin')).toBeNull()
    const nav = screen.getByTestId('app-nav')
    expect(nav.querySelectorAll('a[href="/ops"]')).toHaveLength(0)
  })

  it('SITEFIX-001 丙案：登录态 nav-admin 复显、指向 /ops（不加门；拦截语义不动）', async () => {
    localStorage.setItem('tdca_auth_did', 'did:test-sitetfix')
    localStorage.setItem('tdca_auth_token', 'test-token')
    try {
      await renderAt('/about')
      const admin = screen.getByTestId('nav-admin')
      expect(admin).toHaveAttribute('href', '/ops')
    } finally {
      localStorage.clear()
    }
  })

  it('频道首页五路就位：以门户为例（一句话＋入口卡片＋协作环节）', async () => {
    await renderAt('/channel/portal')
    expect(screen.getByTestId('channel-home')).toBeInTheDocument()
    expect(screen.getByTestId('channel-home').textContent).toContain('公告栏')
    expect(screen.getByText(/相关协作环节：/)).toBeInTheDocument()
  })

  it('工具与运维频道首页不含运维端入口（已归管理员空间）', async () => {
    await renderAt('/channel/tools')
    expect(screen.queryByText('运维端')).not.toBeInTheDocument()
    expect(screen.getByText('沙盒')).toBeInTheDocument()
  })
})
