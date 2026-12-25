// USAP3-001 / P1-2：独立模块实例核验检索失败播报，避免前例索引缓存影响。
import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { SearchPage } from '@/pages/SearchPage'

afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

describe('USAP3 P1-2 检索失败播报', () => {
  it('索引读取失败由 role=alert 播报', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 500, json: async () => ({}) }) as Response))
    render(<MemoryRouter initialEntries={['/search']}><SearchPage /></MemoryRouter>)
    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toContain('检索索引暂不可用')
  })
})
