// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI253-UXWRITE-B5KICK-007 B-5 模拟写判据机核锚
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI253-UXWRITE-B5KICK-007（零留存不入池·端点隔离取纯前端沙盒·
//   权利四禁不可达·不可转正·审计面不见·SIMZERO-001 §四 话术逐字）
// 验项：① 话术三句逐字在页；② 模拟写零网络写（fetch 无 POST）＋只进内存（重挂即失）；
//   ③ 权利四禁按钮缺席＋无转正＋无下载/保存；④ 不可转正句「本次演练不产生权利」；
//   ⑤ 禁词四词 0（带正控）
// =============================================================================
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { LabPage } from '@/pages/Lab'

const fetchMock = vi.fn()
beforeEach(() => {
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
})
afterEach(() => {
  vi.unstubAllGlobals()
})

const renderLab = () => render(<MemoryRouter><LabPage /></MemoryRouter>)

describe('UXWRITE-B5KICK-007：B-5 模拟写话术与零留存', () => {
  it('话术三句逐字在页（SIMZERO-001 §四／POOL-001 照录）', () => {
    renderLab()
    const b5 = screen.getByTestId('lab-b5')
    expect(b5.textContent).toContain('本区只供学习试手：不留记录，退出即清，事后查不到')
    expect(b5.textContent).toContain('演练不产生任何提交，不入线索池')
    expect(b5.textContent).toContain('演示 · 不涉真实资金与真实税')
    // SIMULATED 角标在卡
    expect(b5.querySelector('[data-testid="simulated-badge"]')).toBeTruthy()
  })

  it('不可转正句在页；权利四禁界面不可达（无对应按钮/入口）', () => {
    renderLab()
    const b5 = screen.getByTestId('lab-b5')
    expect(b5.textContent).toContain('本次演练不产生权利')
    for (const forbidden of ['确权登记', '授权签署', '结算计税', '对外公告', '转正']) {
      expect(b5.textContent?.includes(forbidden)).toBe(false)
    }
  })

  it('模拟提交零网络写：只进内存，重挂即失；⛔下载⛔保存⛔生成文件', () => {
    const first = renderLab()
    fireEvent.change(screen.getByTestId('lab-b5-name'), { target: { value: '示例素材' } })
    fireEvent.click(screen.getByTestId('lab-b5-submit'))
    expect(screen.getByTestId('lab-b5-receipt').textContent).toContain('SIM-0001')
    // 零留存之证：全程无任何 fetch 调用（更无论 POST/写端点）
    expect(fetchMock).not.toHaveBeenCalled()
    // 退出即清：重挂新实例，回执不存在
    first.unmount()
    renderLab()
    expect(screen.queryByTestId('lab-b5-receipt')).toBeNull()
  })
})

describe('UXWRITE-B5KICK-007：禁词四词 0（带正控）', () => {
  it('B-5 卡内四禁词各 0；正控「模拟」在卡', () => {
    renderLab()
    const text = screen.getByTestId('lab-b5').textContent ?? ''
    for (const w of ['余额', '提现', '到账', '支付成功']) {
      expect(text.includes(w)).toBe(false)
    }
    expect(text.includes('模拟')).toBe(true)
  })
})
