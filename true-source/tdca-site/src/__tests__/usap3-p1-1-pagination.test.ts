// USAP3-001 P1-1：分页纯函数边界（默认、空、非法、越界、末页）
import { describe, expect, it } from 'vitest'
import { LIST_PAGE_SIZE, paginateList } from '@/lib/list-pagination'

const rows = Array.from({ length: 45 }, (_, i) => i + 1)

describe('USAP3 P1-1 分页边界', () => {
  it('默认每页 20 条，保留原排序与总量', () => {
    const page = paginateList(rows, null)
    expect(LIST_PAGE_SIZE).toBe(20)
    expect(page.items).toEqual(rows.slice(0, 20))
    expect(page.totalItems).toBe(45)
    expect(page.totalPages).toBe(3)
    expect(page.notice).toBeNull()
  })

  it('末页 5 条；越界页归一到末页并提示', () => {
    const last = paginateList(rows, '3')
    expect(last.items).toEqual([41, 42, 43, 44, 45])
    const overflow = paginateList(rows, '999')
    expect(overflow.page).toBe(3)
    expect(overflow.items).toEqual(last.items)
    expect(overflow.notice).toBe('out-of-range')
  })

  it.each(['0', '-1', '1.5', 'abc', '1e2', ' 2'])('非法页码 %s 回第 1 页并提示', (raw) => {
    const page = paginateList(rows, raw)
    expect(page.page).toBe(1)
    expect(page.items).toHaveLength(20)
    expect(page.notice).toBe('invalid')
  })

  it('空结果为空集、第 1 页、0 总页，不臆造记录', () => {
    const page = paginateList([], '9')
    expect(page.items).toEqual([])
    expect(page.page).toBe(1)
    expect(page.totalItems).toBe(0)
    expect(page.totalPages).toBe(0)
  })
})
