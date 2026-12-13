// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI253-UXWRITE-B4KICK-005 B-4 教学演练判据机核锚
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI253-UXWRITE-B4KICK-005（三场景·驳回两字段结构化·
//   记录一律不保存·话术两分口径·章目录驱动跳转·禁词四词本批代码面 0）
// 验项：① 话术必带「商学院教学演练 · 供学员练习」且 ⛔ 出现 B-3 话术；② 场景 1 单选可判对错；
//   ③ 场景 2 错项给具体改法；④ 场景 3 驳回两字段结构化＋改到合格；⑤ 零留存口径句在页；
//   ⑥ 章目录驱动跳转；⑦ 禁词四词页内 0（带正控）
// =============================================================================
import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { AcademyDrillPage } from '@/pages/academy/AcademyDrillPage'

const renderPage = () => render(<MemoryRouter><AcademyDrillPage /></MemoryRouter>)

describe('UXWRITE-B4KICK-005：B-4 教学演练话术与零留存', () => {
  it('必带话术在页（006 两分口径），⛔ 出现 B-3 话术；零留存与学籍口径句在页', () => {
    renderPage()
    expect(screen.getByTestId('drill-talk').textContent).toContain('商学院教学演练 · 供学员练习')
    expect(screen.getByTestId('academy-drill').textContent).not.toContain('演示 · 不涉真实资金与真实税')
    const nosave = screen.getByTestId('drill-nosave').textContent ?? ''
    expect(nosave).toContain('关闭即失')
    expect(nosave).toContain('不落浏览器本地')
    expect(nosave).toContain('不落站侧库')
    expect(nosave).toContain('结业凭证由组织方线下发放')
  })

  it('章目录在页且可点（目录驱动跳转；三场景各标对应章）', () => {
    renderPage()
    expect(screen.getByTestId('drill-chapter-29')).toBeTruthy()
    expect(screen.getByTestId('drill-chapter-31')).toBeTruthy()
    expect(screen.getByTestId('drill-chapter-32')).toBeTruthy()
    expect(screen.getByTestId('drill-s1').textContent).toContain('第 29 章')
    expect(screen.getByTestId('drill-s2').textContent).toContain('第 31 章')
    expect(screen.getByTestId('drill-s3').textContent).toContain('第 32 章')
    fireEvent.click(screen.getByTestId('drill-chapter-32')) // 点击不抛错即跳转链通（jsdom 无滚动实现）
  })
})

describe('UXWRITE-B4KICK-005：场景 1 条款识别（单选可判对错）', () => {
  it('选 E4 判对、选 E1 判错且给出正解（封闭枚举四码在页）', () => {
    renderPage()
    for (const code of ['e1', 'e2', 'e3', 'e4']) {
      expect(screen.getByTestId(`drill-s1-opt-${code}`)).toBeTruthy()
    }
    fireEvent.click(screen.getByTestId('drill-s1-opt-e1'))
    fireEvent.click(screen.getByTestId('drill-s1-submit'))
    expect(screen.getByTestId('drill-s1-feedback').textContent).toContain('判错了')
    expect(screen.getByTestId('drill-s1-feedback').textContent).toContain('E4')
    fireEvent.click(screen.getByTestId('drill-s1-opt-e4'))
    fireEvent.click(screen.getByTestId('drill-s1-submit'))
    expect(screen.getByTestId('drill-s1-feedback').textContent).toContain('判对了')
  })
})

describe('UXWRITE-B4KICK-005：场景 2 要素填写（内置错项·错项给具体改法）', () => {
  it('对价栏留「双方另议」被驳并给改法；补齐四栏后通过', () => {
    renderPage()
    expect(screen.getByTestId('drill-s2-e3')).toHaveProperty('value', '双方另议')
    fireEvent.change(screen.getByTestId('drill-s2-e1'), { target: { value: '甲，姓名与联系方式已列' } })
    fireEvent.change(screen.getByTestId('drill-s2-e2'), { target: { value: '交付素材一件，乙使用三个月' } })
    fireEvent.change(screen.getByTestId('drill-s2-e4'), { target: { value: '违约方赔偿对方损失' } })
    fireEvent.click(screen.getByTestId('drill-s2-submit'))
    expect(screen.getByTestId('drill-s2-feedback').textContent).toContain('须给可核算之数或计价方式')
    fireEvent.change(screen.getByTestId('drill-s2-e3'), { target: { value: '每月 100 元，共三个月' } })
    fireEvent.click(screen.getByTestId('drill-s2-submit'))
    expect(screen.getByTestId('drill-s2-pass')).toBeTruthy()
  })
})

describe('UXWRITE-B4KICK-005：场景 3 驳回改稿（两字段结构化·改到合格）', () => {
  it('驳回两字段照结构化展示；空改稿与无具体条款被驳，补违约条款后合格并出演练小结', () => {
    renderPage()
    const rejection = screen.getByTestId('drill-s3-rejection').textContent ?? ''
    expect(rejection).toContain('字段一：不合 E4')
    expect(rejection).toContain('字段二：补一条违约处理即算合')
    // 先过场景 1 与场景 2（小结前置）
    fireEvent.click(screen.getByTestId('drill-s1-opt-e4'))
    fireEvent.click(screen.getByTestId('drill-s1-submit'))
    fireEvent.change(screen.getByTestId('drill-s2-e1'), { target: { value: '甲，已列姓名与联系方式' } })
    fireEvent.change(screen.getByTestId('drill-s2-e2'), { target: { value: '交付素材，使用三个月' } })
    fireEvent.change(screen.getByTestId('drill-s2-e3'), { target: { value: '每月 100 元' } })
    fireEvent.change(screen.getByTestId('drill-s2-e4'), { target: { value: '按改稿条款执行' } })
    fireEvent.click(screen.getByTestId('drill-s2-submit'))
    // 场景 3：先交空改稿（不合格），再补具体条款（合格）
    fireEvent.click(screen.getByTestId('drill-s3-submit'))
    expect(screen.getByTestId('drill-s3-feedback').textContent).toContain('还不合格')
    fireEvent.change(screen.getByTestId('drill-s3-draft'), {
      target: { value: '甲将素材交付乙使用三个月，使用费每月 100 元；逾期未付按日万分之五计违约金。' },
    })
    fireEvent.click(screen.getByTestId('drill-s3-submit'))
    expect(screen.getByTestId('drill-s3-feedback').textContent).toContain('改稿合格')
    // 演练小结出：学了什么／哪步错（记了场景 3 误交一次）／怎么改
    expect(screen.getByTestId('drill-summary').textContent).toContain('学了什么')
    expect(screen.getByTestId('drill-summary-miss').textContent).toContain('场景 3')
    expect(screen.getByTestId('drill-summary').textContent).toContain('怎么改')
  })
})

describe('UXWRITE-B4KICK-005：禁词四词页内 0（带正控）', () => {
  it('四禁词为 0；正控「演练」必在（正控不中则读数不作数）', () => {
    renderPage()
    const text = screen.getByTestId('academy-drill').textContent ?? ''
    for (const w of ['余额', '提现', '到账', '支付成功']) {
      expect(text.includes(w)).toBe(false)
    }
    expect(text.includes('演练')).toBe(true)
  })
})
