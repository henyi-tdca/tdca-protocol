// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: USAP3-001 P1-1 — 大列表统一分页控件
// 约束矩阵: 只呈现 paginateList 已归一化的页态；上一页／下一页不越界；
//           总量、页数、非法与越界提示同屏可读，⛔ 改列表数据与交互语义。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================

interface ListPaginationProps {
  testidPrefix: string
  page: number
  totalItems: number
  totalPages: number
  notice: 'invalid' | 'out-of-range' | null
  onPageChange: (page: number) => void
}

export function ListPagination({ testidPrefix, page, totalItems, totalPages, notice, onPageChange }: ListPaginationProps) {
  if (totalItems === 0) return null
  return (
    <nav data-testid={`${testidPrefix}-pagination`} aria-label="列表分页" className="mt-3 border-t pt-3 text-xs text-muted-foreground">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span data-testid={`${testidPrefix}-page-status`} role="status">
          共 {totalItems} 条 · 第 {page}／{totalPages} 页 · 每页 20 条
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            data-testid={`${testidPrefix}-page-prev`}
            aria-label="上一页"
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
            className="rounded border px-3 py-1.5 disabled:cursor-not-allowed disabled:opacity-40"
          >
            上一页
          </button>
          <button
            type="button"
            data-testid={`${testidPrefix}-page-next`}
            aria-label="下一页"
            disabled={page >= totalPages}
            onClick={() => onPageChange(page + 1)}
            className="rounded border px-3 py-1.5 disabled:cursor-not-allowed disabled:opacity-40"
          >
            下一页
          </button>
        </div>
      </div>
      {notice === 'invalid' && <p role="status" className="mt-2 text-amber-700">页码无效，已按第 1 页显示。</p>}
      {notice === 'out-of-range' && <p role="status" className="mt-2 text-amber-700">页码超出范围，已按第 {page} 页显示。</p>}
    </nav>
  )
}
