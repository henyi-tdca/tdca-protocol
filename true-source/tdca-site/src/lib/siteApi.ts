// tdca-site 期 1 内部 API 助手
// ACCESS-FIX-001-AMEND-1 交付一：页面口令门已撤（不再发 x-tdca-site-gate；公开面无口令提示）
const WRITE_KEY = 'tdca_site_write'

// 写令牌（B-4 写鉴权）：仅存 sessionStorage，不落任何文件/产物
export function getWriteToken(): string {
  return sessionStorage.getItem(WRITE_KEY) ?? ''
}

export function setWriteToken(v: string): void {
  if (v) sessionStorage.setItem(WRITE_KEY, v)
  else sessionStorage.removeItem(WRITE_KEY)
}

async function siteFetch(path: string, init: RequestInit = {}): Promise<Response> {
  return fetch(`/api/site${path}`, {
    ...init,
    headers: {
      ...(getWriteToken() ? { Authorization: `TDCA-CRT-${getWriteToken()}`, 'X-TDCA-Token-Type': 'execution' } : {}),
      ...(init.headers || {}),
    },
  })
}

export async function siteGet<T>(path: string): Promise<T> {
  const res = await siteFetch(path)
  if (!res.ok) throw new Error(`API ${res.status}`)
  return (await res.json()) as T
}

export async function sitePost<T>(path: string, body: unknown, extraHeaders?: Record<string, string>): Promise<T> {
  const res = await siteFetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(extraHeaders || {}) },
    body: JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw Object.assign(new Error(`API ${res.status}`), { status: res.status, data })
  return data as T
}

export const FAMILIES: { key: string; label: string; desc: string }[] = [
  { key: 'regulation', label: '制度', desc: '制度／条例／规则／办法／章程／指引' },
  { key: 'help', label: '帮助', desc: '说明／示例／帮助' },
  // DOCS-INDEX-001：操作指引族入文档列表（在册后端 /api/site/docs/ops-guides 已列 17 件；
  // 标签与描述对齐 tdca-frontend DOCS-FAMILY-001 口径，⛔ 另造列表数据）
  { key: 'ops-guides', label: '操作指引', desc: '步骤／做法／操作指引' },
  // NOTICEFAM-001（L1SI242，GSEQ-9943）：notice 族（说明与通知）入文档库族清单——
  // 后端 /api/site/docs/notice 已列 5 件（另编非制度件，源目录仍 docs/regulations/）；
  // 标签对齐后端族名「说明与通知」口径（⛔ 另造列表数据）
  { key: 'notice', label: '说明与通知', desc: '说明／通知类另编件（非制度族）' },
  // DOCSFAM-003（L1SI245）：cop-library 族入文档列表——后端 /api/site/docs/cop-library 已列（884 件）；
  // 标签「素材库」照智库裁 1（⛔ 另造列表数据，件数仍以接口为单一事实源）
  { key: 'cop-library', label: '素材库', desc: '素材／组件／模板库件' },
  // papers／whitepapers 中文标签同办（DOCSFAM-003 裁 1 附带项；后端两族接口已列 35／在册件）
  { key: 'papers', label: '论文', desc: '研究论文' },
  { key: 'whitepapers', label: '白皮书', desc: '白皮书' },
  // EXT3WEB-001（2026-12-09，依 TDCA-WITNESS-EXEC-L1SI246-EXT3-R-001 R-1 开面裁
  // ＋HANDOFF-EXEC-L1SI246-NEXT-001 A-2；⛔ 另造列表数据，件数以接口为单一事实源）：
  // 「外部规则」族入文档列表——后端 /api/public/docs/ext-rules 已列 2 件（裁判要点摘录·工信厅信管函459号）
  { key: 'ext-rules', label: '外部规则', desc: '外部法规政策·裁判要点摘录' },
]
