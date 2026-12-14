// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI253-UXWRITE-B6KICK-006 B-6 标尺一句判据机核锚
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI253-UXWRITE-B6KICK-006（公告一句逐字／帮助页一句审定版逐字／
//   四条禁义各 0／正控读数／落点 /help ⛔新建页⛔改导航）
// 验项：① 标尺句照审定版逐字在页；② 四条禁义串各 0；③ 正控在页（正控不中读数不作数）
// =============================================================================
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { HelpPage } from '@/pages/HelpPage'

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 404, json: async () => ({}) }) as Response))
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('UXWRITE-B6KICK-006：B-6 标尺一句（帮助页落点）', () => {
  it('审定版标尺句逐字在页（正控同句在场）', () => {
    render(<MemoryRouter><HelpPage /></MemoryRouter>)
    const line = screen.getByTestId('help-ruler-line').textContent ?? ''
    // 正控：照令审定版逐字（含否定半句「不等于人已担责」）
    expect(line).toBe('可核的是动作，担责的是人——智能体所做之可核动作不等于人已担责')
  })

  it('四条禁义串各 0（③按「智能体已担责」形态查；审定否定半句为照录正控，不构成肯定义）', () => {
    render(<MemoryRouter><HelpPage /></MemoryRouter>)
    const page = screen.getByTestId('page-shell').textContent ?? ''
    expect(page.includes('等同人')).toBe(false) // 禁义①
    expect(page.includes('替人担责')).toBe(false) // 禁义②
    expect(page.includes('智能体已担责')).toBe(false) // 禁义③（肯定形态）
    expect(page.includes('由智能体负责')).toBe(false) // 禁义④
  })

  it('落点为既有 /help 帮助区（非新建页非导航项）', () => {
    render(<MemoryRouter><HelpPage /></MemoryRouter>)
    expect(screen.getByTestId('help-list')).toBeTruthy()
    expect(screen.getByTestId('help-ruler-line')).toBeTruthy()
  })
})
