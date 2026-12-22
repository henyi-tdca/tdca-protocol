// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: MIGRATE 批1 — 全站检索静态索引装载与本地排序
// 约束矩阵: L1SI206 MIGRATE-B1-001 §二（检索整块迁产线 ⛔迁产物；前端本地检索，
//          无后端无库；排序 标题＞摘要＞正文；同权重制度族优先；命中词高亮；
//          fail-closed：装载失败即 null，⛔ 臆造）
// 算法谱系: 自旧版 src/shared/search-index.ts 逐字移植（L1SI177 SITE-FIND-CODE-001 批3），
//           逻辑（分词 AND／档位／族优先／高亮切分）一字未改，仅水印头与 FC-ID 更新。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================

export interface SearchIndexEntry {
  title: string
  /** 制度·白皮书·论文·素材·术语·栏目（施工令 §一.A.1） */
  family: string
  /** 一行摘要 */
  summary: string
  keywords: string[]
  /** 站内路由（文档件 /docs/{family}/{件名}；术语 /terms；栏目页本站路径） */
  url: string
  /** 有则填（无则空串） */
  version: string
  /** real·simulated·synthetic */
  nature: string
  /** 正文纯文本摘录（截断，仅供命中排序，不在界面展开） */
  body: string
}

export interface SearchIndexDoc {
  spec: string
  generated_at: string
  generated_by: string
  sources: Record<string, string>
  counts: Record<string, number>
  total: number
  missing_exempt?: string[]
  entries: SearchIndexEntry[]
}

export const NATURE_LABEL: Record<string, string> = { real: '真实', simulated: '模拟', synthetic: '合成' }
export const NATURE_BADGE: Record<string, string> = {
  real: 'bg-emerald-600 text-white',
  simulated: 'bg-amber-600 text-white',
  synthetic: 'bg-slate-500 text-white',
}

/** 族排序权重：同权重制度族优先 */
const FAMILY_PRIORITY: Record<string, number> = { 制度: 0, 白皮书: 1, 论文: 2, 素材: 3, 术语: 4, 栏目: 5 }

const TIER_TITLE = 3
const TIER_SUMMARY = 2
const TIER_BODY = 1

let cache: Promise<SearchIndexDoc | null> | null = null

/** FRONTEND-PERF-001（L1SI207）：旁挂索引「清单＋按族分段」按需装载。
 *  清单无 entries 而有 segments 时，并行取全部分段合并后返回（对调用方同构）；
 *  任一分段失败即 null（fail-closed 不臆造）；旧单件形态（entries 直接在清单内）原样兼容。 */
async function loadFromManifest(doc: SearchIndexDoc & { segments?: { family: string; file: string; count: number }[] }): Promise<SearchIndexDoc | null> {
  const segs = doc.segments
  if (!segs || segs.length === 0) return null
  const base = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/'
  try {
    const parts = await Promise.all(
      // TERMLINK-ONLINE-001：第 14 段「条文」单独加载单独渲染，⛔ 并入旧 entries
      segs.filter((s) => s.family !== '条文').map((s) =>
        fetch(`${base}${s.file}`)
          .then((r) => (r.ok ? (r.json() as Promise<{ entries?: SearchIndexEntry[] }>) : null))
          .then((d) => (d && Array.isArray(d.entries) ? d.entries : null)),
      ),
    )
    if (parts.some((p) => p === null)) return null
    const { segments: _drop, ...rest } = doc
    return { ...rest, entries: parts.flatMap((p) => p as SearchIndexEntry[]) }
  } catch {
    return null
  }
}

/** 旁挂索引（public/search-index.json）一次性装载；失败即 null（fail-closed，不臆造） */
export function loadSearchIndex(): Promise<SearchIndexDoc | null> {
  if (!cache) {
    const base = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/'
    cache =
      typeof fetch === 'function'
        ? fetch(`${base}search-index.json`)
            .then((r) => (r.ok ? (r.json() as Promise<SearchIndexDoc & { segments?: { family: string; file: string; count: number }[] }>) : null))
            .then((doc) => {
              if (!doc) return null
              if (Array.isArray(doc.entries)) return doc // 旧单件形态（V1）兼容
              return loadFromManifest(doc)
            })
            .catch(() => null)
        : Promise.resolve(null)
  }
  return cache
}

/** 测试用：清缓存 */
export function __resetSearchIndexCacheForTest(): void {
  cache = null
}

// ---------------- TERMLINK-ONLINE-001：第 14 段「条文」与术语—条文互链（静态、不开端点） ----------------

/** 第 14 段六字段（键集恰六项；⛔ 增 summary/keywords/body/url/title） */
export interface TiaowenEntry {
  slug: string
  doc_title: string
  article_no: number | string
  article_title: string
  bytes: number
  anchor: string
}

/** 链接表行（恰五字段） */
export interface TermLinkRow {
  term: string
  slug: string
  article: string
  hits: number
  mark: string
}

export function tiaowenDocPath(slug: string): string {
  return `/docs/regulation/${slug}`
}

export function tiaowenAnchorId(entry: Pick<TiaowenEntry, 'article_no'>): string {
  return entry.article_no === '未切分' ? 'whole' : `art-${entry.article_no}`
}

export function tiaowenHref(entry: Pick<TiaowenEntry, 'slug' | 'article_no'>): string {
  return `${tiaowenDocPath(entry.slug)}#${tiaowenAnchorId(entry)}`
}

let twCache: Promise<TiaowenEntry[] | null> | null = null

/** 单独加载第 14 段（不走旧 entries 合并）；失败回 null，不影响旧检索 */
export function loadTiaowenEntries(): Promise<TiaowenEntry[] | null> {
  if (!twCache) {
    const base = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/'
    twCache = typeof fetch === 'function'
      ? fetch(`${base}search-index.seg.articles.json`)
          .then((r) => (r.ok ? (r.json() as Promise<{ entries?: TiaowenEntry[] }>) : null))
          .then((d) => (d && Array.isArray(d.entries) ? d.entries : null))
          .catch(() => null)
      : Promise.resolve(null)
  }
  return twCache
}

/** 条文段检索（只对 doc_title / article_title 字面 AND 匹配；旧 13 段排序不动） */
export function searchTiaowen(entries: TiaowenEntry[], query: string, limit = 50): TiaowenEntry[] {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean)
  if (terms.length === 0) return []
  const out: TiaowenEntry[] = []
  for (const e of entries) {
    const hay = `${e.doc_title} ${e.article_title}`.toLowerCase()
    if (terms.every((k) => hay.includes(k))) out.push(e)
  }
  out.sort((a, b) => {
    const c = a.doc_title.localeCompare(b.doc_title, 'zh')
    if (c !== 0) return c
    const na = typeof a.article_no === 'number' ? a.article_no : Number.MAX_SAFE_INTEGER
    const nb = typeof b.article_no === 'number' ? b.article_no : Number.MAX_SAFE_INTEGER
    return na - nb
  })
  return out.slice(0, limit)
}

let tlCache: Promise<TermLinkRow[] | null> | null = null

/** 静态链接表 termlink-links.json（一源两载体共同来源） */
export function loadTermLinks(): Promise<TermLinkRow[] | null> {
  if (!tlCache) {
    const base = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/'
    tlCache = typeof fetch === 'function'
      ? fetch(`${base}termlink-links.json`)
          .then((r) => (r.ok ? (r.json() as Promise<{ rows?: TermLinkRow[] } | TermLinkRow[]>) : null))
          .then((d) => {
            if (!d) return null
            if (Array.isArray(d)) return d
            return Array.isArray(d.rows) ? d.rows : null
          })
          .catch(() => null)
      : Promise.resolve(null)
  }
  return tlCache
}

export interface RankedEntry {
  entry: SearchIndexEntry
  tier: number
}

/**
 * 本地检索：空白分词为术语组，AND 语义；档位取各术语命中最高档（标题＞摘要＞正文）；
 * keywords 视同摘要档；排序 档位降序 → 族优先（制度在前） → 标题升序。
 */
export function searchEntries(entries: SearchIndexEntry[], query: string, limit = 50): RankedEntry[] {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean)
  if (terms.length === 0) return []
  const out: RankedEntry[] = []
  for (const e of entries) {
    const title = e.title.toLowerCase()
    const summary = e.summary.toLowerCase()
    const body = e.body.toLowerCase()
    const kw = e.keywords.join(' ').toLowerCase()
    let tier = 0
    let matched = true
    for (const t of terms) {
      const inTitle = title.includes(t)
      const inSummary = summary.includes(t) || kw.includes(t)
      const inBody = body.includes(t)
      if (!inTitle && !inSummary && !inBody) {
        matched = false
        break
      }
      tier = Math.max(tier, inTitle ? TIER_TITLE : inSummary ? TIER_SUMMARY : TIER_BODY)
    }
    if (matched) out.push({ entry: e, tier })
  }
  out.sort((a, b) => {
    if (b.tier !== a.tier) return b.tier - a.tier
    const fa = FAMILY_PRIORITY[a.entry.family] ?? 9
    const fb = FAMILY_PRIORITY[b.entry.family] ?? 9
    if (fa !== fb) return fa - fb
    return a.entry.title.localeCompare(b.entry.title, 'zh')
  })
  return out.slice(0, limit)
}

/** 高亮切分：按查询术语（长词优先）切出命中段，供 <mark> 渲染 */
export function splitForHighlight(text: string, query: string): { text: string; hit: boolean }[] {
  const terms = query
    .split(/\s+/)
    .filter(Boolean)
    .sort((x, y) => y.length - x.length)
  if (terms.length === 0) return [{ text, hit: false }]
  const esc = terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  const re = new RegExp(`(${esc.join('|')})`, 'gi')
  const parts: { text: string; hit: boolean }[] = []
  let last = 0
  for (const m of text.matchAll(re)) {
    const i = m.index ?? 0
    if (i > last) parts.push({ text: text.slice(last, i), hit: false })
    parts.push({ text: m[0], hit: true })
    last = i + m[0].length
  }
  if (last < text.length) parts.push({ text: text.slice(last), hit: false })
  return parts.length > 0 ? parts : [{ text, hit: false }]
}
