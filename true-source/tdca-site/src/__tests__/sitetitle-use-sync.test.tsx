// =============================================================================
// FC-ID: TDCA-FC-FRONTEND-002 | 目标函数: SITEFIX-001（L1SI238）处一乙案判据自证
// 约束矩阵: 令 §二之一——/use 两页 document.title 非首页壳值、互不相同、与页内题名语义一致
// =============================================================================
import { describe, expect, it } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import App from '../App'
import { DOCS_ROUTE_TITLES } from '../lib/route-titles'

async function renderAt(path: string) {
  const r = render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
  await waitFor(() => { expect(screen.queryByTestId('route-loading')).not.toBeInTheDocument() })
  return r
}

describe('SITEFIX-001 处一：/use 两路客户端 title 补齐（乙案）', () => {
  it('同步表登有两路，值照 PageShell 题名实读、互不相同', () => {
    expect(DOCS_ROUTE_TITLES['/use/upload']).toBe('交素材（上传一件）')
    expect(DOCS_ROUTE_TITLES['/use/agent']).toBe('代办登记（机器人只跑腿）')
    expect(DOCS_ROUTE_TITLES['/use/upload']).not.toBe(DOCS_ROUTE_TITLES['/use/agent'])
  })

  it('/use/upload 客户端导航后 document.title = 页题名（非首页壳值）', async () => {
    await renderAt('/use/upload')
    await waitFor(() => { expect(document.title).toBe('交素材（上传一件）') })
    expect(document.title).not.toBe('首页 · 三体可视化中心')
    expect(document.title).not.toBe('TDCA 官网 · 四层架构制度橱窗')
  })

  it('/use/agent 客户端导航后 document.title = 页题名（非首页壳值）', async () => {
    await renderAt('/use/agent')
    await waitFor(() => { expect(document.title).toBe('代办登记（机器人只跑腿）') })
    expect(document.title).not.toBe('首页 · 三体可视化中心')
    expect(document.title).not.toBe('TDCA 官网 · 四层架构制度橱窗')
  })
})
