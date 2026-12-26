// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: MIGRATE 批1 — /search 全站检索页（两态）
// 约束矩阵: L1SI206 MIGRATE-B1-001 §二.3（检索面接入：页面可达、关键词命中、
//          空结果有提示；两态：有结果／空结果＋三族入口；每条带族／版本／数据性质／
//          摘要一行；命中词高亮）＋ AMEND-1 移动通则（窄屏不折行、min-w-0、无固定宽）
// 并轨注记: 自旧版 src/pages/search.tsx 迁入——PageShell 改接新版组件
//           （title/dataSource/permission/description，⛔ 旧版 dataNature 属）；
//           视觉类名改书新版 tailwind 语义（border/bg-card/text-muted-foreground），
//           交互逻辑／data-testid／排序与高亮语义逐字保留。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { PageShell } from '@/components/PageShell'
import { ListPagination } from '@/components/ListPagination'
import { paginateList } from '@/lib/list-pagination'
import {
  loadSearchIndex,
  searchEntries,
  splitForHighlight,
  NATURE_BADGE,
  NATURE_LABEL,
  loadTiaowenEntries,
  searchTiaowen,
  tiaowenHref,
  type SearchIndexDoc,
  type TiaowenEntry,
} from '@/lib/search-index'

const TAG = 'inline-block rounded border bg-muted px-1.5 py-px text-[11px] text-muted-foreground'

function Highlight({ text, q }: { text: string; q: string }) {
  const parts = splitForHighlight(text, q)
  return (
    <>
      {parts.map((p, i) =>
        p.hit ? (
          <mark key={i} className="rounded-sm bg-yellow-200 px-0 text-inherit">
            {p.text}
          </mark>
        ) : (
          <span key={i}>{p.text}</span>
        ),
      )}
    </>
  )
}

/** 全站检索：静态索引（构建时生成）＋浏览器本地排序，无后端、无数据库 */
export function SearchPage() {
  const [params, setParams] = useSearchParams()
  const q = (params.get('q') ?? '').trim()
  const [input, setInput] = useState(q)
  const [doc, setDoc] = useState<SearchIndexDoc | null>(null)
  const [indexStatus, setIndexStatus] = useState<'loading' | 'ok' | 'fail'>('loading')
  const [tw, setTw] = useState<TiaowenEntry[] | null>(null)

  useEffect(() => {
    setInput(q)
  }, [q])

  useEffect(() => {
    let cancelled = false
    loadSearchIndex().then((d) => {
      if (cancelled) return
      setDoc(d)
      setIndexStatus(d ? 'ok' : 'fail')
    })
    loadTiaowenEntries().then((d) => {
      if (cancelled) return
      setTw(d)
    })
    return () => {
      cancelled = true
    }
  }, [])

  const results = useMemo(() => (doc && q ? searchEntries(doc.entries, q, doc.entries.length) : []), [doc, q])

  // USAP3-001 P1-1：仅在既有排序结果上筛选与分页，⛔ 改索引字段、检索算法和数据面。
  const FAMILY_OPTIONS = ['帮助', '操作指引', '制度', '白皮书', '论文', '素材', '术语', '栏目', '条文'] as const
  const [familyFilter, setFamilyFilter] = useState<string>('全部')
  const [versionStatusFilter, setVersionStatusFilter] = useState<string>('全部')
  const [versionFilter, setVersionFilter] = useState<string>('全部')
  const [natureFilter, setNatureFilter] = useState<string>('全部')
  const versionOptions = useMemo(
    () => Array.from(new Set(results.map((r) => r.entry.version).filter(Boolean))).sort((a, b) => a.localeCompare(b, 'zh')),
    [results],
  )
  const filtered = useMemo(
    () => results.filter((r) => {
      if (familyFilter === '条文') return false
      if (familyFilter !== '全部' && r.entry.family !== familyFilter) return false
      if (versionStatusFilter === '已标版本' && !r.entry.version) return false
      if (versionStatusFilter === '未标版本' && r.entry.version) return false
      if (versionFilter !== '全部' && r.entry.version !== versionFilter) return false
      if (natureFilter !== '全部' && r.entry.nature !== natureFilter) return false
      return true
    }),
    [results, familyFilter, versionStatusFilter, versionFilter, natureFilter],
  )
  const pageSlice = paginateList(filtered, params.get('page'))
  const setPage = (page: number) => {
    const next = new URLSearchParams(params)
    if (page <= 1) next.delete('page')
    else next.set('page', String(page))
    setParams(next)
  }
  const resetPage = () => setPage(1)
  const twResults = useMemo(() => (tw && q && (familyFilter === '全部' || familyFilter === '条文') ? searchTiaowen(tw, q) : []), [tw, q, familyFilter])
  const legacySum = Object.entries(doc?.counts ?? {}).reduce((acc, [k, v]) => (k === '条文' ? acc : acc + v), 0)
  const hasAnyResult = results.length > 0 || twResults.length > 0

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    const v = input.trim()
    setParams(v ? { q: v } : {})
  }

  return (
    <PageShell
      title="全站检索"
      titleTag="h1"
      dataSource="静态索引 search-index.json（构建时生成）＋浏览器本地检索"
      permission="公开（匿名可用）"
      description="帮助／操作指引／制度／白皮书／论文／素材／术语／栏目页的一框检索；排序 标题＞摘要＞正文，同权重制度族优先；结果带数据性质。"
    >
      <div className="space-y-3">
        {/* 搜索框：一行，窄屏不折行（AMEND-1 移动通则：flex-nowrap／min-w-0 flex-1／按钮 shrink-0） */}
        <form data-testid="search-form" onSubmit={onSubmit} className="flex flex-nowrap items-center gap-2">
          <input
            data-testid="search-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="输入关键词，如：确权、配置权、术语名…"
            aria-label="全站检索"
            className="h-9 min-w-0 flex-1 rounded-lg border bg-background px-3 text-sm text-foreground outline-none focus:border-primary"
          />
          <button
            data-testid="search-submit"
            type="submit"
            className="h-9 shrink-0 rounded-lg bg-primary px-4 text-sm text-primary-foreground hover:opacity-90"
          >
            搜索
          </button>
        </form>

        {indexStatus === 'loading' && <p className="text-sm text-muted-foreground">索引装载中…</p>}
        {indexStatus === 'fail' && (
          <p data-testid="search-fail-closed" role="alert" className="rounded bg-red-50 p-3 text-sm text-red-600">
            [fail-closed] 检索索引暂不可用，拒绝臆造结果，请稍后重试。
          </p>
        )}

        {indexStatus === 'ok' && !q && (
          <p data-testid="search-hint" className="text-sm text-muted-foreground">
            索引 {doc?.total} 条：帮助 {doc?.counts['帮助']} · 操作指引 {doc?.counts['操作指引']} · 制度{' '}
            {doc?.counts['制度']} · 白皮书 {doc?.counts['白皮书']} · 论文 {doc?.counts['论文']} · 素材{' '}
            {doc?.counts['素材']} · 术语 {doc?.counts['术语']} · 栏目 {doc?.counts['栏目']}
            （分族和＝
            {legacySum}）；另列：条文 {doc?.counts['条文'] ?? 0}（不并计）。输入关键词开始检索。
          </p>
        )}

        {indexStatus === 'ok' && q && results.length > 0 && (
          <section data-testid="search-results" aria-label="检索结果">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-xs text-muted-foreground">族筛选：</span>
              {['全部', ...FAMILY_OPTIONS].map((f) => (
                <button
                  key={f}
                  type="button"
                  data-testid={`search-family-${f}`}
                  aria-pressed={familyFilter === f}
                  onClick={() => { setFamilyFilter(f); resetPage() }}
                  className={`min-h-11 rounded border px-2 py-px text-[11px] sm:min-h-0 ${
                    familyFilter === f
                      ? 'border-primary bg-primary text-primary-foreground'
                      : 'border-border text-muted-foreground hover:bg-muted'
                  }`}
                >
                  {f}
                </button>
              ))}
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              <label>
                版本状态（非生效状态）{' '}
                <select
                  data-testid="search-version-status-filter"
                  value={versionStatusFilter}
                  onChange={(e) => { setVersionStatusFilter(e.target.value); resetPage() }}
                  className="rounded border bg-background px-2 py-1"
                >
                  <option>全部</option>
                  <option>已标版本</option>
                  <option>未标版本</option>
                </select>
              </label>
              <label>
                版本{' '}
                <select
                  data-testid="search-version-filter"
                  value={versionFilter}
                  onChange={(e) => { setVersionFilter(e.target.value); resetPage() }}
                  className="rounded border bg-background px-2 py-1"
                >
                  <option>全部</option>
                  {versionOptions.map((version) => <option key={version}>{version}</option>)}
                </select>
              </label>
              <label>
                数据性质{' '}
                <select
                  data-testid="search-nature-filter"
                  value={natureFilter}
                  onChange={(e) => { setNatureFilter(e.target.value); resetPage() }}
                  className="rounded border bg-background px-2 py-1"
                >
                  <option>全部</option>
                  <option value="real">真实(real)</option>
                  <option value="simulated">模拟(simulated)</option>
                  <option value="synthetic">合成(synthetic)</option>
                </select>
              </label>
            </div>
            <p className="mb-1 mt-2 text-xs text-muted-foreground">
              「{q}」命中 {filtered.length} 条（排序：标题＞摘要＞正文；同权重制度族优先）
            </p>
            {filtered.length === 0 ? (
              <p data-testid="search-filter-empty" className="rounded border border-dashed p-3 text-sm text-muted-foreground">
                当前筛选无结果，请调整族、版本状态、版本或数据性质。
              </p>
            ) : (
              <>
                {pageSlice.items.map((r) => (
                  <div
                    key={`${r.entry.family}:${r.entry.url}:${r.entry.title}`}
                    data-testid="search-result"
                    className="border-b border-dashed py-2.5 last:border-b-0"
                  >
                    <div className="truncate text-sm font-semibold text-card-foreground">
                      <Link to={r.entry.url} className="hover:underline">
                        <Highlight text={r.entry.title} q={q} />
                      </Link>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-1.5">
                      <span className={TAG}>{r.entry.family}</span>
                      <span className={TAG}>{r.entry.version || '在册'}</span>
                      <span className={`inline-block rounded px-1.5 py-px text-[11px] ${NATURE_BADGE[r.entry.nature] ?? 'bg-gray-400 text-white'}`}>
                        {NATURE_LABEL[r.entry.nature] ? `${NATURE_LABEL[r.entry.nature]}(${r.entry.nature})` : r.entry.nature}
                      </span>
                    </div>
                    <p className="mt-1 truncate text-xs text-muted-foreground">
                      摘要：<Highlight text={r.entry.summary} q={q} />
                    </p>
                  </div>
                ))}
                <ListPagination
                  testidPrefix="search"
                  page={pageSlice.page}
                  totalItems={pageSlice.totalItems}
                  totalPages={pageSlice.totalPages}
                  notice={pageSlice.notice}
                  onPageChange={setPage}
                />
              </>
            )}
          </section>
        )}

        {indexStatus === 'ok' && q && twResults.length > 0 && (
          <section data-testid="tiaowen-results" aria-label="条文检索结果" className="mt-3">
            <p className="mb-1 text-xs text-muted-foreground">
              条文（第 14 段）：命中 {twResults.length} 条（条号级定位；单列不并入上方旧段计数）
            </p>
            {twResults.map((x) => (
              <div key={x.anchor} data-testid="tiaowen-result" className="border-b border-dashed py-2.5 last:border-b-0">
                <div className="text-sm font-semibold text-card-foreground">
                  <Link to={tiaowenHref(x)} className="hover:underline">
                    {x.article_no === '未切分' ? `${x.doc_title}（整件）` : `${x.doc_title} · 第 ${x.article_no} 条`}
                  </Link>
                </div>
                <div className="mt-1 flex flex-wrap items-center gap-1.5">
                  <span className={TAG}>条文</span>
                  <span className={TAG}>{x.article_title}</span>
                  <span className={TAG}>{x.bytes} B</span>
                  <span className={TAG}>锚点 {x.anchor.split('#')[1]}</span>
                </div>
              </div>
            ))}
          </section>
        )}

        {indexStatus === 'ok' && q && !hasAnyResult && (
          <div data-testid="search-empty" role="alert" className="py-6 text-center">
            <p className="text-sm text-muted-foreground">没找到「{q}」相关结果——换个说法，或按族浏览。</p>
            <div className="mt-4 flex flex-wrap justify-center gap-3">
              <Link to="/docs/regulation" className="rounded-md border border-primary px-4 py-1.5 text-sm text-primary hover:bg-muted">
                制度
              </Link>
              <Link to="/docs/papers" className="rounded-md border border-primary px-4 py-1.5 text-sm text-primary hover:bg-muted">
                论文
              </Link>
              <Link to="/docs/cop-library" className="rounded-md border border-primary px-4 py-1.5 text-sm text-primary hover:bg-muted">
                素材
              </Link>
            </div>
          </div>
        )}
      </div>
    </PageShell>
  )
}
