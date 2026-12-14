// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI253-UXWRITE-B3KICK-004 B-3 演练段判据机核锚
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI253-UXWRITE-B3KICK-004（B-3 演示区演练段·S1 五步·S3 跨域验哈希·演示值单位口径·零留存）
// 验项：① S1 五步从头走到尾、每步当场反馈；② 结算单＋税单屏内可见、演示值单位口径、零留存话术；
//   ③ S3 私域生成→公域验哈希→已验（环境不支持真算则停步文案，⛔ 静默假串）；④ 必带人话句在页；⑤ 禁词四词页内为 0
// =============================================================================
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { LabPage } from '@/pages/Lab'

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

describe('UXWRITE-B3KICK-004：B-3 演练段 S1 五步（演示值单位口径）', () => {
  it('S1 从头走到尾：交付→确认→结算→演算→出单，每步当场反馈', () => {
    render(<MemoryRouter><LabPage /></MemoryRouter>)
    fireEvent.click(screen.getByTestId('lab-s1'))
    // 备足演示结存（签到 +10、模拟充值 +100），使步 1 的 −30 不被拦
    fireEvent.click(screen.getByTestId('lab-checkin'))
    fireEvent.click(screen.getByTestId('lab-topup-100'))
    const bal = () => screen.getByTestId('lab-balance').textContent
    expect(bal()).toBe('110')
    // 步 1 交付（−30 照在册规则）
    fireEvent.click(screen.getByTestId('lab-s1-deliver'))
    expect(bal()).toBe('80')
    expect(screen.getByTestId('lab-s1').textContent).toContain('已交付，待双方确认')
    // 步 2 双方确认
    fireEvent.click(screen.getByTestId('lab-s1-confirm'))
    expect(screen.getByTestId('lab-s1').textContent).toContain('双方已确认收妥')
    // 步 3 环销结算（+120 入演示结存；对侧 −120 为模拟不入账）
    fireEvent.click(screen.getByTestId('lab-s1-settle'))
    expect(bal()).toBe('200')
    expect(screen.getByTestId('lab-s1').textContent).toContain('已结算')
    // 步 4 演算调度税（演示值 2.4 单位）
    fireEvent.click(screen.getByTestId('lab-s1-tax'))
    expect(bal()).toBe('197.6')
    expect(screen.getByTestId('lab-s1').textContent).toContain('已演算')
    // 步 5 出单：屏内可见、单位口径、零留存话术
    fireEvent.click(screen.getByTestId('lab-s1-issue'))
    expect(screen.getByTestId('lab-s1').textContent).toContain('两单已出')
    const settle = screen.getByTestId('lab-s1-receipt-结算单').textContent ?? ''
    const tax = screen.getByTestId('lab-s1-receipt-税单').textContent ?? ''
    expect(settle).toContain('环销结算额 演示值 120 单位')
    expect(settle).toContain('不触发文件下载')
    expect(settle).toContain('单号请当场记下：本站不留存、事后无法回查')
    expect(tax).toContain('计税基数 演示值 120 单位')
    expect(tax).toContain('税额 演示值 2.4 单位（120 × 2% = 2.4')
    expect(tax).toContain('单号请当场记下：本站不留存、事后无法回查')
  })
})

describe('UXWRITE-B3KICK-004：B-3 演练段 S3 跨域验哈希', () => {
  it('私域生成模拟存证→公域只读验→已验；环境不支持则停步（⛔ 静默假串）', async () => {
    render(<MemoryRouter><LabPage /></MemoryRouter>)
    fireEvent.click(screen.getByTestId('lab-s3'))
    fireEvent.click(screen.getByTestId('lab-s3-generate'))
    await vi.waitFor(() => {
      const done = screen.queryByTestId('lab-s3-unsupported') || screen.queryByTestId('lab-s3-hash')
      expect(done).toBeTruthy()
    })
    if (screen.queryByTestId('lab-s3-unsupported')) {
      expect(screen.getByTestId('lab-s3-unsupported').textContent).toContain('本环境不支持真算')
      return
    }
    expect((screen.getByTestId('lab-s3-hash').textContent ?? '').length).toBeGreaterThan(60)
    expect(screen.getByTestId('lab-s3-link').textContent).toContain('SIM-LINK-')
    fireEvent.click(screen.getByTestId('lab-s3-verify'))
    await vi.waitFor(() => {
      expect(screen.getByTestId('lab-s3-verdict').textContent).toContain('已验')
    })
  })
})

describe('UXWRITE-B3KICK-004：必带句与禁词面', () => {
  it('每屏人话句在页（中点版，照 UXWRITE-010 落页口径）', () => {
    render(<MemoryRouter><LabPage /></MemoryRouter>)
    const page = screen.getByTestId('lab-page')
    expect(page.textContent).toContain('演示 · 不涉真实资金与真实税')
    expect(page.textContent).toContain('单号请当场记下，本站不留存、事后无法回查')
  })

  it('禁词四词页内为 0（余额／提现／到账／支付成功）', () => {
    render(<MemoryRouter><LabPage /></MemoryRouter>)
    const page = screen.getByTestId('lab-page').textContent ?? ''
    // 正控：同页必在串须命中，正控不中则本次读数不作数
    expect(page).toContain('演示')
    for (const w of ['余额', '提现', '到账', '支付成功']) {
      expect(page).not.toContain(w)
    }
  })
})
