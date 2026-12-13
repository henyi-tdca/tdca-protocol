// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI252-UXWRITE-010 施工断言（B-1 示范件／禁词改写／标注／B-2 向导）
// 约束矩阵: TDCA-AMEND-L1SI252-UXWRITE-010（五回报项之机核锚）
// =============================================================================
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { RegisterPage } from '@/pages/Register'
import { AuthProvider } from '@/lib/auth-context'
import { LabPage } from '@/pages/Lab'
import { StudioPage } from '@/pages/StudioPage'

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

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => {
    throw new Error('network down') // 模拟态页面，fail-closed 不阻塞
  }))
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('UXWRITE-010：B-1 示范件逐字呈现（只展示不预填）', () => {
  it('/register 示范件两句与正文逐字在页', () => {
    render(<MemoryRouter><AuthProvider><RegisterPage /></AuthProvider></MemoryRouter>)
    expect(screen.getByTestId('register-sample-intro').textContent).toBe(
      '这份是「个人或机构在站上注册并签约」的填法示例——照这样填，一次就能过',
    )
    const body = screen.getByTestId('register-sample-body').textContent ?? ''
    expect(body).toContain('用户名（username）')
    expect(body).toContain('chen-xiaoming-01')
    expect(body).toContain('暂不选择（可留空；日后可补）')
    expect(screen.getByTestId('register-sample-note').textContent).toBe(
      '注册即缔约：勾选同意并提交后，你就是缔约方；口令牌只显示一次，请自己保存，本站不留存',
    )
  })

  it('示范件不作表单预填（输入框仍空）', () => {
    render(<MemoryRouter><AuthProvider><RegisterPage /></AuthProvider></MemoryRouter>)
    expect(screen.getByTestId<HTMLInputElement>('register-username').value).toBe('')
    expect(screen.getByTestId<HTMLInputElement>('register-password').value).toBe('')
  })
})

describe('UXWRITE-010：标注角标与话术', () => {
  it('/lab 五卡面与 S2 角标逐字在页', () => {
    render(<MemoryRouter><LabPage /></MemoryRouter>)
    expect(screen.getByTestId('lab-cards-phase2-badge').textContent).toContain(
      '二期预留演示 · 现在只供了解，暂不开放操作',
    )
    fireEvent.click(screen.getByTestId('lab-s2'))
    expect(screen.getByTestId('lab-s2-phase2-badge').textContent).toContain(
      '二期预留演示 · 现在只供了解，暂不开放操作',
    )
  })

  it('单号零留存话术与演示值话术（中点版）在页', () => {
    render(<MemoryRouter><LabPage /></MemoryRouter>)
    const page = screen.getByTestId('lab-page')
    expect(page.textContent).toContain('单号请当场记下，本站不留存、事后无法回查')
    expect(page.textContent).toContain('演示 · 不涉真实资金与真实税')
    expect(page.textContent).not.toContain('演示，不涉真实资金与真实税')
  })
})

describe('UXWRITE-010：B-2 三步向导（纯前端跑）', () => {
  it('三步走完：选模板→四要素→模拟跑；两句必写在页', () => {
    render(<MemoryRouter><StudioPage /></MemoryRouter>)
    expect(screen.getByTestId('studio-wizard-boundary').textContent).toContain('⛔ 简化')
    fireEvent.click(screen.getByTestId('studio-wizard-tpl-inspector'))
    for (const k of ['goal', 'tools', 'owner', 'done']) {
      fireEvent.change(screen.getByTestId(`studio-wizard-four-${k}`), { target: { value: `测试-${k}` } })
    }
    // 其余字段默认可见可改
    expect(screen.getByTestId<HTMLInputElement>('studio-wizard-default-role').value).toBe('巡检')
    fireEvent.click(screen.getByTestId('studio-wizard-to-run'))
    expect(screen.getByTestId('studio-wizard-not-effective').textContent).toContain('沙盒跑通 ≠ 已生效')
    fireEvent.click(screen.getByTestId('studio-wizard-run-btn'))
    expect(screen.getByTestId('studio-wizard-pass').textContent).toContain('试跑通过')
    expect(screen.getByTestId('studio-wizard-sim-note').textContent).toContain('本次为向导内模拟，未调沙盒面')
  })

  it('缺要素时给原因一句＋改法一句（fail-closed）', () => {
    render(<MemoryRouter><StudioPage /></MemoryRouter>)
    fireEvent.click(screen.getByTestId('studio-wizard-tpl-qa'))
    fireEvent.click(screen.getByTestId('studio-wizard-to-run'))
    fireEvent.click(screen.getByTestId('studio-wizard-run-btn'))
    expect(screen.getByTestId('studio-wizard-fail').textContent).toContain('未跑通')
    expect(screen.getByTestId('studio-wizard-fail').textContent).toContain('改法')
  })
})
