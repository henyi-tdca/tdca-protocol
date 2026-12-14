// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: 二期改版批2块二 — 「帮助与联系」（复用文档库「帮助」族＋联系块）
// 约束矩阵: TDCA-FINAL-SITE-PHASE2-REVAMP-001-B2 §二块二（帮助与联系＝复用文档库「帮助」族＋联系块）
// 口径: ⛔ 不新造内容——帮助条目动态读 /api/site/docs/help；联系块未入站则如实空栏（空栏为常态，不预置）
// 追平批B1（L1SI206-PARITY-B1）：旧版权直拷；接缝＝PageShell 别名＋docs 助手三件
//   （PublicDocList/docTitle/EMPTY_DOC_LIST）原在旧版 docs.tsx 导出、新站无对应导出，遂按原定义内联本件（定义逐字不动）
// =============================================================================
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { PageShell } from '@/components/PageShell'

/** 公开只读面封套（public_docs_ops）：列表 documents[]／详情 content——定义照旧版 docs.tsx 逐字 */
interface PublicDocMeta {
  family: string
  slug: string
  filename: string
  version: string
  bytes: number
  sha256: string
  sha256_16: string
}
interface PublicDocList {
  family: string
  count: number
  documents: PublicDocMeta[]
}
/** 标题＝文件名去扩展名（⛔ 不猜测不伪造：新面无独立 title 字段） */
function docTitle(filename: string): string {
  return filename.replace(/\.(md|yaml|yml)$/, '')
}
/** 族内无件（404）如实视为空清单，⛔ 不当作故障 */
const EMPTY_DOC_LIST: PublicDocList = { family: '', count: 0, documents: [] }

interface HelpItem {
  slug: string
  title: string
}

/**
 * SITE2-001 步C：错误报告通道（只收不回）——形态①站内表单。
 * 纪律：⛔ 不收个人身份信息（无姓名/邮箱/电话字段，S-2）；回执只显「已收到」、
 * ⛔ 无「我们会回复」字样（S-6 证伪设计）；公开面只出条数（S-3），条数实时读后端、⛔ 预置。
 */
function ErrorReportForm() {
  const [body, setBody] = useState('')
  const [page, setPage] = useState('')
  const [state, setState] = useState<'idle' | 'sending' | 'received' | 'failed'>('idle')
  const [count, setCount] = useState<number | null>(null)

  useEffect(() => {
    let alive = true
    fetch('/api/site/error-reports/count')
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`API ${r.status}`))))
      .then((d) => alive && setCount((d as { count: number }).count))
      .catch(() => alive && setCount(null))
    return () => {
      alive = false
    }
  }, [state])

  const submit = () => {
    if (!body.trim() || state === 'sending') return
    setState('sending')
    fetch('/api/site/error-reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ body: body.trim(), page: page.trim() || null }),
    })
      .then((r) => {
        if (!r.ok) throw new Error(`API ${r.status}`)
        return r.json()
      })
      .then(() => {
        setState('received')
        setBody('')
        setPage('')
      })
      .catch(() => setState('failed'))
  }

  return (
    <div data-testid="error-report" className="mt-3 border-t border-gray-200 pt-3">
      <h4 className="mb-1 text-sm font-semibold text-gray-800">报告错误</h4>
      <p className="mb-2 text-xs text-gray-500">
        只收不回：投递后仅在此显示「已收到」，不另行答复；请勿填写姓名、联系方式等个人身份信息。
      </p>
      <textarea
        data-testid="error-report-body"
        value={body}
        onChange={(e) => setBody(e.target.value)}
        rows={3}
        maxLength={2000}
        placeholder="错误描述（必填，2000 字以内）"
        className="mb-2 w-full rounded border border-gray-300 p-2 text-sm"
      />
      <input
        data-testid="error-report-page"
        value={page}
        onChange={(e) => setPage(e.target.value)}
        maxLength={300}
        placeholder="出错页面路径（选填，如 /docs/ext-rules）"
        className="mb-2 w-full rounded border border-gray-300 p-2 text-sm"
      />
      <div className="flex items-center gap-3">
        <button
          type="button"
          data-testid="error-report-submit"
          onClick={submit}
          disabled={!body.trim() || state === 'sending'}
          className="rounded bg-blue-700 px-3 py-1.5 text-sm text-white disabled:opacity-40"
        >
          {state === 'sending' ? '投递中…' : '投递'}
        </button>
        {state === 'received' && (
          <span data-testid="error-report-receipt" className="text-sm text-green-700">已收到</span>
        )}
        {state === 'failed' && (
          <span data-testid="error-report-failed" className="text-sm text-red-600">投递未成功，请稍后重试</span>
        )}
      </div>
      <p data-testid="error-report-count" className="mt-2 text-xs text-gray-500">
        累计收到 {count ?? 0} 条
      </p>
    </div>
  )
}

export function HelpPage() {
  const [items, setItems] = useState<HelpItem[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    fetch('/api/site/docs/help')
      .then((r) => {
        if (!r.ok) {
          if (r.status === 404) return EMPTY_DOC_LIST as PublicDocList // 族内无件＝如实空栏，⛔ 不当作故障
          throw new Error(`API ${r.status}`)
        }
        return r.json()
      })
      .then(
        (d) =>
          alive &&
          setItems(
            ((d as PublicDocList).documents ?? []).map((doc) => ({
              slug: doc.slug,
              title: docTitle(doc.filename),
            })),
          ),
      )
      .catch((e) => alive && setError(String(e instanceof Error ? e.message : e)))
    return () => {
      alive = false
    }
  }, [])

  const contactItems = (items ?? []).filter((it) => it.title.includes('联系'))

  return (
    <PageShell
      title="帮助与联系"
      dataSource="GET /api/site/docs/help（只读面）"
      permission="公开"
      description="站点帮助与官方联系入口。帮助内容复用文档库「帮助」族；论坛暂不建、先定位。"
    >
      <div className="space-y-6">
        {/* 帮助族条目（动态，⛔ 不预置） */}
        <section data-testid="help-list">
          <h3 className="mb-2 text-sm font-semibold text-gray-800">帮助</h3>
          {/* UXWRITE-B6KICK-006（L1SI253）：标尺一句——照令审定版逐字落页（⛔改写⛔扩写）；
              前半月同义总令 §七、后半月照录否定句（SITE2-001 步D 同款「逐字⛔改字」先例） */}
          <p
            data-testid="help-ruler-line"
            className="mb-3 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-700"
          >
            可核的是动作，担责的是人——智能体所做之可核动作不等于人已担责
          </p>
          {error && (
            <p data-testid="help-fail-closed" className="rounded bg-red-50 p-3 text-sm text-red-600">
              [fail-closed] 帮助族暂不可用：{error}
            </p>
          )}
          {!error && items === null && <p className="text-sm text-gray-400">加载中…</p>}
          {!error && items !== null && items.length === 0 && (
            <p className="text-sm text-gray-500">帮助族暂无入库文档（空栏为常态）。</p>
          )}
          {!error && items !== null && items.length > 0 && (
            <ul className="divide-y divide-gray-100 rounded-lg border border-gray-200">
              {items.map((it) => (
                <li key={it.slug}>
                  <Link to={`/docs/help/${it.slug}`} className="block px-4 py-3 hover:bg-gray-50">
                    <div className="font-medium text-gray-800">{it.title}</div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* 联系块（⛔ 不预置联系渠道：帮助族含「联系」条目则列，无则如实空栏） */}
        <section data-testid="help-contact" className="rounded-lg border border-dashed border-gray-300 bg-gray-50 p-4">
          <h3 className="mb-2 text-sm font-semibold text-gray-800">联系</h3>
          {contactItems.length > 0 ? (
            <ul className="space-y-1 text-sm">
              {contactItems.map((it) => (
                <li key={it.slug}>
                  <Link to={`/docs/help/${it.slug}`} className="text-blue-700 underline hover:text-blue-900">
                    {it.title}
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-gray-500">
              官方联系渠道未入站（空栏为常态，不预置）；入站后自动在此列出。如需人工协助，可先试用右栏「AI 助手」。
            </p>
          )}

          {/* SITE2-001 步D：可投递联系方式＋统一责任限定语（逐字，⛔ 改字）——帮助页一处 */}
          <div data-testid="help-contact-email" className="mt-3 space-y-1 border-t border-gray-200 pt-3 text-sm">
            <p>
              可投递邮箱：<a className="text-blue-700 underline" href="mailto:2285029013@qq.com">2285029013@qq.com</a>
            </p>
            <p className="text-gray-600">本站内容为制度与工程说明，不构成法律意见；如发现错误，可致函 2285029013@qq.com，我们将按流程核处并在此公布收到条数。</p>
            <p className="text-xs text-gray-500">This site provides institutional and engineering documentation only and does not constitute legal advice. Errors may be reported to 2285029013@qq.com; we handle reports by process and publish the number received.</p>
          </div>

          {/* SITE2-001 步C：错误报告通道（只收不回）——形态①站内表单＋POST端点 */}
          <ErrorReportForm />

          {/* B-7（TDCA-HANDOFF-EXEC-L1SI254-UXWRITE-B7KICK-001 件④）：线索口径——帮助页一处 */}
          <div data-testid="help-clue-note" className="mt-3 border-t border-gray-200 pt-3">
            <h4 className="mb-1 text-sm font-semibold text-gray-800">提交线索</h4>
            <p className="text-xs text-gray-500">
              发现公示数字对不上、页面有错字、说法与制度件有出入，可提交线索；认定须另行动作。
              提交入口在<Link to="/contribute" className="text-blue-700 underline">我要贡献页</Link>（低门槛、无需先登记）；请勿附个人身份信息。
            </p>
          </div>
        </section>
      </div>
    </PageShell>
  )
}
