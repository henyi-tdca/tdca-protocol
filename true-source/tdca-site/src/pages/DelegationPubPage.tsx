import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router'
import { sessionToken } from '@/lib/client'

export const DELEGATION_DECLARATIONS = [
  "智能体默认只代读你的条件卡并查在册条文、给出一句判读；责任主体是你（代理 ≠ 担责）",
  "未经授权、无执行令牌⛔代办；授权与执行令牌齐备时方可代办",
  "判读只引在册条文原文；无对应条文者答「在册无对应条文」；可随时一键撤销",
] as const

const COPY = {
  title: "智能体代办 · 条件判读入口",
  intro: "本入口提供条件卡代读、在册条文查询与一句判读。登录后可维护你本人的条件卡（按「我有」「我界」「我愿」三栏填写），建立代理关系后发起判读，并可随时一键撤销。",
  scope: "代理范围：限场景登记类事项的条件判读；范围之外的事项不作代办。",
  term: "代理期限：以你设定的起止时间为准，过期自动失效；起止均留空表示不限期。",
  revoke: "撤销方式：点击「一键撤销」立即生效，撤销后不再代办，并保留撤销记录供你本人查询。",
  loginHint: "查看和维护你的条件卡、发起判读与撤销操作需要先登录；未登录访问本人数据接口将返回未授权提示。条件卡具体内容不会在公网匿名展示。",
  gate: "扩展代办仅在授权与执行令牌齐备时方可启用；未齐备时本入口只提供默认判读服务。",
  footer: "判读结果仅供参考，最终判断与责任由你本人承担。",
}

type CardSummary = { card_id: string; latest_version: number; version_count: number }
type StateResp = {
  has_active_delegation: boolean
  delegation: { term_start: string | null; term_end: string | null; scope_text: string } | null
  cards: CardSummary[]
  history: Array<{ event: string; at: string }>
}
type VerdictResp = {
  class: string
  verdict: string
  gap?: string
  basis?: Array<{ rule_id: string; title: string; quote: string }>
}

async function callApi<T>(path: string, method: 'GET' | 'POST' = 'GET', body?: unknown): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  const ses = sessionToken()
  if (ses) headers.Authorization = ses
  const res = await fetch(path, {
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

export function DelegationPubPage() {
  const [loggedIn, setLoggedIn] = useState<boolean>(() => Boolean(sessionToken()))
  const [state, setState] = useState<StateResp | null>(null)
  const [notice, setNotice] = useState<string>('')
  const [haveText, setHaveText] = useState('{}')
  const [boundsText, setBoundsText] = useState('{}')
  const [wishText, setWishText] = useState('{}')
  const [termStart, setTermStart] = useState('')
  const [termEnd, setTermEnd] = useState('')
  const [verdictCard, setVerdictCard] = useState('')
  const [intentText, setIntentText] = useState('')
  const [verdict, setVerdict] = useState<VerdictResp | null>(null)
  const [busy, setBusy] = useState(false)

  const refresh = useCallback(async () => {
    if (!sessionToken()) {
      setLoggedIn(false)
      setState(null)
      return
    }
    try {
      const s = await callApi<StateResp>('/api/v1/delegation/state')
      setLoggedIn(true)
      setState(s)
      if (s.cards.length > 0) {
        setVerdictCard((prev) => prev || s.cards[0].card_id)
      }
    } catch (e) {
      const err = e as Error & { status?: number }
      if (err.status === 401) {
        setLoggedIn(false)
        setState(null)
      } else {
        setNotice(err.message)
      }
    }
  }, [])

  useEffect(() => {
    void refresh()
    const onFocus = () => setLoggedIn(Boolean(sessionToken()))
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [refresh])

  async function runAction(fn: () => Promise<unknown>, okMsg: string) {
    setBusy(true)
    setNotice('')
    try {
      await fn()
      setNotice(okMsg)
      await refresh()
    } catch (e) {
      const err = e as Error & { status?: number }
      if (err.status === 401) setLoggedIn(false)
      setNotice(err.message)
    } finally {
      setBusy(false)
    }
  }

  function cardPayload() {
    return {
      have: JSON.parse(haveText || '{}') as Record<string, unknown>,
      bounds: JSON.parse(boundsText || '{}') as Record<string, unknown>,
      wish: JSON.parse(wishText || '{}') as Record<string, unknown>,
    }
  }

  async function createCard() {
    await runAction(async () => {
      const r = await callApi<{ card_id: string }>('/api/v1/delegation/owner-cards', 'POST', cardPayload())
      setVerdictCard(r.card_id)
    }, '条件卡已创建（第 1 版）')
  }

  async function amendCard(cid: string) {
    await runAction(async () => {
      await callApi(`/api/v1/delegation/owner-cards/${encodeURIComponent(cid)}/amend`, 'POST', cardPayload())
    }, `条件卡 ${cid} 已追加新版本（旧版本保留不变）`)
  }

  async function grant() {
    await runAction(async () => {
      await callApi('/api/v1/delegation/grant', 'POST', {
        term_start: termStart || null,
        term_end: termEnd || null,
      })
    }, '代理关系已建立')
  }

  async function revoke() {
    await runAction(async () => {
      await callApi('/api/v1/delegation/revoke', 'POST', {})
    }, '已一键撤销，立即不再代办')
  }

  async function runVerdict() {
    await runAction(async () => {
      const v = await callApi<VerdictResp>('/api/v1/delegation/verdict', 'POST', {
        card_id: verdictCard,
        intent_text: intentText,
      })
      setVerdict(v)
    }, '')
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-6">
      <section
        data-testid="delegation-declarations"
        className="rounded-xl border-2 border-amber-400 bg-amber-50 p-5 text-sm leading-7 text-amber-950"
        aria-label="三条声明"
      >
        <p className="font-medium">智能体默认只代读你的条件卡并查在册条文、给出一句判读；责任主体是你（代理 ≠ 担责）</p>
        <p className="font-medium">未经授权、无执行令牌⛔代办；授权与执行令牌齐备时方可代办</p>
        <p className="font-medium">判读只引在册条文原文；无对应条文者答「在册无对应条文」；可随时一键撤销</p>
      </section>

      <section className="rounded-xl border bg-card p-6 shadow-sm">
        <h1 className="text-xl font-bold">{COPY.title}</h1>
        <p className="mt-2 text-sm text-muted-foreground">{COPY.intro}</p>
        <ul className="mt-4 space-y-1 text-sm">
          <li>{COPY.scope}</li>
          <li>{COPY.term}</li>
          <li>{COPY.revoke}</li>
          <li>{COPY.gate}</li>
        </ul>
      </section>

      {!loggedIn ? (
        <section className="rounded-xl border bg-card p-6 text-sm" data-testid="delegation-login-hint">
          <p>{COPY.loginHint}</p>
          <Link to="/auth" className="mt-3 inline-block rounded bg-primary px-4 py-2 text-primary-foreground">
            前往登录
          </Link>
          <button
            type="button"
            className="ml-3 rounded border px-3 py-2"
            onClick={() => void refresh()}
          >
            已登录，刷新状态
          </button>
        </section>
      ) : (
        <div className="space-y-6">
          <section className="rounded-xl border bg-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold">本人代理状态</h2>
              <span data-testid="delegation-active-status" className="text-sm">
                {state?.has_active_delegation ? '当前有在生效的代理关系' : '当前无在生效的代理关系'}
              </span>
            </div>
            {state?.delegation && (
              <p className="mt-2 text-xs text-muted-foreground">
                期限：{state.delegation.term_start || '未填'} 至 {state.delegation.term_end || '未填'}
              </p>
            )}
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <label className="text-xs">
                起始时间（ISO，可留空）
                <input className="mt-1 w-full rounded border px-2 py-1.5" value={termStart} onChange={(e) => setTermStart(e.target.value)} placeholder="2026-12-23T00:00:00+08:00" />
              </label>
              <label className="text-xs">
                截止时间（ISO，可留空）
                <input className="mt-1 w-full rounded border px-2 py-1.5" value={termEnd} onChange={(e) => setTermEnd(e.target.value)} placeholder="2027-12-23T00:00:00+08:00" />
              </label>
            </div>
            <div className="mt-4 flex flex-wrap gap-3">
              <button type="button" disabled={busy} onClick={() => void grant()} className="rounded bg-primary px-4 py-2 text-sm text-primary-foreground">
                建立代理授权
              </button>
              <button type="button" disabled={busy} onClick={() => void revoke()} className="rounded border border-red-300 bg-red-50 px-4 py-2 text-sm text-red-700" data-testid="delegation-revoke-btn">
                一键撤销
              </button>
            </div>
          </section>

          <section className="rounded-xl border bg-card p-6">
            <h2 className="text-base font-bold">我的条件卡（按「我有」「我界」「我愿」三栏填写）</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              <label className="text-xs">
                我有（have JSON）
                <textarea className="mt-1 h-24 w-full rounded border p-2 font-mono" value={haveText} onChange={(e) => setHaveText(e.target.value)} />
              </label>
              <label className="text-xs">
                我界（bounds JSON）
                <textarea className="mt-1 h-24 w-full rounded border p-2 font-mono" value={boundsText} onChange={(e) => setBoundsText(e.target.value)} />
              </label>
              <label className="text-xs">
                我愿（wish JSON）
                <textarea className="mt-1 h-24 w-full rounded border p-2 font-mono" value={wishText} onChange={(e) => setWishText(e.target.value)} />
              </label>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <button type="button" disabled={busy} onClick={() => void createCard()} className="rounded bg-primary px-3 py-1.5 text-sm text-primary-foreground">
                新建条件卡
              </button>
              {state?.cards.map((c) => (
                <button key={c.card_id} type="button" disabled={busy} onClick={() => void amendCard(c.card_id)} className="rounded border px-3 py-1.5 text-xs">
                  修改 {c.card_id}（追加新版本，现 v{c.latest_version}）
                </button>
              ))}
            </div>
          </section>

          <section className="rounded-xl border bg-card p-6">
            <h2 className="text-base font-bold">发起一句判读</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              <label className="text-xs">
                选择条件卡
                <select className="mt-1 w-full rounded border px-2 py-1.5" value={verdictCard} onChange={(e) => setVerdictCard(e.target.value)}>
                  <option value="">请选择</option>
                  {state?.cards.map((c) => (
                    <option key={c.card_id} value={c.card_id}>{c.card_id}（v{c.latest_version}）</option>
                  ))}
                </select>
              </label>
              <label className="text-xs sm:col-span-2">
                判读事项
                <input className="mt-1 w-full rounded border px-2 py-1.5" value={intentText} onChange={(e) => setIntentText(e.target.value)} placeholder="例如：场景登记 电子签名" />
              </label>
            </div>
            <button type="button" disabled={busy || !verdictCard || !intentText} onClick={() => void runVerdict()} className="mt-3 rounded bg-primary px-4 py-2 text-sm text-primary-foreground">
              查询在册条文并判读
            </button>
            {verdict && (
              <div className="mt-4 rounded border bg-muted/30 p-4 text-sm" data-testid="delegation-verdict-result" role="status" aria-live="polite">
                <p className="font-semibold">判读类别：{verdict.class}</p>
                <p className="mt-1">{verdict.verdict}</p>
                {verdict.gap && <p className="mt-1 text-xs text-muted-foreground">{verdict.gap}</p>}
                {verdict.basis?.map((b) => (
                  <blockquote key={b.rule_id} className="mt-2 border-l-2 pl-3 text-xs text-muted-foreground">
                    <p>{b.rule_id}「{b.title}」（在册规则包 v{'0.3.0'}）</p>
                  </blockquote>
                ))}
              </div>
            )}
          </section>

          {state && state.history.length > 0 && (
            <section className="rounded-xl border bg-card p-6 text-xs text-muted-foreground">
              <h2 className="text-sm font-bold text-card-foreground">本人授权与撤销记录</h2>
              <ul className="mt-2 space-y-1">
                {state.history.map((h, i) => (
                  <li key={`${h.at}-${i}`}>{h.event === 'grant' ? '建立授权' : '一键撤销'} · {h.at}</li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}

      {notice && <p className="rounded border bg-muted/40 px-4 py-2 text-sm" role="status" aria-live="polite">{notice}</p>}
      <p className="text-xs text-muted-foreground">{COPY.footer}</p>
    </div>
  )
}

export default DelegationPubPage
