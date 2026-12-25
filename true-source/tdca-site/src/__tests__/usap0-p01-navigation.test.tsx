import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import Home from '@/pages/Home'
import { TopNav } from '@/components/TopNav'
import { PUBLIC_TASKS } from '@/lib/public-tasks'
import { StartPageBody } from '@/pages/start/start'
import { parseStartMap } from '@/pages/start/parse'
import startMapYaml from '@/pages/start/start-map.yaml?raw'

vi.mock('@/lib/auth-context', () => ({
  useAuth: () => ({ isAuthenticated: false }),
}))
vi.mock('@/lib/useApi', () => ({
  useApiGet: () => ({ status: 'loading', data: null, nature: 'simulated' }),
}))
vi.mock('@/lib/TopologyEngine', () => ({
  hashAgentId: (value: string) => value,
  TopologyEngine: () => <div data-testid="topology-stub" />,
}))

describe('USAP0-001 P0-1 公众任务导航', () => {
  it('首页首屏四类任务使用现行实路由并说明下一步', () => {
    render(<MemoryRouter><Home /></MemoryRouter>)
    const tasks = screen.getByTestId('home-public-tasks')
    expect(within(tasks).getAllByRole('link')).toHaveLength(4)
    for (const task of PUBLIC_TASKS) {
      const link = within(tasks).getByRole('link', { name: new RegExp(task.label) })
      expect(link).toHaveAttribute('href', task.to)
      expect(link).toHaveTextContent(task.description)
    }
    expect(screen.getByTestId('home-task-boundaries')).toHaveTextContent('登记、确权、存证、授权、验证')
    expect(screen.getByRole('link', { name: '去代办登记 →' })).toHaveAttribute('href', '/use/agent')
    expect(screen.getByRole('link', { name: '去公开验证 →' })).toHaveAttribute('href', '/verify')
  })

  it('顶部导航桌面直出、小屏一次展开可达同一组任务', () => {
    render(<MemoryRouter><TopNav /></MemoryRouter>)
    const desktop = screen.getByTestId('topnav-public-tasks')
    for (const task of PUBLIC_TASKS) {
      expect(within(desktop).getByRole('link', { name: task.label })).toHaveAttribute('href', task.to)
    }
    fireEvent.click(screen.getByTestId('topnav-mobile-toggle'))
    const mobile = screen.getByTestId('topnav-mobile-panel')
    for (const task of PUBLIC_TASKS) {
      expect(within(mobile).getByRole('link', { name: task.label })).toHaveAttribute('href', task.to)
    }
  })

  it('首页不再把匿名只读能力标成在建或草案', () => {
    const { container } = render(<MemoryRouter><Home /></MemoryRouter>)
    const machine = screen.getByRole('heading', { name: '机器可读通道' }).closest('section')
    expect(machine).not.toBeNull()
    expect(machine).not.toHaveTextContent('在建')
    expect(machine).not.toHaveTextContent('草案')
    expect(machine).toHaveTextContent('在线 · 匿名只读')
    expect(container).not.toHaveTextContent('内部真跑')
  })

  it('新手指引的资产与智能体入口落到可办理路由', () => {
    render(<MemoryRouter><StartPageBody data={parseStartMap(startMapYaml).data} /></MemoryRouter>)
    expect(screen.getByTestId('route-r1-btn')).toHaveAttribute('href', '/use/agent')
    expect(screen.getByTestId('route-r2-btn')).toHaveAttribute('href', '/channel/register')
    expect(screen.getByTestId('route-r2')).toHaveTextContent('自助登记已开放')
    expect(screen.getByTestId('route-r2')).not.toHaveTextContent('外部自助登记暂未开放')
    expect(screen.queryByRole('link', { name: '自助登记' })).toHaveAttribute('href', '/channel/register')
  })
})
