// =============================================================================
// TDCA 制度水印
// FC-ID: KIMI-WEB-DB-TASK-001-M5 | 目标函数: /me 个人后台（人类用户一屏聚合）
// 约束矩阵: M5-PLAN §三.1（六区块）+ 裁定②（只见自己名下）+ ID92（simulated 标注）
// 预期分配: MePage（会话卡 + 签批待办红签置顶 + 我的智能体 + 我批过的 + 沙盒 + 治理）
// 批 1 扩充（2026-10-09 用户控制台 P1）: 频道直达条 + AI 意图导航 + 权属栏 + 准入判定历史 + 活动产物分页
// 改密入口（2026-10-09 最小实现令）: 账户安全卡（页内改密，调在册 POST /api/v1/me/password；仅本人、NCA 落链）
// 账户管理栏目（2026-10-09 件A＋B0）: 账户信息＋修改密码＋忘记密码指引聚合一栏（B0 零后端：无自助重置，联系站点管理员人工重置）
// 登录会话（2026-10-09 可增项第 1 件）: 账户管理栏内「登录会话」卡（GET /me/sessions · revoke · revoke-all；看＋踢本人会话）
// 用量统计（2026-10-09 可增项第 2 件）: 账户管理栏内「用量统计」卡（GET /me/usage 本人 NCA 按日计数，+08 日界）
// =============================================================================
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api, sessionToken } from '@/lib/client'
import { useApiGet } from '@/lib/useApi'
import { PageShell } from '@/components/PageShell'
import { IDENTITY_DISCLAIMER } from '@/components/IdentityMark'
import { SimulatedBadge } from '@/lib/SimulatedBadge'
import { useAuth } from '@/lib/auth-context'
import { AccountCredentialPanel } from '@/components/AccountCredentialPanel'

interface MeData {
  session: { username: string; role: string; expires_at: string; last_register_nca_id?: string | null
             created_at?: string | null; created_at_display?: string | null; created_at_parse_ok?: boolean }
  pending_count: number
  my_agents: { agent_id: string; name: string; five_role: string | null; status: string; attestation_state: string; audit_count: number; data_provenance: string }[]
  my_pending_sign: { request_id: string; agent_id: string; request_type: string; urgency: string | null; reason: string | null; ts: string }[]
  my_decided: { request_id: string; agent_id: string; status: string; ts: string }[]
  my_sandbox: { apply_id: string; result: string | null; sea_snapshot?: string; ts: string }[]
  my_governance: { op: string; fuse_state: string | null; ts: string }[]
  my_assets?: { order_no: number; name: string; description: string | null; asset_count: number; data_provenance: string }[]
  my_grants?: { grant_id: string; subject_agent: string; scene_constraint: string; asset_order: string; status: string; nca_ref: string | null }[]
  my_ownership?: { record_id: string; work_title: string; jurisdiction_branch: string; status: string; nca_ref: string | null; data_provenance: string; created_at: string }[]
  my_config_records?: { run_id: string; result: string; asset_summary: string | null; scene: string | null; price_points: number | null; nca_ref: string | null; ts: string }[]
  my_points?: { balance: number; data_provenance: string; note: string }
  my_nca?: { nca_id: string; action: string; artifact_path: string | null; sha256_8: string | null; ts: string }[]
  user_anchor?: { anchor_kind: string | null; anchor_tier: string; tier_state: string
                 real_name_present: number | null; phone_present: number | null
                 evidence_ref: string | null; verified_at: string | null; verifier: string | null
                 nca_ref: string | null; updated_at: string } | null
  note: string
}

const ROLE_LABEL: Record<string, string> = { founder: '创始人', operator: '运营者', viewer: '访客' }
const RESULT_LABEL: Record<string, string> = { admitted: '✅ 已入盒', denied: '❌ 未通过', pending: '⏳ 待审' }
/** 权属状态标注（P8a 既有口径：registered/amended/cancelled） */
const OWNERSHIP_STATUS: Record<string, string> = { registered: '🟢 已登记', amended: '🟡 已变更', cancelled: '⚫ 已注销' }

/** 运营面入口（operator/founder 可见）：直达已在架的运营操作页（2026-10-09 管理员账户配套） */
const OPERATOR_LINKS = [
  { to: '/toolshelf', name: '工具货架', desc: '上架工具（register 面已建，须 operator）' },
  { to: '/ops', name: '运维工单', desc: '建单 / 红线查看（四面已建，须 operator）' },
  { to: '/announcements', name: '公告栏', desc: '公告查看；发布面随用户控制台 P1 排期' },
] as const

/** 频道直达条（批 1 P1）：站内主要频道一键直达（路由以 pages.tsx 注册为准） */
const CHANNEL_LINKS = [
  { to: '/', name: '首页' },
  { to: '/market', name: '市场' },
  { to: '/cluster', name: '集群' },
  { to: '/toolshelf', name: '货架' },
  { to: '/library', name: '文库' },
  { to: '/announcements', name: '公告' },
  { to: '/ops', name: '运维' },
  { to: '/sandbox', name: '沙盒' },
  { to: '/audit', name: '审计' },
] as const

interface IntentResult {
  matched: boolean
  route: string
  title: string
  action: string
  guide: string[]
  alternatives?: { route: string; title: string }[]
}

/** AI 意图导航（批 1 P1）：只接在册 /api/v1/intent 规则表（确定性关键词匹配），零模型外呼、行为可审计 */
function AssistantBox() {
  const [q, setQ] = useState('')
  const [res, setRes] = useState<IntentResult | null>(null)
  const [err, setErr] = useState(false)
  const [busy, setBusy] = useState(false)
  const submit = async () => {
    const query = q.trim()
    if (!query || busy) return
    setBusy(true)
    try {
      const qs = new URLSearchParams({ q: query })
      const r = await api.get<IntentResult>(`/api/v1/intent?${qs}`)
      if (r.ok) {
        setRes(r.data)
        setErr(false)
      } else {
        setErr(true) // fail-closed：不猜测，提示走频道直达条
      }
    } finally {
      setBusy(false)
    }
  }
  return (
    <section data-testid="me-assistant" className="rounded-lg border border-indigo-200 bg-indigo-50 p-4">
      <h3 className="mb-2 text-sm font-semibold text-indigo-900">AI 助手 · 站内导航</h3>
      <div className="flex gap-2">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && void submit()}
          placeholder="说你要做什么，例如：我要登记权属 / 查我的存证 / 去工具货架"
          data-testid="me-assistant-input"
          className="flex-1 rounded-md border border-indigo-200 bg-white px-3 py-1.5 text-sm"
        />
        <button
          onClick={() => void submit()}
          disabled={busy}
          data-testid="me-assistant-go"
          className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm text-white disabled:opacity-50"
        >
          {busy ? '匹配中…' : '直达'}
        </button>
      </div>
      <p className="mt-1 text-[11px] text-indigo-700">规则表匹配、零模型外呼、可审计；命中给直达与操作指引。</p>
      {err && <p className="mt-2 text-xs text-amber-700" data-testid="me-assistant-err">意图服务暂不可用，请走上方频道直达条。</p>}
      {res && (
        <div className="mt-2 rounded-md bg-white p-3 text-sm" data-testid="me-assistant-result">
          <div className="font-medium text-gray-800">{res.title}</div>
          <Link to={res.route} data-testid="me-assistant-route" className="mt-1 inline-block text-xs font-medium text-emerald-700 underline">
            直达 {res.route} →
          </Link>
          <ul className="mt-1 list-disc pl-5 text-xs text-gray-600">
            {res.guide.map((g, i) => <li key={i}>{g}</li>)}
          </ul>
          {(res.alternatives ?? []).length > 0 && (
            <div className="mt-1 text-[11px] text-gray-500">
              备选：
              {(res.alternatives ?? []).map((a) => (
                <Link key={a.route} to={a.route} className="ml-2 text-emerald-700 underline">{a.title}</Link>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  )
}

/** 账户安全 · 修改密码（2026-10-09 最小实现令）：页内改密，调在册 POST /api/v1/me/password。
 *  旧密核验/新密强度/吊销本人其它会话/NCA 落链皆在服务端；前端只做入口与提示，不新增依赖。 */
/** 我的权限（L1SI214 E-3 / ACCOUNT-CONSOLE B 块）：GET /me/permissions 权限点矩阵——动作／域／允许／依据／钥匙来源＋四值图例 */
const ALLOW_LABEL: Record<string, string> = {
  yes: '允许', no: '拒绝', 'yes-require-signature': '须签名', na: '不适用' }
const ALLOW_LEGEND: { v: string; text: string }[] = [
  { v: 'yes', text: '允许：账号有此许可，可直接操作（涉他人资产仍须所有者之钥）' },
  { v: 'no', text: '拒绝：账号无此许可——该行写明该找谁' },
  { v: 'yes-require-signature', text: '须签名：须本人签署授权件后方可操作' },
  { v: 'na', text: '不适用：该动作在此域对本角色不适用' },
]

interface PermRow { action: string; on: string; allow: string; basis: string; key_source?: string | null }
interface PermData { role: string; scopes: string[]; matrix: PermRow[]
  key_source_legend?: { '第1把'?: string; '第2把'?: string } | null }

/** yes 行入口映射（⛔新建功能，只接在役已有页；无页可接者如实写「暂未开放界面」） */
function permEntry(row: PermRow): { to?: string; scroll?: string; fallback?: string } {
  const a = row.action
  if (a === '授权') return { to: '/authorization/panel' }
  if (a === '改密') return { scroll: 'me-pwd' }
  if (a.startsWith('任命')) return { to: '/private' }
  if (a === '上架') return { to: '/market' }
  if (a === '发布') return { to: '/announcements' }
  if (a === '可见范围设定') return { to: '/library' }
  return { fallback: '该动作暂未开放界面' }
}

/** no 行「该找谁」口径 */
function permWho(row: PermRow): string {
  if (row.action === '授权') return '须由该资产的所有者授予'
  if (row.on === '制度层') return '需治理侧（制度层变更通道）'
  if (row.on === '私域(本人)') return '私域仅本人——你对他人私域无此权'
  return '需治理侧'
}

/** 我的令牌（L1SI214 ACCOUNT-CONSOLE A 块）：GET /me/tokens 八字段清单＋DELETE /me/tokens/{id} 吊销。
 *  编号只显服务端脱敏形（⛔令牌原值永不回显）；吊销二次确认，成功后就地置 revoked。 */
interface TokenRow { id: string; kind: string; issued_at: string | null; expires_at: string | null
  last_used_at: string | null; status: string; bound_agents: string[]; note: string | null }
interface TokensData { tokens: TokenRow[]; count: number; scope: string }
const TOKEN_STATUS_LABEL: Record<string, string> = { active: '生效中', expired: '已过期', revoked: '已吊销' }

function fmtTs(v: string | null): string {
  if (!v) return '—'
  const d = new Date(v)
  return Number.isNaN(d.getTime()) ? v : d.toLocaleString('zh-CN', { hour12: false })
}

function TokensCard() {
  const [data, setData] = useState<TokensData | null>(null)
  const [err, setErr] = useState('')
  const [confirmId, setConfirmId] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [hint, setHint] = useState('')
  const load = async () => {
    const r = await api.get<TokensData>('/api/v1/me/tokens')
    if (r.ok) setData(r.data)
    else setErr(r.detail ?? r.reason ?? '读取失败')
  }
  useEffect(() => { void load() }, [])
  const revoke = async (t: TokenRow) => {
    setBusyId(t.id)
    setHint('')
    const r = await api.del<{ id: string; result: string }>(`/api/v1/me/tokens/${t.id}`)
    setBusyId(null)
    setConfirmId(null)
    if (r.ok) {
      // 就地刷新该行（幂等：already_revoked 同样视为已吊销）
      setData((prev) => prev && ({
        ...prev,
        tokens: prev.tokens.map((x) => x.id === t.id ? { ...x, status: 'revoked' } : x),
      }))
      setHint(r.data.result === 'already_revoked' ? '该令牌已吊销' : '已吊销，该令牌立即失效')
    } else {
      setHint('吊销失败，请稍后再试')
    }
  }
  return (
    <section data-testid="me-tokens" className="rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-gray-800">我的令牌（仅本人可见·编号已脱敏）</h3>
      {err && <p className="text-xs text-amber-700" data-testid="me-tokens-err">{err}</p>}
      {!data && !err && <p className="text-sm text-gray-400">读取中……</p>}
      {data && data.tokens.length === 0 && (
        <p className="text-sm text-gray-500" data-testid="me-tokens-empty">当前无令牌</p>
      )}
      {data && data.tokens.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm" data-testid="me-tokens-table">
            <thead>
              <tr className="border-b border-gray-200 text-left text-xs text-gray-500">
                <th className="py-1 pr-2">编号</th>
                <th className="py-1 pr-2">类型</th>
                <th className="py-1 pr-2">签发时间</th>
                <th className="py-1 pr-2">到期时间</th>
                <th className="py-1 pr-2">最近使用</th>
                <th className="py-1 pr-2">状态</th>
                <th className="py-1 pr-2">绑定智能体</th>
                <th className="py-1 pr-2">备注</th>
                <th className="py-1 pr-2">操作</th>
              </tr>
            </thead>
            <tbody>
              {data.tokens.map((t) => (
                <tr key={t.id} data-status={t.status} className={`border-b border-gray-100 ${t.status === 'revoked' ? 'opacity-60' : ''}`}>
                  <td className={`py-1.5 pr-2 font-mono text-xs ${t.status === 'revoked' ? 'line-through' : ''}`}>{t.id}</td>
                  <td className="py-1.5 pr-2 text-xs text-gray-500">{t.kind}</td>
                  <td className="py-1.5 pr-2 text-xs text-gray-500">{fmtTs(t.issued_at)}</td>
                  <td className="py-1.5 pr-2 text-xs text-gray-500">{fmtTs(t.expires_at)}</td>
                  <td className="py-1.5 pr-2 text-xs text-gray-500">{fmtTs(t.last_used_at)}</td>
                  <td className="py-1.5 pr-2">
                    <span className={`rounded px-1.5 py-0.5 text-[11px] ${
                      t.status === 'active' ? 'bg-emerald-100 text-emerald-700'
                      : t.status === 'expired' ? 'bg-gray-100 text-gray-500'
                      : 'bg-red-100 text-red-700 line-through'}`}>{TOKEN_STATUS_LABEL[t.status] ?? t.status}</span>
                  </td>
                  <td className="py-1.5 pr-2 text-xs text-gray-500">{(t.bound_agents ?? []).length > 0 ? t.bound_agents.join('、') : '—'}</td>
                  <td className="py-1.5 pr-2 text-xs text-gray-500">{t.note ?? '—'}</td>
                  <td className="py-1.5 pr-2 text-xs">
                    {confirmId === t.id ? (
                      <span className="inline-flex items-center gap-2">
                        <span className="text-amber-700">吊销后立即失效，不可恢复</span>
                        <button type="button" data-testid={`me-token-confirm-${t.id}`}
                          disabled={busyId === t.id}
                          onClick={() => void revoke(t)}
                          className="rounded bg-red-600 px-2 py-0.5 text-white disabled:opacity-50">
                          {busyId === t.id ? '吊销中…' : '确认吊销'}
                        </button>
                        <button type="button" onClick={() => setConfirmId(null)}
                          className="text-gray-500 underline">取消</button>
                      </span>
                    ) : t.status === 'active' ? (
                      <button type="button" data-testid={`me-token-revoke-${t.id}`}
                        onClick={() => { setConfirmId(t.id); setHint('') }}
                        className="rounded border border-red-300 px-2 py-0.5 text-red-700">
                        吊销
                      </button>
                    ) : (
                      <span className="text-gray-400">{t.status === 'revoked' ? '已吊销' : '不可吊销'}</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {hint && <p className="mt-2 text-xs text-emerald-700" data-testid="me-tokens-hint">{hint}</p>}
      <p className="mt-2 text-[11px] text-gray-500">· 列表只显示脱敏编号，令牌本身永不显示；吊销立即生效且不可恢复。</p>
    </section>
  )
}

function PermissionsCard() {
  const [data, setData] = useState<PermData | null>(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    void (async () => {
      const r = await api.get<PermData>('/api/v1/me/permissions')
      if (r.ok) setData(r.data)
      else setErr(r.detail ?? r.reason ?? '读取失败')
    })()
  }, [])
  return (
    <section data-testid="me-permissions" className="rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-gray-800">我的权限（权限点矩阵·本人可见）</h3>
      {err && <p className="text-xs text-amber-700" data-testid="me-perm-err">{err}</p>}
      {!data && !err && <p className="text-sm text-gray-400">读取中……</p>}
      {data && (
        <>
          <div className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-gray-500">
            <span>角色：{ROLE_LABEL[data.role] ?? data.role}</span>
            <span>域：{data.scopes.join('／')}</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="me-perm-matrix">
              <thead>
                <tr className="border-b border-gray-200 text-left text-xs text-gray-500">
                  <th className="py-1 pr-2">动作</th>
                  <th className="py-1 pr-2">域</th>
                  <th className="py-1 pr-2">允许</th>
                  <th className="py-1 pr-2">依据</th>
                  <th className="py-1 pr-2">钥匙来源</th>
                  <th className="py-1 pr-2">入口</th>
                </tr>
              </thead>
              <tbody>
                {data.matrix.map((r, i) => {
                  const entry = permEntry(r)
                  return (
                    <tr key={i} data-allow={r.allow} className={`border-b border-gray-100 ${r.allow === 'na' ? 'opacity-50' : ''}`}>
                      <td className="py-1.5 pr-2">{r.action}</td>
                      <td className="py-1.5 pr-2 text-xs text-gray-500">{r.on}</td>
                      <td className="py-1.5 pr-2">
                        <span className={`rounded px-1.5 py-0.5 text-[11px] ${
                          r.allow === 'yes' ? 'bg-emerald-100 text-emerald-700'
                          : r.allow === 'no' ? 'bg-red-100 text-red-700'
                          : r.allow === 'yes-require-signature' ? 'bg-amber-100 text-amber-700'
                          : 'bg-gray-100 text-gray-500'}`}>{ALLOW_LABEL[r.allow] ?? r.allow}</span>
                      </td>
                      <td className="py-1.5 pr-2 text-xs text-gray-600">{r.basis}</td>
                      <td className="py-1.5 pr-2 text-xs">
                        {r.key_source ? <span className="text-amber-700">{r.key_source}</span> : <span className="text-gray-400">—</span>}
                      </td>
                      <td className="py-1.5 pr-2 text-xs">
                        {r.allow === 'yes' || r.allow === 'yes-require-signature' ? (
                          entry.to ? <Link to={entry.to} className="text-emerald-700 underline">前往 →</Link>
                          : entry.scroll ? (
                            <button type="button" className="text-emerald-700 underline"
                              onClick={() => document.querySelector(`[data-testid="${entry.scroll}"]`)?.scrollIntoView({ behavior: 'smooth' })}>
                              页内前往 →</button>
                          ) : <span className="text-gray-400">{entry.fallback}</span>
                        ) : r.allow === 'no' ? (
                          <span className="text-gray-500">{permWho(r)}</span>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <div className="mt-2 space-y-0.5 text-[11px] text-gray-500" data-testid="me-perm-legend">
            {ALLOW_LEGEND.map((l) => <p key={l.v}>· {l.text}</p>)}
            {data.key_source_legend && (
              <p className="text-amber-700">· 两把钥匙：第 1 把＝{data.key_source_legend['第1把'] ?? '—'}；第 2 把＝{data.key_source_legend['第2把'] ?? '—'}（两类授权不互相顶替）</p>
            )}
          </div>
        </>
      )}
    </section>
  )
}

function PasswordChangeCard() {
  const [oldPw, setOldPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [msg, setMsg] = useState('')
  const [ok, setOk] = useState(false)
  const [busy, setBusy] = useState(false)

  const submit = async () => {
    if (busy) return
    setMsg('')
    setOk(false)
    if (!oldPw || !newPw) { setMsg('旧密码与新密码均不得为空'); return }
    if (newPw.length < 8 || !/[A-Za-z]/.test(newPw) || !/\d/.test(newPw)) {
      setMsg('密码强度不足：至少 8 位且同时包含字母与数字')
      return
    }
    if (newPw !== confirmPw) { setMsg('两次输入的新密码不一致'); return }
    setBusy(true)
    try {
      const r = await api.post<{ changed: boolean; other_sessions_revoked: number; nca_ref: string; note: string }>(
        '/api/v1/me/password', { old_password: oldPw, new_password: newPw })
      if (r.ok) {
        setOk(true)
        setMsg(`密码已更换（本人其它会话已吊销 ${r.data.other_sessions_revoked} 个，当前会话保留）；存证 ${r.data.nca_ref}`)
        setOldPw('')
        setNewPw('')
        setConfirmPw('')
      } else if (r.status === 400) {
        // 前端已先校强度（不通过不发请求）→ 到达服务端的 400 即「旧密码错误」口径（2026-10-09 评估件落地）
        setMsg('旧密码核验未通过（HTTP 400）：请核对当前密码后重试')
      } else if (r.status === 401 || r.status === 403) {
        // F-1/F-2（2026-10-10）：403（中间件会话无效/已吊销）与会话失效同口径，消除「页面稍后重试 vs 全局会话已失效」双口径
        setMsg('会话已失效（HTTP 401/403），请重新登录后再试')
      } else {
        setMsg(`改密失败（HTTP ${r.status ?? '未知'}），请稍后重试`)
      }
    } finally {
      setBusy(false)
    }
  }

  const inputCls = 'rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm'
  return (
    <section data-testid="me-pwd" className="rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-gray-800">账户安全 · 修改密码</h3>
      <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
        <input type="password" data-testid="me-pwd-old" value={oldPw} onChange={(e) => setOldPw(e.target.value)}
               placeholder="当前密码" autoComplete="current-password" className={inputCls} />
        <input type="password" data-testid="me-pwd-new" value={newPw} onChange={(e) => setNewPw(e.target.value)}
               placeholder="新密码（至少 8 位，含字母与数字）" autoComplete="new-password" className={inputCls} />
        <input type="password" data-testid="me-pwd-confirm" value={confirmPw} onChange={(e) => setConfirmPw(e.target.value)}
               placeholder="再输一遍新密码" autoComplete="new-password" className={inputCls} />
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-3">
        <button onClick={() => void submit()} disabled={busy} data-testid="me-pwd-submit"
                className="rounded-md bg-emerald-600 px-3 py-1.5 text-sm text-white disabled:opacity-50">
          {busy ? '提交中…' : '更换密码'}
        </button>
        <span className="text-[11px] text-gray-400">仅本人可改本人密码；改后本人其它会话吊销（当前会话保留）；写动作落 NCA 存证链。</span>
      </div>
      {msg && <p data-testid="me-pwd-msg" className={`mt-2 text-xs ${ok ? 'text-emerald-700' : 'text-amber-700'}`}>{msg}</p>}
    </section>
  )
}

interface SessionRow {
  sid: string
  created_at: string
  expires_at: string
  is_current: boolean
  is_revoked: boolean
  is_expired: boolean
}

/** 登录会话（2026-10-09 可增项第 1 件）：看＋踢本人会话（GET /me/sessions · revoke · revoke-all）。
 *  单活会话制（登录即挤下线），历史会话只读留痕；与「退出登录」（仅结束当前）文案区分。 */
function SessionsCard() {
  const [items, setItems] = useState<SessionRow[] | null>(null)
  const [msg, setMsg] = useState('')
  const [ok, setOk] = useState(false)
  const [busy, setBusy] = useState(false)
  const { logout } = useAuth()   // SITE-THREE-FIXES-001-AMEND-1 处3：「退出登录」（仅清本地登录态；与会话吊销区分）

  const load = async () => {
    const r = await api.get<{ sessions: SessionRow[] }>('/api/v1/me/sessions')
    if (r.ok) {
      setItems(r.data.sessions ?? [])
      setMsg('')
      setOk(true)
    } else {
      setItems(null)
      setMsg(`会话列表加载失败（HTTP ${r.status ?? '未知'}），请稍后重试`)
      setOk(false)
    }
  }
  useEffect(() => { void load() }, [])   // 挂载加载一次；写动作后手动刷新

  const revoke = async (sid: string) => {
    if (busy) return
    setBusy(true)
    try {
      const r = await api.post<{ revoked: boolean }>('/api/v1/me/sessions/revoke', { sid })
      if (r.ok) {
        await load()               // 先刷新列表（load 成功会清 msg），后落提示
        setOk(true)
        setMsg('指定会话已吊销')
      } else if (r.status === 404) {
        await load()
        setOk(false)
        setMsg('会话不存在或已失效')
      } else {
        setOk(false)
        setMsg(`吊销失败（HTTP ${r.status ?? '未知'}）`)
      }
    } finally {
      setBusy(false)
    }
  }

  const revokeAll = async () => {
    if (busy) return
    setBusy(true)
    try {
      const r = await api.post<{ revoked: number }>('/api/v1/me/sessions/revoke-all', {})
      if (r.ok) {
        setOk(false)
        setMsg(`已全部吊销 ${r.data.revoked} 个会话（含当前）——本会话已失效，请重新登录`)
        // 当前会话已死，不再刷新列表（刷新必 401）
      } else {
        setOk(false)
        setMsg(`操作失败（HTTP ${r.status ?? '未知'}）`)
      }
    } finally {
      setBusy(false)
    }
  }

  const badge = (s: SessionRow) =>
    s.is_current ? <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] text-emerald-700">当前会话</span>
    : s.is_revoked ? <span className="rounded bg-gray-100 px-1.5 py-0.5 text-[10px] text-gray-400">已吊销</span>
    : s.is_expired ? <span className="rounded bg-gray-100 px-1.5 py-0.5 text-[10px] text-gray-400">已过期</span>
    : <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-600">有效</span>
  const fmt = (iso: string) => iso.slice(0, 19).replace('T', ' ')

  return (
    <section data-testid="me-sessions" className="rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-gray-800">登录会话</h3>
      <p className="mb-2 text-[11px] text-gray-400">仅本账户可见；单活会话制（登录即挤下线），历史会话只读留痕；标识为不可逆指纹，不含任何可登录材料。</p>
      {items === null && !msg && <p className="text-xs text-gray-400">加载中…</p>}
      {items !== null && (
        <table className="w-full text-sm">
          <tbody>
            {items.map((s) => (
              <tr key={s.sid} data-sid={s.sid} className="border-b border-gray-100">
                <td className="py-1.5 font-mono text-[11px] text-gray-400">{s.sid}</td>
                <td className="py-1.5 text-xs text-gray-500">创建 {fmt(s.created_at)}<span className="block text-[11px] text-gray-400">到期 {fmt(s.expires_at)}</span></td>
                <td className="py-1.5">{badge(s)}</td>
                <td className="py-1.5 text-right">
                  <button onClick={() => void revoke(s.sid)} disabled={busy || s.is_revoked || s.is_expired}
                          data-testid={`me-sess-revoke-${s.sid}`}
                          className="rounded-md border border-gray-300 bg-white px-2 py-0.5 text-xs text-gray-600 hover:border-red-400 hover:text-red-600 disabled:opacity-40">
                    吊销
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-3">
        {/* SITE-THREE-FIXES-001-AMEND-1 处3：退出登录（仅结束当前本地登录态）——与「全部吊销」（服务端动作）文案区分 */}
        <button onClick={logout}
                data-testid="me-sess-logout"
                className="rounded-md border border-gray-300 bg-white px-3 py-1 text-xs text-gray-600 hover:border-emerald-400 hover:text-emerald-700">
          退出登录
        </button>
        <button onClick={() => void revokeAll()} disabled={busy}
                data-testid="me-sess-revoke-all"
                className="rounded-md border border-red-300 bg-white px-3 py-1 text-xs text-red-600 hover:bg-red-50 disabled:opacity-40">
          全部吊销（含当前，强制退出登录）
        </button>
        <span className="text-[11px] text-gray-400">与「退出登录」不同：退出仅结束当前会话；全部吊销令本人所有会话立即失效。</span>
      </div>
      {msg && <p data-testid="me-sessions-msg" className={`mt-2 text-xs ${ok ? 'text-emerald-700' : 'text-amber-700'}`}>{msg}</p>}
    </section>
  )
}

interface UsageDay {
  date: string
  count: number
  by_action: Record<string, number>
}

interface UsageData {
  days: number
  timezone: string
  total: number
  daily: UsageDay[]
  data_provenance: string
}

/** 用量统计（2026-10-09 可增项第 2 件）：本人 NCA 按日计数聚合（GET /me/usage，纯只读）。
 *  +08 日界口径与展示一致；data_nature 非 real 必显 SIMULATED 角标（ID92）。 */
function UsageCard() {
  const [data, setData] = useState<UsageData | null>(null)
  const [msg, setMsg] = useState('')
  useEffect(() => {
    void (async () => {
      const r = await api.get<UsageData>('/api/v1/me/usage')
      if (r.ok) {
        setData(r.data)
        setMsg('')
      } else {
        setData(null)
        setMsg(`用量统计加载失败（HTTP ${r.status ?? '未知'}），请稍后重试`)
      }
    })()
  }, [])
  return (
    <section data-testid="me-usage" className="rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-gray-800">
        用量统计
        {data && data.data_provenance !== 'real' && <SimulatedBadge nature="simulated" />}
      </h3>
      <p className="mb-2 text-[11px] text-gray-400">本人 NCA 存证按日计数（日界 {data?.timezone ?? '+08'}，近 {data?.days ?? 30} 天）；仅本人名下记录计入。</p>
      {data === null && !msg && <p className="text-xs text-gray-400">加载中…</p>}
      {data !== null && (
        <>
          <div className="text-sm text-gray-700">近 {data.days} 天共 <span className="text-lg font-bold text-gray-800">{data.total}</span> 条</div>
          {data.daily.length === 0 && <p className="mt-1 text-xs text-gray-400">窗口内暂无本人存证记录</p>}
          {data.daily.length > 0 && (
            <table className="mt-1 w-full text-sm">
              <tbody>
                {data.daily.map((x) => (
                  <tr key={x.date} data-date={x.date} className="border-b border-gray-100">
                    <td className="py-1.5 font-mono text-[11px] text-gray-500">{x.date}</td>
                    <td className="py-1.5 text-xs text-gray-700">{x.count} 条</td>
                    <td className="py-1.5 text-right text-[11px] text-gray-400">
                      {Object.entries(x.by_action).map(([a, n]) => `${a}×${n}`).join(' ｜ ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
      {msg && <p data-testid="me-usage-msg" className="mt-2 text-xs text-amber-700">{msg}</p>}
    </section>
  )
}

/** 当前锚与档位卡（批 2：消费 dashboard.user_anchor 真实锚行）。
 *  只述档名/态名与「有无＋核态」布尔口径，⛔ 不显示真实姓名/手机号等任何明文取值。 */
function MeAnchorCard({ anchor }: { anchor: NonNullable<MeData['user_anchor']> }) {
  const ANCHOR_NAME: Record<string, string> = {
    notifier: '通知机锚',
    'realname-phone': '实名 ＋ 手机号锚',
  }
  const name = anchor.anchor_kind ? (ANCHOR_NAME[anchor.anchor_kind] ?? anchor.anchor_kind) : '未选择身份锚（可后补）'
  const tierLabel = `${anchor.anchor_tier} · ${anchor.tier_state}`
  const statusChip = !anchor.anchor_kind
    ? { text: '待补', cls: 'bg-amber-100 text-amber-700' }
    : anchor.anchor_kind === 'notifier'
      ? { text: '模拟态 · 预留', cls: 'bg-purple-100 text-purple-700' }
      : anchor.tier_state === '已补'
        ? { text: '已核', cls: 'bg-emerald-100 text-emerald-700' }
        : { text: '待核（人工受理）', cls: 'bg-amber-100 text-amber-700' }
  // 有无口径：已补按布尔如实；待补统一如实标待补（⛔ 不猜测）
  const presentLine = anchor.tier_state === '已补'
    ? `真实姓名：${anchor.real_name_present ? '有 · 已核' : '无'}；手机号：${anchor.phone_present ? '有 · 已核' : '无（未提供，非必填）'}`
    : '真实姓名与手机号：待补（站点管理员人工受理核验后转为「已补」，只记录有无，不记录取值）'
  return (
    <div data-testid="me-anchor" className="rounded-lg border border-gray-200 bg-white p-4">
      <div className="text-xs text-gray-500">当前锚与档位</div>
      <div className="mt-1 flex flex-wrap items-center gap-2">
        <span className="text-sm font-medium text-gray-800">{name}</span>
        <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">{tierLabel}</span>
        <span className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${statusChip.cls}`}>{statusChip.text}</span>
      </div>
      <p className="mt-1 text-[11px] text-gray-500" data-testid="me-anchor-present">{presentLine}</p>
      {anchor.anchor_kind === 'notifier' && (
        <p className="mt-1 text-[11px] text-purple-700">现为模拟态：演示性质，非已实机、非已可核；达标实机后方为可用之锚。</p>
      )}
      {anchor.evidence_ref && anchor.tier_state === '已补' && (
        <p className="mt-1 text-[11px] text-gray-400">
          核验留痕：受理 {anchor.verifier ?? '—'} · {anchor.verified_at ? anchor.verified_at.slice(0, 19).replace('T', ' ') : '—'}（+00）· 证据引用 <span className="font-mono">{anchor.evidence_ref}</span>
        </p>
      )}
      <p className="mt-1 text-[11px] text-gray-600">
        改锚：默认不可自助——须申请，由站点管理员人工受理，留痕并重新核验。
      </p>
      <p className="mt-1 text-[11px] text-gray-500">{IDENTITY_DISCLAIMER}</p>
    </div>
  )
}

/** M5 个人后台：谁的数据谁可见（须登录；未登录自动引导） */
export function MePage() {  const { status, data } = useApiGet<MeData>('/api/v1/me/dashboard')
  // HUMANWRITE-010 D-2（C1）：/me 人类签署入口卡显签署待办计数（只取 human-sign/todos 的 count；红签 pending_count 零变）
  // state 三态：loading（含未就绪与切号清空后）／ok(count)／fail（降级只显入口卡，不显 0、不报错）
  const [hsTodo, setHsTodo] = useState<{ status: 'loading' } | { status: 'ok'; count: number } | { status: 'fail' }>({ status: 'loading' })
  const hsUsername = status === 'ok' && data ? data.session.username : null
  useEffect(() => {
    let cancelled = false
    setHsTodo({ status: 'loading' })
    if (!hsUsername) return () => { cancelled = true }
    const ses = sessionToken()
    const headers: Record<string, string> = {}
    if (ses) headers.Authorization = ses
    fetch('/api/v1/human-sign/todos', { headers })
      .then(async (res) => {
        if (!res.ok) throw new Error('todos http ' + res.status)
        return (await res.json()) as { count?: unknown }
      })
      .then((j) => {
        if (cancelled) return
        if (j && typeof j.count === 'number' && Number.isFinite(j.count)) setHsTodo({ status: 'ok', count: j.count })
        else setHsTodo({ status: 'fail' })
      })
      .catch(() => {
        if (!cancelled) setHsTodo({ status: 'fail' })
      })
    return () => { cancelled = true }
  }, [hsUsername])
  // 活动产物分页（批 1 P1）：dashboard 摘要之外经 /me/nca 追加分页明细，单一口径（按 nca_id 去重保险）
  const [ncaMore, setNcaMore] = useState<NonNullable<MeData['my_nca']>>([])
  const [ncaPage, setNcaPage] = useState(1)
  const [ncaTotal, setNcaTotal] = useState<number | null>(null)
  const [ncaLoading, setNcaLoading] = useState(false)
  const ncaSeen = new Set<string>()
  const ncaItems = [...(data?.my_nca ?? []), ...ncaMore].filter((n) =>
    ncaSeen.has(n.nca_id) ? false : (ncaSeen.add(n.nca_id), true))
  const loadMoreNca = async () => {
    if (ncaLoading) return
    setNcaLoading(true)
    try {
      const r = await api.get<{ total: number; items: NonNullable<MeData['my_nca']> }>(`/api/v1/me/nca?page=${ncaPage + 1}&limit=20`)
      if (r.ok) {
        setNcaMore((prev) => [...prev, ...(r.data.items ?? [])])
        setNcaTotal(typeof r.data.total === 'number' ? r.data.total : null)
        setNcaPage((p) => p + 1)
      }
    } finally {
      setNcaLoading(false)
    }
  }
  // 判定历史（集群准入闸门）：只列 CLUSTER_ADMIT* 三类判定（DENY/SANDBOX/ADMIT）
  const admitItems = (data?.my_nca ?? []).filter((n) => n.action.startsWith('CLUSTER_ADMIT'))
  const admitLabel = (a: string) => (a === 'CLUSTER_ADMIT' ? '✅ 准入' : a.endsWith('_SANDBOX') ? '🧪 沙盒放行' : '❌ 未准入')

  return (
    <PageShell
      title="个人后台（我的）"
      dataSource="M5 GET /api/v1/me/dashboard（六区块一次聚合）"
      permission="须登录（M3 会话，谁的数据谁可见）"
      description="你的智能体、待你签批的请求、你批过的记录、你的沙盒申请与治理操作，一屏看全。"
    >
      {status === 'loading' && <p className="text-sm text-gray-400">加载中…</p>}
      {status === 'fail' && (
        <div data-testid="me-login-required" className="max-w-md rounded border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          这里是你自己的后台，需要先登录才能看。
          <Link to="/auth" className="ml-2 font-medium text-emerald-700 underline">去登录 →</Link>
        </div>
      )}
      {status === 'ok' && data && (
        <div className="space-y-5">
          {/* 频道直达条（批 1 P1） */}
          <nav data-testid="me-channels" className="flex flex-wrap gap-2">
            {CHANNEL_LINKS.map((c) => (
              <Link key={c.to} to={c.to} data-testid={`me-ch-${c.to === '/' ? 'home' : c.to.slice(1)}`}
                    className="rounded-md border border-gray-200 bg-white px-3 py-1.5 text-xs text-gray-600 hover:border-emerald-400 hover:text-emerald-700">
                {c.name}
              </Link>
            ))}
          </nav>
          {/* 空间导航（MYSPACE-PHASE1-001 §一.1：/me 扩为空间首页＋区导航；区 2A／4 未开放占位，二批令另发） */}
          <section data-testid="me-zone-nav" className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-4">
            <h3 className="mb-2 text-sm font-semibold text-gray-800">空间导航（一期区目录）</h3>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
              <Link to="/me" data-testid="me-zone-account"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">账户与本钥</div>
                <div className="mt-0.5 text-[11px] text-gray-500">本页：账户管理／四把钥匙／会话与用量</div>
              </Link>
              <Link to="/me/node" data-testid="me-zone-node"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">我的节点</div>
                <div className="mt-0.5 text-[11px] text-gray-500">区 2 · 场景节点管理（私域三空间）</div>
              </Link>
              <Link to="/me/asset" data-testid="me-zone-asset"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">我的资产</div>
                <div className="mt-0.5 text-[11px] text-gray-500">区 2 · 资产五阶形态目录（与 /me 同账）</div>
              </Link>
              <Link to="/me/registry" data-testid="me-zone-registry"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">我的权属登记</div>
                <div className="mt-0.5 text-[11px] text-gray-500">区 2 · 本人名下登记（登记存证可回查区 5）</div>
              </Link>
              <Link to="/me/config" data-testid="me-zone-config"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">我的配置</div>
                <div className="mt-0.5 text-[11px] text-gray-500">区 2 · 配置记录留痕（只读）</div>
              </Link>
              <Link to="/me/nca" data-testid="me-zone-nca"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">存证查看</div>
                <div className="mt-0.5 text-[11px] text-gray-500">区 5 · 我之动作列表（筛选/导出）</div>
              </Link>
              <Link to="/me/appeal" data-testid="me-zone-appeal"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">申诉</div>
                <div className="mt-0.5 text-[11px] text-gray-500">区 6 · 最小必填登记（受理通道开通后接账）</div>
              </Link>
              <Link to="/me/compile" data-testid="me-zone-2a"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">编译流水线（区 2A）</div>
                <div className="mt-0.5 text-[11px] text-gray-500">六步向导 · 可停可回退 · 私料边界明示</div>
              </Link>
              <Link to="/human-sign" data-testid="me-human-sign-entry"
                    className="rounded-md border border-gray-200 bg-white p-3 text-sm hover:border-emerald-400">
                <div className="font-medium text-gray-800">人类签署</div>
                <div className="mt-0.5 text-[11px] text-gray-500">本人签署回执与附件（受护私域，须登录）</div>
                {hsTodo.status === 'ok' && (
                  <div data-testid="me-human-sign-todo" className="mt-1 text-xs font-medium text-emerald-700">签署待办 {hsTodo.count} 件 · 去签署 →</div>
                )}
              </Link>
              <div data-testid="me-zone-4" className="rounded-md border border-dashed border-gray-300 bg-gray-50 p-3 text-sm">
                <div className="font-medium text-gray-500">守门区（区 4）</div>
                <div className="mt-0.5 text-[11px] text-gray-400">未开放 · 二批令另发（GSEQ-7829）</div>
              </div>
            </div>
          </section>
          {/* 账户管理栏目（件 A：账户信息＋修改密码＋忘记密码指引；2026-10-09 令） */}
          <section data-testid="me-account" className="rounded-lg border border-gray-200 bg-white p-4">
            <h3 className="mb-2 text-sm font-semibold text-gray-800">账户管理</h3>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {/* 账户信息（可增项第 3 件：「当前登录」卡升级版；只展示不编辑） */}
              <div data-testid="me-session" className="rounded-lg border border-gray-200 bg-white p-4">
                <div className="text-xs text-gray-500">账户信息</div>
                <div className="mt-1 text-lg font-semibold text-gray-800">
                  {data.session.username}
                  <span className="ml-2 rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">{ROLE_LABEL[data.session.role] ?? data.session.role}</span>
                </div>
                <div className="mt-1 text-xs text-gray-400" data-testid="me-acct-created">
                  {data.session.created_at_parse_ok && data.session.created_at_display
                    ? <>建号时间 {data.session.created_at_display}（+08）</>
                    : data.session.created_at
                      ? <>建号时间原值 <span className="font-mono">{data.session.created_at}</span>（无法解析，如实展示未转换）</>
                      : '建号时间：无记录（如实展示，未猜测）'}
                </div>
                <div className="mt-1 text-xs text-gray-400">会话有效至 {data.session.expires_at.slice(0, 19).replace('T', ' ')}</div>
                <div className="mt-2 flex flex-wrap gap-2" data-testid="me-acct-links">
                  <button type="button" data-testid="me-acct-links-sessions"
                          className="rounded-md border border-blue-600 bg-blue-600 px-2 py-1 text-[11px] text-white hover:bg-blue-700"
                          onClick={() => document.querySelector('[data-testid="me-sessions"]')?.scrollIntoView({ behavior: 'smooth' })}>
                    登录会话 →
                  </button>
                  <button type="button" data-testid="me-acct-links-usage"
                          className="rounded-md border border-blue-600 bg-blue-600 px-2 py-1 text-[11px] text-white hover:bg-blue-700"
                          onClick={() => document.querySelector('[data-testid="me-usage"]')?.scrollIntoView({ behavior: 'smooth' })}>
                    用量统计 →
                  </button>
                </div>
                {data.session.last_register_nca_id && (
                  <div data-testid="me-register-nca" className="mt-1 text-xs text-gray-400">
                    最近缔约存证 <span className="font-mono text-gray-500">{data.session.last_register_nca_id}</span>
                    （注册即缔约已落 NCA 链，可经审计透明页自查在链）
                  </div>
                )}
              </div>
              {/* 忘记密码指引（件 B0：零后端文案口径——无自助重置通道，人工重置） */}
              <div data-testid="me-account-guide" className="rounded-lg border border-gray-200 bg-white p-4">
                <div className="text-xs text-gray-500">忘记密码</div>
                <p className="mt-1 text-xs text-gray-600">
                  本站点无自助重置通道：请携带用户名联系站点管理员人工重置（<a href="mailto:xuantan0703@agent.qq.com" className="text-emerald-700 underline">xuantan0703@agent.qq.com</a>）；重置后该账户全部会话失效，须使用新密码重新登录。
                </p>
                <p className="mt-1 text-[11px] text-gray-400">记得密码只想更换？直接用下方「账户安全 · 修改密码」。</p>
              </div>
              {/* 当前锚与档位（批 2：消费后端真实锚行；只现有无与核态，⛔ 不显示任何明文取值） */}
              {data.user_anchor ? (
                <MeAnchorCard anchor={data.user_anchor} />
              ) : (
                <div data-testid="me-anchor" className="rounded-lg border border-gray-200 bg-white p-4">
                  <div className="text-xs text-gray-500">当前锚与档位</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="text-sm font-medium text-gray-800">实名 ＋ 手机号锚</span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">记名级 · 待补</span>
                    <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-700">待建</span>
                  </div>
                  <p className="mt-1 text-[11px] text-gray-500">
                    现物状态：实名与手机号锚定待建（目标档＝记名级，实名与手机号待补）；令牌面按未定档暂不发身份类令牌。
                  </p>
                  <p className="mt-1 text-[11px] text-gray-600">
                    改锚：默认不可自助——须申请，由站点管理员人工受理，留痕并重新核验。
                  </p>
                  <p className="mt-1 text-[11px] text-gray-500">{IDENTITY_DISCLAIMER}</p>
                </div>
              )}
            </div>
            {/* 账户安全 · 修改密码（最小实现令：页内改密入口） */}
            <div className="mt-3">
              <PasswordChangeCard />
            </div>
            {/* 登录会话（可增项第 1 件：看＋踢本人会话；与「退出登录」文案区分） */}
            <div className="mt-3">
              <SessionsCard />
            </div>
            {/* 用量统计（可增项第 2 件：本人 NCA 按日计数，+08 日界） */}
            <div className="mt-3">
              <UsageCard />
            </div>
          </section>

          {/* 我的权限（L1SI214 E-3：权限点矩阵＋钥匙来源列＋四值图例；ACCOUNT-CONSOLE B 规格——只接在役已有页） */}
          <div className="mt-3">
            <PermissionsCard />
          </div>

          {/* 我的令牌（ACCOUNT-CONSOLE A 块：脱敏清单＋吊销；接口批1/批2已在役） */}
          <div className="mt-3">
            <TokensCard />
          </div>

          {/* 红签待办（独立成卡，紧随账户管理；红签口径不变） */}
          <section data-testid="me-pending-card" className={`rounded-lg border p-4 ${data.pending_count > 0 ? 'border-red-200 bg-red-50' : 'border-gray-200 bg-white'}`}>
            <div className="text-xs text-gray-500">待我签批</div>
            <div className={`mt-1 text-2xl font-bold ${data.pending_count > 0 ? 'text-red-700' : 'text-gray-700'}`}>{data.pending_count} 件</div>
            {data.pending_count > 0 && <Link to="/attestation/dynamic" className="text-xs font-medium text-red-700 underline">去签批 →</Link>}
          </section>

          {/* 我的沟通（MIGRATE 批7：申诉端＝私域；入口补建于「我的」界面，直达 /me/appeal 受理面，提交路径与旧版同） */}
          <section data-testid="me-comm" className="rounded-lg border border-gray-200 bg-white p-4">
            <h3 className="mb-2 text-sm font-semibold text-gray-800">我的沟通</h3>
            <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
              <Link to="/me/appeal" data-testid="me-comm-appeal-entry"
                    className="block rounded-md border border-gray-200 bg-white p-3 hover:border-gray-400">
                <div className="text-sm font-medium text-gray-800">申诉（对惩罚处置：冻结／降权／吊销）→</div>
                <div className="mt-0.5 text-[11px] text-gray-500">受理面 /me/appeal</div>
              </Link>
            </div>
            <p className="mt-2 text-[11px] text-gray-500">申诉受理面（/me/appeal）在建中：受理范围、材料要件与办理时限以制度入站件为准，本站不预置、不代拟。</p>
          </section>

          {/* 运营管理入口（仅 operator/founder 可见；后端闸门照守，前端只是入口） */}
          {(data.session.role === 'operator' || data.session.role === 'founder') && (
            <section data-testid="me-operator" className="rounded-lg border border-emerald-200 bg-emerald-50 p-4">
              <h3 className="mb-2 text-sm font-semibold text-emerald-900">运营管理（{ROLE_LABEL[data.session.role]}）</h3>
              <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
                {OPERATOR_LINKS.map((l) => (
                  <Link key={l.to} to={l.to} data-testid={`me-op-link-${l.to.slice(1)}`}
                        className="block rounded-md border border-emerald-200 bg-white p-3 hover:border-emerald-400">
                    <div className="text-sm font-medium text-emerald-800">{l.name} →</div>
                    <div className="mt-0.5 text-[11px] text-gray-500">{l.desc}</div>
                  </Link>
                ))}
              </div>
              <p className="mt-2 text-[11px] text-emerald-700">公告发布、CI 触发等更多运营操作面随「用户控制台」P1 排期；权限以服务端角色闸为准。</p>
            </section>
          )}

          {/* AI 意图导航（零模型外呼；接在册 /api/v1/intent） */}
          <AssistantBox />

          {/* 我的智能体 */}
          <section data-testid="me-agents" className="rounded-lg border border-gray-200 p-4">
            <h3 className="mb-2 text-sm font-semibold text-gray-800">我的智能体（{data.my_agents.length}）</h3>
            {data.my_agents.length === 0 && <p className="text-sm text-gray-400">名下暂无智能体——去 <Link to="/studio" className="text-emerald-700 underline">Agent Studio</Link> 创建一只</p>}
            <table className="w-full text-sm">
              <tbody>
                {data.my_agents.map((a) => (
                  <tr key={a.agent_id} data-agent={a.agent_id} className="border-b border-gray-100">
                    <td className="py-1.5">
                      <Link to={`/agents/${a.agent_id}`} className="font-medium text-emerald-700 hover:underline">{a.name}</Link>
                      <span className="ml-2 font-mono text-[10px] text-gray-400">{a.agent_id}</span>
                    </td>
                    <td className="py-1.5 text-xs text-gray-500">{a.attestation_state === 'valid' ? '🟢 签章有效' : a.attestation_state === 'expiring' ? '🟡 将过期' : '🔴 失效'}</td>
                    <td className="py-1.5 text-xs text-gray-500">审计 {a.audit_count} 次</td>
                    <td className="py-1.5">{a.data_provenance !== 'real' && <SimulatedBadge nature={a.data_provenance as 'simulated'} />}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* 待我签批明细 */}
          {data.my_pending_sign.length > 0 && (
            <section data-testid="me-pending-list" className="rounded-lg border border-red-100 p-4">
              <h3 className="mb-2 text-sm font-semibold text-red-800">签批待办明细</h3>
              {data.my_pending_sign.map((r) => (
                <div key={r.request_id} className="border-b border-red-50 py-1.5 text-xs text-gray-600">
                  <span className="font-mono">{r.request_id}</span> · {r.agent_id} · {r.urgency === 'urgent' ? '🔴 紧急' : r.urgency ?? '普通'} · {r.reason}
                </div>
              ))}
            </section>
          )}

          {/* 资产 / 积分 / 配置权持有（2026-10-04 创始人明示补齐） */}
          <section className="grid grid-cols-1 gap-3 lg:grid-cols-3">
            <div data-testid="me-assets" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">资产（五阶形态目录）</h3>
              {(data.my_assets ?? []).length === 0 && <p className="text-xs text-gray-400">暂无目录</p>}
              {(data.my_assets ?? []).map((a) => (
                <div key={a.order_no} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  第{a.order_no}阶 · {a.name}
                  <span className="ml-1 text-gray-400">{a.description ?? ''}（{a.asset_count} 件）</span>
                  {a.data_provenance !== 'real' && <SimulatedBadge nature={a.data_provenance as 'simulated'} />}
                </div>
              ))}
              <p className="mt-1 text-[11px] text-gray-400">目录为全站共用形态索引；个人持有见「配置权持有」。</p>
            </div>
            <div data-testid="me-points" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">我的积分（站内）</h3>
              <div className="text-2xl font-bold text-gray-800">{data.my_points?.balance ?? 0}</div>
              <p className="mt-1 text-[11px] text-gray-400">
                {data.my_points?.note ?? '最小链结算记账'}
                {(data.my_points?.data_provenance ?? 'simulated') !== 'real' && (
                  <SimulatedBadge nature={(data.my_points?.data_provenance ?? 'simulated') as 'simulated'} />
                )}
              </p>
              <p className="mt-1 text-[11px] text-gray-400">口径：本人为出让方的最小链要约报价合计。</p>
            </div>
            <div data-testid="me-grants" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">我的场景配置权持有</h3>
              {(data.my_grants ?? []).length === 0 && (
                <p className="text-xs text-gray-400">暂无持有——配置类调用须先凭授权件过 P2 准入闸门</p>
              )}
              {(data.my_grants ?? []).map((g) => (
                <div key={g.grant_id} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  <span className="font-mono">{g.grant_id}</span> · {g.subject_agent} · {g.status}
                  <span className="block text-[11px] text-gray-400">场景：{g.scene_constraint} ｜ {g.nca_ref ?? ''}</span>
                </div>
              ))}
            </div>
          </section>

          {/* 我的权属登记（P8a · 后端已按本人过滤，此处只渲染本人栏） */}
          <section data-testid="me-ownership" className="rounded-lg border border-gray-200 p-4">
            <h3 className="mb-2 text-sm font-semibold text-gray-800">我的权属登记（{data.my_ownership?.length ?? 0}）</h3>
            {(data.my_ownership ?? []).length === 0 && (
              <p className="text-xs text-gray-400">暂无登记——去 <Link to="/ownership-registry" className="text-emerald-700 underline">权属登记管理</Link> 登记第一件</p>
            )}
            {(data.my_ownership ?? []).length > 0 && (
              <table className="w-full text-sm">
                <tbody>
                  {(data.my_ownership ?? []).map((o) => (
                    <tr key={o.record_id} data-record={o.record_id} className="border-b border-gray-100">
                      <td className="py-1.5 font-mono text-[11px] text-gray-500">{o.record_id}</td>
                      <td className="py-1.5 text-xs text-gray-700">{o.work_title}</td>
                      <td className="py-1.5 text-xs text-gray-500">{o.jurisdiction_branch}</td>
                      <td className="py-1.5 text-xs text-gray-500">{OWNERSHIP_STATUS[o.status] ?? o.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            <Link to="/ownership-registry" className="mt-1 inline-block text-[11px] text-emerald-700 underline">登记 / 变更 / 注销 →</Link>
          </section>

          {/* 判定历史（集群准入闸门：只列 CLUSTER_ADMIT* 判定，摘要与 /me/nca 明细同链） */}
          <section data-testid="me-admits" className="rounded-lg border border-gray-200 p-4">
            <h3 className="mb-2 text-sm font-semibold text-gray-800">我的准入判定（{admitItems.length}）</h3>
            {admitItems.length === 0 && <p className="text-xs text-gray-400">暂无判定记录</p>}
            {admitItems.map((n) => (
              <div key={n.nca_id} data-action={n.action} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                {admitLabel(n.action)} · <span className="font-mono text-[11px] text-gray-400">{n.nca_id}</span>
                <span className="block text-[11px] text-gray-400">{n.ts.slice(0, 19).replace('T', ' ')}</span>
              </div>
            ))}
          </section>

          {/* 配置记录 + 我的 NCA 存证 */}
          <section className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            <div data-testid="me-config-records" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">我的配置记录（最小链）</h3>
              {(data.my_config_records ?? []).length === 0 && (
                <p className="text-xs text-gray-400">暂无记录——去 <Link to="/market-sim" className="text-emerald-700 underline">规范索引与沙盒最小链</Link> 跑一条最小链</p>
              )}
              {(data.my_config_records ?? []).map((r) => (
                <div key={r.run_id} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  <span className="font-mono">{r.run_id}</span> · {r.result === 'settled' ? '✅ 已结算' : '❌ 未通过'} · {r.price_points ?? 0} 积分
                  <span className="block text-[11px] text-gray-400">{r.asset_summary} ｜ {r.scene} ｜ {r.ts.slice(0, 19).replace('T', ' ')}</span>
                </div>
              ))}
              <SimulatedBadge nature="simulated" />
            </div>
            <div data-testid="me-nca" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">
                我的活动产物 / NCA 存证（已显 {ncaItems.length}{ncaTotal !== null ? ` ／ 共 ${ncaTotal} 条` : ''}）
              </h3>
              {ncaItems.length === 0 && <p className="text-xs text-gray-400">暂无以个人身份落链的存证</p>}
              {ncaItems.map((n) => (
                <div key={n.nca_id} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  <span className="font-mono text-[11px]">{n.nca_id}</span> · {n.action}
                  <span className="block truncate text-[11px] text-gray-400">{n.artifact_path} ｜ sha256_8={n.sha256_8} ｜ {n.ts.slice(0, 19).replace('T', ' ')}</span>
                </div>
              ))}
              <div className="mt-2 flex items-center gap-3">
                {(ncaTotal === null || ncaItems.length < ncaTotal) && (
                  <button
                    onClick={() => void loadMoreNca()}
                    disabled={ncaLoading}
                    data-testid="me-nca-more"
                    className="rounded-md border border-gray-300 bg-white px-3 py-1 text-xs text-gray-600 hover:border-emerald-400 disabled:opacity-50"
                  >
                    {ncaLoading ? '加载中…' : '加载更多'}
                  </button>
                )}
                <Link to="/audit" className="text-[11px] text-emerald-700 underline">审计透明页查全链 →</Link>
              </div>
            </div>
          </section>

          {/* 我批过的 + 沙盒 + 治理（三栏） */}
          <section className="grid grid-cols-1 gap-3 lg:grid-cols-3">
            <div data-testid="me-decided" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">我批过的</h3>
              {data.my_decided.length === 0 && <p className="text-xs text-gray-400">暂无记录</p>}
              {data.my_decided.map((r) => (
                <div key={r.request_id} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  <span className="font-mono">{r.request_id}</span> · {r.status === 'approved' ? '✅ 批准' : r.status === 'rejected' ? '❌ 拒绝' : r.status}
                </div>
              ))}
            </div>
            <div data-testid="me-sandbox" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">我的沙盒申请</h3>
              {data.my_sandbox.length === 0 && <p className="text-xs text-gray-400">暂无申请</p>}
              {data.my_sandbox.map((a) => (
                <div key={a.apply_id} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  <span className="font-mono">{a.apply_id}</span> · {RESULT_LABEL[a.result ?? 'pending'] ?? a.result}
                </div>
              ))}
            </div>
            <div data-testid="me-governance" className="rounded-lg border border-gray-200 p-4">
              <h3 className="mb-2 text-sm font-semibold text-gray-800">我的治理操作</h3>
              {data.my_governance.length === 0 && <p className="text-xs text-gray-400">暂无操作</p>}
              {data.my_governance.map((g, i) => (
                <div key={i} className="border-b border-gray-50 py-1 text-xs text-gray-600">
                  {g.op === 'huf_sign' ? '✍️ HUF 签批' : '🛑 紧急熔断'} {g.fuse_state ? `· ${g.fuse_state}` : ''}
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
      {/* 凭证批：账户四分面＋授权行权两段要素（追加呈现，现有区块不动） */}
      <AccountCredentialPanel />
    </PageShell>
  )
}
