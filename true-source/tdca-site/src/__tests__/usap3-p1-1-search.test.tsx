// USAP3-001 P1-1：检索分页及版本状态／版本／数据性质筛选
import { afterEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { SearchPage } from '@/pages/SearchPage'
import type { SearchIndexEntry } from '@/lib/search-index'

afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

function entry(i: number): SearchIndexEntry {
  return {
    title: `配置权 测试件 ${String(i).padStart(2, '0')}`,
    family: '制度',
    summary: '分页与筛选合成测试',
    keywords: [],
    url: `/docs/regulation/test-${i}`,
    version: i % 3 === 0 ? 'V1' : '',
    nature: i % 2 === 0 ? 'real' : 'simulated',
    body: '',
  }
}

describe('USAP3 P1-1 检索页', () => {
  it('25 条按 20＋5 分页；筛选回第 1 页并保持总量真实', async () => {
    const doc = {
      spec: 'TDCA-SEARCH-INDEX-V2', generated_at: '', generated_by: 'synthetic-test', sources: {},
      counts: { 制度: 25 }, total: 25, entries: Array.from({ length: 25 }, (_, i) => entry(i)),
    }
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      const u = String(url)
      if (u.includes('search-index.json')) return { ok: true, json: async () => doc } as Response
      if (u.includes('search-index.seg.articles.json')) return { ok: true, json: async () => ({ entries: [] }) } as Response
      return { ok: false, status: 404, json: async () => ({}) } as Response
    }))
    render(<MemoryRouter initialEntries={['/search?q=配置权']}><SearchPage /></MemoryRouter>)

    await waitFor(() => expect(screen.getAllByTestId('search-result')).toHaveLength(20))
    expect(screen.getByTestId('search-page-status').textContent).toContain('共 25 条 · 第 1／2 页')
    fireEvent.click(screen.getByTestId('search-page-next'))
    await waitFor(() => expect(screen.getAllByTestId('search-result')).toHaveLength(5))
    expect(screen.getByTestId('search-page-status').textContent).toContain('第 2／2 页')

    fireEvent.change(screen.getByTestId('search-nature-filter'), { target: { value: 'simulated' } })
    await waitFor(() => expect(screen.getAllByTestId('search-result')).toHaveLength(12))
    expect(screen.getByTestId('search-page-status').textContent).toContain('第 1／1 页')

    fireEvent.change(screen.getByTestId('search-version-filter'), { target: { value: 'V1' } })
    await waitFor(() => expect(screen.getAllByTestId('search-result')).toHaveLength(4))
    expect(screen.getByTestId('search-results').textContent).toContain('命中 4 条')

    fireEvent.change(screen.getByTestId('search-version-filter'), { target: { value: '全部' } })
    fireEvent.change(screen.getByTestId('search-version-status-filter'), { target: { value: '未标版本' } })
    await waitFor(() => expect(screen.getAllByTestId('search-result')).toHaveLength(8))
    expect(screen.getByTestId('search-results').textContent).toContain('命中 8 条')
  })
})
