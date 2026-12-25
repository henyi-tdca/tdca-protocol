// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: USAP3-001 P1-1 — 大列表客户端分页边界
// 约束矩阵: 固定 20 条／页；保留调用方原排序与总量；空结果、越界页、非法页码显式化；
//           仅切分已取得的列表，⛔ 改接口、数据面、排序与筛选语义。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================

export const LIST_PAGE_SIZE = 20

export type PageNotice = 'invalid' | 'out-of-range' | null

export interface PageSlice<T> {
  items: T[]
  page: number
  pageSize: number
  totalItems: number
  totalPages: number
  notice: PageNotice
}

/** 仅接受十进制正整数页码；缺省为 1。空列表恒回第 1 页，越界回末页。 */
export function paginateList<T>(rows: T[], rawPage: string | null, pageSize = LIST_PAGE_SIZE): PageSlice<T> {
  if (!Number.isSafeInteger(pageSize) || pageSize <= 0) throw new Error('pageSize 须为正整数')
  const totalItems = rows.length
  const totalPages = Math.ceil(totalItems / pageSize)
  const valid = rawPage === null || (/^[1-9][0-9]*$/.test(rawPage) && Number.isSafeInteger(Number(rawPage)))
  let page = valid ? Number(rawPage ?? '1') : 1
  let notice: PageNotice = valid ? null : 'invalid'
  if (totalPages === 0) {
    page = 1
  } else if (page > totalPages) {
    page = totalPages
    notice = 'out-of-range'
  }
  const start = (page - 1) * pageSize
  return { items: rows.slice(start, start + pageSize), page, pageSize, totalItems, totalPages, notice }
}
