import { useEffect, useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router'
import Markdown from 'react-markdown'
import { siteGet, FAMILIES } from '../lib/siteApi'
import { loadTermLinks, loadTiaowenEntries, tiaowenAnchorId, type TermLinkRow, type TiaowenEntry } from '../lib/search-index'
import { ListPagination } from '../components/ListPagination'
import { paginateList } from '../lib/list-pagination'

function useLoaded<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string>('')
  const load = () => {
    setError('')
    fn().then(setData).catch((e) => {
      setData(null)
      setError(String(e instanceof Error ? e.message : e))
    })
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, deps)
  return { data, error, retry: () => { load() } }
}

export function DocsIndex() {
  const { family } = useParams()
  const fam = FAMILIES.find((f) => f.key === family)
  const [params, setParams] = useSearchParams()
  const { data, error } = useLoaded(
    () => siteGet<{
      documents: { slug: string; filename: string; display_name: string; version: string; sha256_16: string }[]
    }>(`/docs/${family}`),
    [family],
  )
  const pageSlice = paginateList(data?.documents ?? [], params.get('page'))
  const setPage = (page: number) => {
    const next = new URLSearchParams(params)
    if (page <= 1) next.delete('page')
    else next.set('page', String(page))
    setParams(next)
  }
  if (error) return <div className="py-24 text-center text-destructive">加载失败：{error}</div>
  if (!data) return <div className="py-24 text-center text-muted-foreground">加载中…</div>
  return (
    <div className="mx-auto max-w-3xl px-6 py-12">
      <Link to="/docs" className="text-sm text-muted-foreground">← 全部文档</Link>
      <h1 className="mt-2 text-2xl font-bold">{fam?.label ?? family}（{data.documents.length} 件）</h1>
      {data.documents.length === 0 ? (
        <p className="mt-6 text-muted-foreground">该族暂无入库文档。</p>
      ) : (
        <>
          <ul className="mt-6 divide-y rounded-lg border">
            {pageSlice.items.map((d) => (
              <li key={d.slug}>
                <Link to={`/docs/${family}/${d.slug}`} className="block px-4 py-3 hover:bg-muted">
                  <div className="font-medium">{d.display_name ?? d.slug}</div>
                  <div className="text-xs text-muted-foreground">{d.slug} · {d.version} · {d.sha256_16}</div>
                </Link>
              </li>
            ))}
          </ul>
          <ListPagination
            testidPrefix="docs"
            page={pageSlice.page}
            totalItems={pageSlice.totalItems}
            totalPages={pageSlice.totalPages}
            notice={pageSlice.notice}
            onPageChange={setPage}
          />
        </>
      )}
    </div>
  )
}

export default function DocsHome() {
  return (
    <div className="mx-auto max-w-3xl px-6 py-12">
      <h1 className="text-2xl font-bold">文档库</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        内部试运行版 · 本库各族内容持续入库，点开即读
      </p>
      <div className="mt-4 rounded-md border bg-muted/50 px-4 py-3 text-sm">
        <strong>怎么用</strong>
        <p className="mt-1 text-muted-foreground">
          ① 先在下方各族中点开要找的那一类；② 族内按标题浏览，点开即读全文；③ 读完可用浏览器返回，回到族内继续看；④ 需要全站检索，用页顶搜索。
        </p>
      </div>
      <p className="mt-2 rounded-md border bg-muted/50 px-4 py-2 text-xs text-muted-foreground">
        分工（在册口径）：文档库＝制度／条例／指引／章程／规则／办法／说明／示例／帮助；理论／白皮书／术语／知识图谱／思维协议／文献请走「知识库」（/library，原名文库，路由不变）。
      </p>
      <p className="mt-3 rounded-md border bg-muted/50 px-4 py-3 text-sm">
        <strong>受邀进入：</strong>建设期站点凭邀请码进入。邀请码凭人工发放——按 TDCA 管理方 指令由系统生成，由 TDCA 管理方 转交受邀者；到期失效，不回收。
      </p>
      <div className="mt-6 rounded-md border px-4 py-3 text-sm">
        <strong>本库各族</strong>
        <p className="mt-1 text-muted-foreground">
          各族职责见下方族卡片；要照着办的进文档库；要读懂为什么的进知识库 —— 白皮书／论文／素材库／周刊请走「知识库」（/library，路由不变）。
        </p>
      </div>
      <div className="mt-8 grid gap-4 sm:grid-cols-2">
        {FAMILIES.map((f) => (
          <Link key={f.key} to={`/docs/${f.key}`} className="rounded-lg border p-5 hover:bg-muted">
            <div className="font-bold">{f.label}</div>
            <div className="mt-1 text-sm text-muted-foreground">{f.desc}</div>
            <div className="mt-3 text-xs text-muted-foreground">进入 →</div>
          </Link>
        ))}
      </div>
    </div>
  )
}

export function DocDetail() {
  const { family, slug } = useParams()
  const location = useLocation()
  const fam = FAMILIES.find((f) => f.key === family)
  const { data, error } = useLoaded(
    () => siteGet<{
      display_name: string; content: string; filename: string; version: string; sha256_16: string
    }>(`/docs/${family}/${slug}`),
    [family, slug],
  )
  const [twAll, setTwAll] = useState<TiaowenEntry[] | null>(null)
  const [links, setLinks] = useState<TermLinkRow[] | null>(null)
  useEffect(() => {
    if (family !== 'regulation') return
    let alive = true
    loadTiaowenEntries().then((d) => { if (alive) setTwAll(d) })
    loadTermLinks().then((d) => { if (alive) setLinks(d) })
    return () => { alive = false }
  }, [family])
  const myTw = (twAll ?? []).filter((x) => x.slug === slug)
  useEffect(() => {
    if (!location.hash || !data) return
    const id = decodeURIComponent(location.hash.slice(1))
    const timer = window.setTimeout(() => {
      const el = document.getElementById(id)
      if (el) el.scrollIntoView()
    }, 50)
    return () => window.clearTimeout(timer)
  }, [location.hash, data, twAll])
  if (error) return <div className="py-24 text-center text-destructive">加载失败：{error}</div>
  if (!data) return <div className="py-24 text-center text-muted-foreground">加载中…</div>
  return (
    <div className="mx-auto max-w-4xl px-6 py-12">
      <nav aria-label="面包屑" className="text-sm text-muted-foreground">
        文档库 ›{' '}
        <Link to={`/docs/${family}`} className="hover:underline">{fam?.label ?? family}</Link>
        {' '}› {data.display_name}
      </nav>
      {family === 'regulation' && myTw.length > 0 && (
        <section data-testid="tiaowen-anchors-panel" className="mt-6 rounded-lg border p-4">
          <h2 className="text-base font-semibold">条文级定位与术语互链（共 {myTw.length} 条段）</h2>
          <p className="mt-1 text-xs text-muted-foreground">命中仅为字面匹配·未判义；点条号跳页内锚点，点术语进术语页看该词引用清单。</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {myTw.map((x) => (
              <a key={x.anchor} href={`#${tiaowenAnchorId(x)}`} className="rounded border px-1.5 py-px text-[11px] text-muted-foreground hover:bg-muted">
                {x.article_no === '未切分' ? '整件' : `第 ${x.article_no} 条`}
              </a>
            ))}
          </div>
          <div className="mt-4 space-y-3">
            {myTw.map((x) => {
              const aid = tiaowenAnchorId(x)
              const ts = (links ?? []).filter((r) => r.slug === x.slug && r.article === aid)
              return (
                <section key={x.anchor} id={aid} data-testid="tiaowen-anchor" className="rounded border bg-muted/30 p-3">
                  <h3 className="text-sm font-semibold">
                    {x.article_no === '未切分' ? `整件（未切分） · ${x.article_title}` : `第 ${x.article_no} 条 · ${x.article_title}`}
                    <span className="ml-2 text-xs font-normal text-muted-foreground">{x.bytes} B · 锚点 {aid}</span>
                  </h3>
                  <div className="mt-1 text-xs text-muted-foreground">
                    本条命中术语：{ts.length > 0 ? ts.map((r, i) => (
                      <span key={`${r.term}-${i}`}>
                        <Link to={`/terms?q=${encodeURIComponent(r.term)}`} className="text-primary hover:underline">{r.term}（{r.hits} 次）</Link>{i < ts.length - 1 ? '、' : ''}
                      </span>
                    )) : '无字面命中术语'}
                    <span className="ml-1">（字面命中·未判义）</span>
                  </div>
                </section>
              )
            })}
          </div>
        </section>
      )}
      <article className="prose prose-neutral mt-4 max-w-none dark:prose-invert">
        <Markdown>{data.content}</Markdown>
      </article>
      <footer className="mt-12 border-t pt-4 text-xs text-muted-foreground">
        源路径：{data.filename} · 版本 {data.version} · sha256_16 {data.sha256_16}
      </footer>
    </div>
  )
}
