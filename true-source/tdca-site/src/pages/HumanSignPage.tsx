import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router'
import { sessionToken } from '@/lib/client'

const API = '/api/v1/human-sign'
const KIND_OPTIONS = [
  { value: 'human_sign', label: '人类签署' },
  { value: 'ruling_confirm', label: '裁决与本人确认' },
]
const CONFIRM_KEYS = ['matter', 'who', 'when', 'permission', 'responsibility', 'withdrawal'] as const

type FormState = {
  kind: string
  title: string
  object_text: string
  opinion: string
  note: string
  deadline: string
  attachment_ids: string[]
}
type Attachment = { attachment_id: string; filename: string; size_bytes: number; sha256: string }
type SummaryRow = {
  receipt_id: string; version: number; kind: string; kind_label: string; state: string; status: string
  title: string; object_text: string; deadline: string; action: string; created_at: string; content_sha256: string
  can_withdraw: boolean; withdraw_deadline: string | null
}
type Receipt = SummaryRow & {
  fields: Omit<FormState, 'kind'>
  opinion_label: string
  attachments: Attachment[]
  nca_ref: string
  summary: Array<{ key: string; text: string }>
  history: SummaryRow[]
  notice: string
}
type Template = { kind: string; label: string; tier: string }

const emptyForm = (kind = 'human_sign'): FormState => ({
  kind, title: '', object_text: '', opinion: '', note: '', deadline: '', attachment_ids: [],
})
const emptyChecks = (): Record<string, boolean> => Object.fromEntries(CONFIRM_KEYS.map((k) => [k, false]))

async function callApi<T>(path: string, method: 'GET' | 'POST' = 'GET', body?: unknown): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  const ses = sessionToken()
  if (ses) headers.Authorization = ses
  const res = await fetch(API + path, {
    method,
    headers,
    body: method === 'POST' ? JSON.stringify(body ?? {}) : undefined,
  })
  const data = (await res.json().catch(() => ({}))) as T & { detail?: string }
  if (!res.ok) {
    const err = new Error(data.detail || `请求未成功（状态码 ${res.status}）`) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  return data
}

function toBase64(file: File): Promise<string> {
  return file.arrayBuffer().then((buf) => {
    const bytes = new Uint8Array(buf)
    let binary = ''
    for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
    return btoa(binary)
  })
}

export function HumanSignPage() {
  const [form, setForm] = useState<FormState>(() => emptyForm())
  const [templates, setTemplates] = useState<Template[]>([])
  const [todos, setTodos] = useState<SummaryRow[]>([])
  const [receipt, setReceipt] = useState<Receipt | null>(null)
  const [amendId, setAmendId] = useState<string | null>(null)
  const [checks, setChecks] = useState<Record<string, boolean>>(emptyChecks)
  const [queryId, setQueryId] = useState('')
  const [files, setFiles] = useState<Attachment[]>([])
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const refreshTodos = useCallback(async () => {
    const data = await callApi<{ todos: SummaryRow[] }>('/todos')
    setTodos(data.todos)
  }, [])

  useEffect(() => {
    if (!sessionToken()) return
    void (async () => {
      try {
        const t = await callApi<{ templates: Template[] }>('/templates')
        setTemplates(t.templates)
        await refreshTodos()
      } catch (e) {
        setError((e as Error).message)
      }
    })()
  }, [refreshTodos])

  function setField<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  function beginNew(kind: string) {
    setForm(emptyForm(kind))
    setAmendId(null)
    setFiles([])
    setReceipt(null)
    setChecks(emptyChecks())
    setError('')
    setNotice(`已选择「${KIND_OPTIONS.find((x) => x.value === kind)?.label || kind}」模板，请填写签署事项。`)
  }

  async function openReceipt(id: string) {
    const r = await callApi<Receipt>(`/receipts/${encodeURIComponent(id.trim())}`)
    setReceipt(r)
    setAmendId(null)
    setChecks(emptyChecks())
    setQueryId(id.trim())
    setError('')
    setNotice('')
  }

  function validateForm(): string {
    if (!form.title.trim()) return '请填写签署事项题名（必填）。'
    if (!form.object_text.trim()) return '请填写被签对象（必填）。'
    if (!['agree', 'disagree', 'conditional'].includes(form.opinion)) return '请选择意见：同意、不同意或附条件。'
    if (form.opinion === 'conditional' && !form.note.trim()) return '选择附条件时，条件或备注必填。'
    if (form.deadline && Number.isNaN(Date.parse(form.deadline))) return '期限须为带时区的 ISO 时间，例如 2027-01-31T17:00:00+08:00。'
    return ''
  }

  async function run(action: () => Promise<unknown>, okText = '') {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
      if (okText) setNotice(okText)
      await refreshTodos()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function saveForm() {
    const problem = validateForm()
    if (problem) {
      setError(problem)
      return
    }
    await run(async () => {
      const r = await callApi<Receipt>(amendId ? `/receipts/${encodeURIComponent(amendId)}/amend` : '/receipts', 'POST', form)
      setReceipt(r)
      setAmendId(null)
      setChecks(emptyChecks())
      setQueryId(r.receipt_id)
      setNotice(amendId ? '已追加新版本（旧版保留），请逐项确认新版本。' : `已收件，回执号 ${r.receipt_id}。请逐项确认后提交。`)
    })
  }

  async function upload(file: File | undefined) {
    if (!file) return
    await run(async () => {
      const a = await callApi<Attachment>('/attachments', 'POST', { filename: file.name, content_base64: await toBase64(file) })
      setFiles((prev) => [...prev, a])
      setField('attachment_ids', [...form.attachment_ids, a.attachment_id])
    }, `附件 ${file.name} 已收入私域并通过类型、大小校验。`)
  }

  function removeAttachment(aid: string) {
    setFiles((prev) => prev.filter((x) => x.attachment_id !== aid))
    setField('attachment_ids', form.attachment_ids.filter((x) => x !== aid))
  }

  async function confirmSubmit() {
    if (!receipt || !CONFIRM_KEYS.every((k) => checks[k])) {
      setError('六项确认须逐项全部勾选后方可提交。')
      return
    }
    await run(async () => {
      const r = await callApi<Receipt>(`/receipts/${encodeURIComponent(receipt.receipt_id)}/confirm`, 'POST', { confirmations: checks })
      setReceipt(r)
      setChecks(emptyChecks())
    }, '本人确认已提交并生效：已生成存证与回执记录。')
  }

  function startAmend(r: Receipt) {
    setForm({
      kind: r.kind, title: r.fields.title, object_text: r.fields.object_text, opinion: r.fields.opinion,
      note: r.fields.note, deadline: r.fields.deadline, attachment_ids: [...r.fields.attachment_ids],
    })
    setFiles(r.attachments)
    setAmendId(r.receipt_id)
    setReceipt(null)
    setChecks(emptyChecks())
    setNotice('正在追加更正：提交后会生成新版本，旧版本保留；须重新六项确认。')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function withdraw(r: Receipt) {
    await run(async () => {
      const out = await callApi<Receipt>(`/receipts/${encodeURIComponent(r.receipt_id)}/withdraw`, 'POST', { reason: '' })
      setReceipt(out)
    }, '本提交件已在 24 小时窗内撕回：留痕未删，历史版本全部保留。')
  }

  async function downloadAttachment(a: Attachment) {
    await run(async () => {
      const headers: Record<string, string> = {}
      const ses = sessionToken()
      if (ses) headers.Authorization = ses
      const res = await fetch(`${API}/attachments/${encodeURIComponent(a.attachment_id)}`, { headers })
      if (!res.ok) throw new Error(`附件取回失败（${res.status}）`)
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = a.filename
      link.click()
      URL.revokeObjectURL(url)
    })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <header className="rounded-xl border bg-card p-6 shadow-sm">
        <p className="text-xs text-muted-foreground">A 档 · 私域本人签署 · 两类共用一套骨架</p>
        <h1 className="mt-1 text-xl font-bold">人类签署页</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          用于「人类签署」与「裁决与本人确认」。签署效来自登录会话、本人六项确认与回执号；附件与内容只在本人私域可见。
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          <button type="button" onClick={() => beginNew('human_sign')} className="rounded bg-primary px-4 py-2 text-sm text-primary-foreground">发起人类签署</button>
          <button type="button" onClick={() => beginNew('ruling_confirm')} className="rounded bg-primary px-4 py-2 text-sm text-primary-foreground">发起裁决与本人确认</button>
        </div>
      </header>

      {error && <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {notice && <p role="status" aria-live="polite" className="rounded border bg-muted/40 p-3 text-sm">{notice}</p>}

      <section className="rounded-xl border bg-card p-6" data-testid="human-sign-todos">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold">本人待签事项</h2>
          <span className="text-xs text-muted-foreground">登录后可见；匿名接口一律拒绝</span>
        </div>
        {todos.length === 0 ? <p className="mt-3 text-sm text-muted-foreground">当前没有待签或已收待确认事项，可从上方两类模板发起。</p> : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead><tr><th className="p-2">题名</th><th className="p-2">对象</th><th className="p-2">期限</th><th className="p-2">状态</th><th className="p-2">操作</th></tr></thead>
              <tbody>{todos.map((t) => (
                <tr key={t.receipt_id} className="border-t">
                  <td className="p-2">{t.title}</td><td className="p-2">{t.object_text}</td>
                  <td className="p-2">{t.deadline || '未填'}</td><td className="p-2">{t.status}</td>
                  <td className="p-2"><button type="button" onClick={() => void run(() => openReceipt(t.receipt_id))} className="rounded border px-2 py-1">打开</button></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-xl border bg-card p-6" data-testid="human-sign-form">
        <h2 className="text-base font-bold">{amendId ? '追加更正（新版本）' : '模板表单'}</h2>
        <p className="mt-1 text-xs text-muted-foreground">带 * 为必填；每个字段下方给出一句说明和合法示例。提交前会在本地与服务器各校验一次。</p>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <label className="text-sm">
            签署类型
            <select aria-label="签署类型" value={form.kind} disabled={Boolean(amendId)} onChange={(e) => setField('kind', e.target.value)} className="mt-1 w-full rounded border px-3 py-2">
              {KIND_OPTIONS.map((x) => <option key={x.value} value={x.value}>{x.label}</option>)}
            </select>
            <span className="mt-1 block text-xs text-muted-foreground">说明：两类共用下方骨架；追加更正时类型不可更换。示例：人类签署。</span>
          </label>
          <label className="text-sm">
            签署事项题名 *
            <input aria-label="签署事项题名" value={form.title} onChange={(e) => setField('title', e.target.value)} placeholder="2027 年度场景接入确认" className="mt-1 w-full rounded border px-3 py-2" />
            <span className="mt-1 block text-xs text-muted-foreground">说明：一句话写清本次事项。合法示例：2027 年度场景接入确认。</span>
          </label>
          <label className="text-sm md:col-span-2">
            被签对象 *
            <input aria-label="被签对象" value={form.object_text} onChange={(e) => setField('object_text', e.target.value)} placeholder="场景接入方案 V1.2" className="mt-1 w-full rounded border px-3 py-2" />
            <span className="mt-1 block text-xs text-muted-foreground">说明：写清文件、方案或事项及版本。合法示例：场景接入方案 V1.2（含内容哈希前 16 位）。</span>
          </label>
          <fieldset className="text-sm md:col-span-2">
            <legend className="font-medium">意见 *</legend>
            <div className="mt-1 flex flex-wrap gap-5">
              {[['agree', '同意'], ['disagree', '不同意'], ['conditional', '附条件']].map(([v, label]) => (
                <label key={v} className="inline-flex items-center gap-1"><input type="radio" name="opinion" checked={form.opinion === v} onChange={() => setField('opinion', v)} />{label}</label>
              ))}
            </div>
            <p className="mt-1 text-xs text-muted-foreground">说明：三选一；附条件须写明条件。合法示例：附条件＋“限首次试运行一个月”。</p>
          </fieldset>
          <label className="text-sm md:col-span-2">
            条件或备注{form.opinion === 'conditional' ? ' *' : ''}
            <textarea aria-label="条件或备注" value={form.note} onChange={(e) => setField('note', e.target.value)} placeholder="限首次试运行一个月，期满须另行确认" className="mt-1 h-24 w-full rounded border p-3" />
            <span className="mt-1 block text-xs text-muted-foreground">说明：附条件时必填，其他意见可写范围与保留说明。合法示例：仅限场景登记类事项。</span>
          </label>
          <label className="text-sm md:col-span-2">
            期限（可留空）
            <input aria-label="期限" value={form.deadline} onChange={(e) => setField('deadline', e.target.value)} placeholder="2027-01-31T17:00:00+08:00" className="mt-1 w-full rounded border px-3 py-2" />
            <span className="mt-1 block text-xs text-muted-foreground">说明：目标完成时间，带时区；它与 24 小时撕回窗是两件事。合法示例：2027-01-31T17:00:00+08:00。</span>
          </label>
          <div className="text-sm md:col-span-2">
            <label>
              附件（可留空）
              <input aria-label="附件" type="file" accept=".pdf,.txt,.md,.json,.zip,.png,.jpg,.jpeg" onChange={(e) => void upload(e.target.files?.[0])} className="mt-1 block" />
            </label>
            <p className="mt-1 text-xs text-muted-foreground">说明：私域收件，最多 5 个，每个不超过 2MB；支持 PDF／TXT／MD／JSON／ZIP／PNG／JPG，拒收时会显示具体原因。示例：sign-evidence.pdf。</p>
            {files.length > 0 && <ul className="mt-2 space-y-1 text-xs">{files.map((a) => (
              <li key={a.attachment_id} className="flex flex-wrap items-center gap-2 rounded bg-muted/30 p-2">
                <span>{a.filename}（{a.size_bytes} 字节，sha256 {a.sha256.slice(0, 16)}…）</span>
                <button type="button" onClick={() => removeAttachment(a.attachment_id)} className="rounded border px-2">本次不附</button>
              </li>
            ))}</ul>}
          </div>
        </div>
        <button type="button" disabled={busy} onClick={() => void saveForm()} className="mt-5 rounded bg-primary px-4 py-2 text-sm text-primary-foreground" data-testid="human-sign-save">
          {amendId ? '提交追加更正并取得新版本' : '保存收件并取得回执号'}
        </button>
      </section>

      <section className="rounded-xl border bg-card p-6" data-testid="human-sign-query">
        <h2 className="text-base font-bold">凭回执号查询</h2>
        <p className="mt-1 text-xs text-muted-foreground">只可查本人回执。状态四态：已收／待签／已生效／已撤；匿名不可查。</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <label className="flex-1 text-sm">回执号
            <input aria-label="查询回执号" value={queryId} onChange={(e) => setQueryId(e.target.value)} placeholder="HW-…" className="mt-1 w-full rounded border px-3 py-2" />
          </label>
          <button type="button" disabled={busy || !queryId.trim()} onClick={() => void run(() => openReceipt(queryId))} className="self-end rounded bg-primary px-4 py-2 text-sm text-primary-foreground">查询状态</button>
        </div>
      </section>

      {receipt && (
        <section className="space-y-5 rounded-xl border bg-card p-6" data-testid="human-sign-confirm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold">确认与回执</h2>
            <span data-testid="human-sign-status" className="rounded bg-muted px-3 py-1 text-sm font-medium">{receipt.status}</span>
          </div>
          <p className="text-sm">回执号：<code data-testid="human-sign-receipt-id" className="font-semibold">{receipt.receipt_id}</code>　版本：v{receipt.version}</p>
          <p className="text-xs text-muted-foreground">存证引用：{receipt.nca_ref}　内容哈希：{receipt.content_sha256.slice(0, 16)}…</p>

          <div className="rounded-lg border bg-muted/20 p-4">
            <h3 className="text-sm font-semibold">人话摘要（六项）</h3>
            <ul className="mt-2 space-y-2 text-sm">{receipt.summary.map((s) => <li key={s.key}>{s.text}</li>)}</ul>
          </div>

          {(receipt.state === 'received' || receipt.state === 'pending_sign') && (
            <div className="space-y-2" data-testid="human-sign-six-checks">
              <h3 className="text-sm font-semibold">逐项点确认（全部勾选后才可提交）</h3>
              {receipt.summary.map((s) => (
                <label key={s.key} className="flex items-start gap-2 text-sm">
                  <input type="checkbox" aria-label={`确认 ${s.key}`} checked={Boolean(checks[s.key])} onChange={(e) => setChecks((prev) => ({ ...prev, [s.key]: e.target.checked }))} />
                  <span>我确认{s.text}</span>
                </label>
              ))}
              <button type="button" disabled={busy || !CONFIRM_KEYS.every((k) => checks[k])} onClick={() => void confirmSubmit()} className="rounded bg-primary px-4 py-2 text-sm text-primary-foreground" data-testid="human-sign-confirm-submit">提交本人确认并生成存证</button>
            </div>
          )}

          <div className="rounded border p-3 text-sm">
            <p className="font-medium">对象与当前内容</p>
            <p className="mt-1">题名：{receipt.fields.title}；被签对象：{receipt.fields.object_text}；意见：{receipt.opinion_label}；备注：{receipt.fields.note || '无'}；期限：{receipt.fields.deadline || '未填'}</p>
            {receipt.attachments.length > 0 && (
              <ul className="mt-2 space-y-1">
                {receipt.attachments.map((a) => (
                  <li key={a.attachment_id}>
                    <button type="button" onClick={() => void downloadAttachment(a)} className="text-primary underline">取回 {a.filename}（{a.size_bytes} 字节）</button>
                    {receipt.state === 'revoked' && (
                      <span data-testid="human-sign-void-badge" className="ml-2 rounded bg-gray-200 px-2 py-0.5 text-xs font-medium text-gray-700">已作废留档</span>
                    )}
                    <span> · sha256 {a.sha256}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
            <p className="font-semibold">追加与撕回：两种动作分清</p>
            <p className="mt-1">{receipt.notice}</p>
            {receipt.state === 'effective' && (
              <div className="mt-3 flex flex-wrap gap-3">
                <button type="button" disabled={busy || !receipt.can_withdraw} onClick={() => void withdraw(receipt)} className="rounded border border-red-300 bg-white px-3 py-2 text-red-700" data-testid="human-sign-withdraw">撕回提交件（24 小时内）</button>
                <button type="button" disabled={busy} onClick={() => startAmend(receipt)} className="rounded border bg-white px-3 py-2" data-testid="human-sign-amend">追加更正（出新版，旧版保留）</button>
              </div>
            )}
            {!receipt.can_withdraw && receipt.state === 'effective' && <p className="mt-2 text-xs">已超过 24 小时撕回窗：请使用追加更正，旧版仍保留。</p>}
            <p className="mt-3 text-xs">授权 revoke 是撤销授权卡、始终可办，不受 24 小时窗限制。<Link to="/delegation" className="underline">前往原智能体代办授权入口</Link>（本页不改动该实现）。</p>
          </div>

          <div className="text-xs">
            <h3 className="text-sm font-semibold">本人历史版本（只增不改）</h3>
            <ul className="mt-2 space-y-1">{receipt.history.map((h) => <li key={`${h.version}`}>v{h.version} · {h.status} · {h.action} · {h.created_at} · 哈希 {h.content_sha256.slice(0, 16)}…</li>)}</ul>
          </div>
        </section>
      )}

      <p className="text-xs text-muted-foreground">模板数：{templates.length || 2}。本人数据与附件不会进入匿名公开列表；本页也不替代原授权页或条件卡。</p>
    </div>
  )
}

export default HumanSignPage
