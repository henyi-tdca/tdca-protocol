// USAP3-001 P1-1：公告与文档大列表分页接线（合成数据，不改数据面）
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { AnnouncementsPage } from '@/pages/Announcements'
import { DocsIndex } from '@/pages/Docs'

function envelope(payload: unknown) {
  return { data: payload, nca_watermark: 'sha256:test', ts: '2026-12-26T00:00:00Z', data_nature: 'real' }
}

const announcements = Array.from({ length: 25 }, (_, i) => ({
  announcement_id: `AN-synthetic-${i}`,
  title: `公告 ${String(i).padStart(2, '0')}`,
  body: '合成分页测试正文',
  published_at: '2026-12-26T00:00:00+08:00',
}))
const documents = Array.from({ length: 25 }, (_, i) => ({
  slug: `synthetic-${i}`, filename: `synthetic-${i}.md`, display_name: `文档 ${String(i).padStart(2, '0')}`,
  version: 'V1', sha256_16: '0123456789ABCDEF',
}))

beforeEach(() => {
  localStorage.clear()
  sessionStorage.clear()
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    const u = String(url)
    if (u.includes('/api/v1/me/dashboard')) return { ok: false, status: 401, json: async () => ({ detail: '未登录' }) } as Response
    if (u.includes('/api/v1/announcements/list')) {
      return { ok: true, status: 200, json: async () => envelope({ count: 25, announcements, note: '合成测试' }) } as Response
    }
    if (u.includes('/api/site/docs/regulation')) return { ok: true, status: 200, json: async () => ({ documents }) } as Response
    return { ok: false, status: 404, json: async () => ({}) } as Response
  }))
})
afterEach(() => vi.unstubAllGlobals())

describe('USAP3 P1-1 公告与文档分页', () => {
  it('公告非法页码回第 1 页；下一页只列其余 5 条', async () => {
    render(<MemoryRouter initialEntries={['/announcements?page=bad']}><AnnouncementsPage /></MemoryRouter>)
    await waitFor(() => expect(screen.getAllByText(/^公告 \d+$/)).toHaveLength(20))
    expect(screen.getByTestId('ann-page-status').textContent).toContain('共 25 条 · 第 1／2 页')
    expect(screen.getByText('页码无效，已按第 1 页显示。')).toBeInTheDocument()
    fireEvent.click(screen.getByTestId('ann-page-next'))
    await waitFor(() => expect(screen.getAllByText(/^公告 \d+$/)).toHaveLength(5))
    expect(screen.getByTestId('ann-page-status').textContent).toContain('第 2／2 页')
  })

  it('文档越界页归一到末页；总量仍为 25', async () => {
    render(
      <MemoryRouter initialEntries={['/docs/regulation?page=99']}>
        <Routes><Route path="/docs/:family" element={<DocsIndex />} /></Routes>
      </MemoryRouter>,
    )
    await waitFor(() => expect(screen.getAllByText(/^文档 \d+$/)).toHaveLength(5))
    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain('制度（25 件）')
    expect(screen.getByTestId('docs-page-status').textContent).toContain('第 2／2 页')
    expect(screen.getByText('页码超出范围，已按第 2 页显示。')).toBeInTheDocument()
  })
})
