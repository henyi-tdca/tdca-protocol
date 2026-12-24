// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: MERGEALL-001 D组「闭环结算」专栏面验证
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI238-MERGEALL-001 §五——
//   三验：① 列表可点（六件逐件 a[href^="/api/public/docs/regulation/"]·⛔死链空页）
//         ② 正文可读（链接指向公开只读白名单面·件名与在册净名一致）
//         ③ 题名净名且与公告一致（栏名与六题名⛔带编号⛔带版本号）
//   内容约：六件人读版·⛔机读版⛔旧版⛔内部件；栏名「闭环结算」
// =============================================================================
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { ClosedLoopSettlementPage } from '@/pages/ClosedLoopSettlement'
import PAGE_META from '@/pages/page-meta.json'
import { ROUTE_PATHS } from '@/pages/PagesIndex'

describe('MERGEALL-001 D组：闭环结算专栏面', () => {
  it('三验①：六件列表逐件可点（链接指向公开只读白名单面·⛔死链空页）', () => {
    render(<MemoryRouter><ClosedLoopSettlementPage /></MemoryRouter>)
    const links = screen.getAllByTestId('cls-doc-link')
    expect(links).toHaveLength(6)
    const hrefs = links.map((a) => a.getAttribute('href') ?? '')
    for (const h of hrefs) expect(h.startsWith('/api/public/docs/regulation/')).toBe(true)
    const expectNames = [
      '闭环结算条例', '闭环结算管理办法', '闭环结算操作规范',
      '闭环结算流程', '闭环结算模板集', '闭环结算材料清单',
    ]
    for (const n of expectNames) {
      const hit = hrefs.some((h) => decodeURIComponent(h).includes(`${n}.md`))
      expect(hit).toBe(true)
    }
  })

  it('三验③：题名净名（⛔带编号⛔带版本号）且栏名「闭环结算」', () => {
    render(<MemoryRouter><ClosedLoopSettlementPage /></MemoryRouter>)
    const texts = screen.getAllByTestId('cls-doc-link').map((a) => a.textContent ?? '')
    expect(texts).toHaveLength(6)
    for (const t of texts) {
      expect(t).not.toMatch(/TDCA-/)
      expect(t).not.toMatch(/V\d/)
      expect(t).not.toMatch(/-\d{3}/)
    }
  })

  it('站点地图在册：/closed-loop-settlement 入 PAGE_META 且 ROUTE_PATHS（公开面）', () => {
    expect(ROUTE_PATHS).toContain('/closed-loop-settlement')
    const m = PAGE_META.find((x) => x.path === '/closed-loop-settlement')
    expect(m?.title).toBe('闭环结算')
    expect(m?.permission).toBe('公开')
  })
})
