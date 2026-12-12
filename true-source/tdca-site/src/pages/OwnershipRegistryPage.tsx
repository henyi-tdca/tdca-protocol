// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: P8a /ownership-registry 权属登记管理（上站）
// 约束矩阵: 组四 P8a 要件（登记二分·凡具表达形式者皆可登记·场景非必须·
//           法域四支仅索引·四条不公开负空间·转让许可归 8b）
// 复用: PageShell / SimulatedBadge / api（会话令牌自动注入）
// =============================================================================
import { Fragment, useEffect, useState } from 'react'
import { api } from '@/lib/client'
import { PageShell } from '@/components/PageShell'
import { SimulatedBadge } from '@/lib/SimulatedBadge'
import { StateFaceBadge } from '@/components/StateFaceBadge'

interface RuleView {
  entry: string
  lineage_required: string
  scene_optional: boolean
  jurisdiction_branches: { key: string; branch: string; entry: string }[]
  no_legal_judgement: string
  out_of_scope: string
  non_public_four: string[]
}

interface RecordView {
  record_id: string
  status: string
  jurisdiction_branch: string
  work_title: string
  owner_ref: string
  source_lineage: string
  scene: string | null
  nca_ref: string
  data_provenance: string
  registration?: {
    state: string
    state_display: string
    third_party_effect: boolean
    as_of: string
    evidence: string | null
    certificate_no: string | null
  }
}

interface TimelineEvent {
  event: string
  actor: string
  ts: string
  nca_ref: string
}

interface FourReq {
  key: string
  ready: boolean
  note: string
}

interface HistoryView {
  record_id: string
  status: string
  timeline: TimelineEvent[]
  four_requirements: FourReq[]
}

const STATUS_LABEL: Record<string, string> = {
  registered: '在册',
  cancelled: '已注销',
}

const BRANCH_LABEL: Record<string, string> = {
  copyright: '表达形式→著作权',
  patent: '发明→专利法',
  data: '数字结构化→数据法',
  trademark: '标识→商标法',
  unspecified: '不预判法域',
}

export function OwnershipRegistryPage() {
  const [rules, setRules] = useState<RuleView | null>(null)
  const [records, setRecords] = useState<RecordView[]>([])
  const [msg, setMsg] = useState('')
  const [title, setTitle] = useState('')
  const [owner, setOwner] = useState('')
  const [lineage, setLineage] = useState('')
  const [evidence, setEvidence] = useState('')
  const [branch, setBranch] = useState('unspecified')
  const [scene, setScene] = useState('')
  const [amendId, setAmendId] = useState('')
  const [amendNote, setAmendNote] = useState('')
  const [cancelId, setCancelId] = useState('')
  const [expandedId, setExpandedId] = useState('')
  const [histories, setHistories] = useState<Record<string, HistoryView>>({})

  const loadRules = async () => {
    const r = await api.get<RuleView>('/api/v1/ownership/rules')
    if (r.ok) setRules(r.data)
  }
  const loadRecords = async () => {
    const r = await api.get<{ records: RecordView[] }>('/api/v1/ownership/query')
    if (r.ok) setRecords(r.data.records)
  }
  const loadHistory = async (recordId: string) => {
    if (histories[recordId]) return
    const r = await api.get<HistoryView>(`/api/v1/ownership/history/${recordId}`)
    if (r.ok) setHistories((h) => ({ ...h, [recordId]: r.data }))
  }
  useEffect(() => {
    void loadRules()
    void loadRecords()
  }, [])

  const onRegister = async () => {
    setMsg('')
    const r = await api.post<{ record_id: string }>(
      '/api/v1/ownership/register',
      { work_title: title, owner_ref: owner, source_lineage: lineage,
        jurisdiction_branch: branch, scene,
        registration_state: 'REG-INTERNAL', third_party_effect: false,
        evidence })
    if (!r.ok) { setMsg(`登记失败：${r.reason}`); return }
    // RG-5：⛔ 简写「已登记」——内部登记显全称（MINPATH-001／TDCA-STD-L1SI250-REGINTERNAL-001）
    setMsg(`内部登记（未接通国家登记）：${r.data.record_id}（场景非必须；未载明不影响登记）`)
    setTitle(''); setOwner(''); setLineage(''); setScene(''); setEvidence('')
    void loadRecords()
  }
  const onAmend = async () => {
    setMsg('')
    const r = await api.post<{ data: { status: string } }>(
      '/api/v1/ownership/amend',
      { record_id: amendId, note: amendNote })
    setMsg(r.ok ? `已变更：${amendId}` : `变更失败：${r.reason}`)
    if (r.ok) { setAmendId(''); setAmendNote(''); void loadRecords() }
  }
  const onCancel = async () => {
    setMsg('')
    const r = await api.post<{ data: { status: string } }>(
      '/api/v1/ownership/cancel', { record_id: cancelId })
    setMsg(r.ok ? `已注销：${cancelId}（留存为历史档案）` : `注销失败：${r.reason}`)
    if (r.ok) { setCancelId(''); void loadRecords() }
  }

  return (
    <PageShell
      title="权属登记管理（P8a）"
      dataSource="A-19 /api/v1/ownership/*（登记／变更／注销／查询）"
      permission="登录 DID"
      description="登记二分之权属侧：凡具表达形式者皆可登记；须载生成来源谱系；场景非必须；法域四支仅索引不代法律判定。">
      <div className="space-y-4">
        <div className="flex items-center gap-2 text-xs text-gray-500">
          登记二分：权属登记＝归谁（本页）／授权登记＝谁能怎么用（8b，⛔ 一期不做）
          <SimulatedBadge nature="simulated" />
        </div>

        {rules && (
          <section data-testid="or-rules" className="rounded-lg border border-blue-200 bg-blue-50/50 p-4 text-sm">
            <h3 className="mb-2 font-semibold text-blue-800">登记口径</h3>
            <p>入口：{rules.entry}；{rules.lineage_required}。</p>
            <p>
              法域四支（仅索引分支）：
              {rules.jurisdiction_branches.map((b) => `${b.entry}→${b.branch}`).join('／')}
            </p>
            <p className="text-xs text-gray-600">{rules.no_legal_judgement}</p>
            <p className="text-xs text-gray-600">
              四条不公开负空间：{rules.non_public_four.join('／')}（写入拦截／读取脱敏）
            </p>
            <p className="text-xs text-gray-600">{rules.out_of_scope}</p>
          </section>
        )}

        <section data-testid="or-register">
          <h2>权属登记</h2>
          <input placeholder="登记对象·表达形式（如：智能体生成绘画《渡口》数字图）" value={title}
            onChange={(e) => setTitle(e.target.value)} />
          <input placeholder="权利人引用（如：did:tdca:founder 或本账号用户名）" value={owner}
            onChange={(e) => setOwner(e.target.value)} />
          <input placeholder="生成来源谱系·必填（如：agent-001 × 场景写生 × 2026-10）" value={lineage}
            onChange={(e) => setLineage(e.target.value)} />
          <input placeholder="登记依据·必填（引用编号，如自许可件号或 NCA 号）" value={evidence}
            onChange={(e) => setEvidence(e.target.value)} />
          <select value={branch} onChange={(e) => setBranch(e.target.value)}
            aria-label="法域分支">
            <option value="unspecified">不预判法域</option>
            <option value="copyright">表达形式→著作权</option>
            <option value="patent">发明→专利法</option>
            <option value="data">数字结构化→数据法</option>
            <option value="trademark">标识→商标法</option>
          </select>
          <input placeholder="场景·选填（如：scene-painting-01；无场景不拒登记）" value={scene}
            onChange={(e) => setScene(e.target.value)} />
          <button onClick={onRegister}>登记</button>
        </section>

        <section data-testid="or-amend">
          <h2>权属变更</h2>
          <input placeholder="record_id（如：OWR-20261004-a1b2c3）" value={amendId}
            onChange={(e) => setAmendId(e.target.value)} />
          <input placeholder="变更附言（如：权利人更名，附新引用）" value={amendNote}
            onChange={(e) => setAmendNote(e.target.value)} />
          <button onClick={onAmend}>变更</button>
        </section>

        <section data-testid="or-cancel">
          <h2>权属注销</h2>
          <input placeholder="record_id（如：OWR-20261004-a1b2c3）" value={cancelId}
            onChange={(e) => setCancelId(e.target.value)} />
          <button onClick={onCancel}>注销</button>
          {msg && <p role="status">{msg}</p>}
        </section>

        <section data-testid="or-query">
          <h2>权属查询</h2>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[64rem] text-sm" data-testid="or-records-table">
              <thead>
                <tr className="text-left text-gray-500">
                  <th className="py-1 pr-2">登记号</th>
                  <th className="py-1 pr-2">状态</th>
                  <th className="py-1 pr-2">登记态</th>
                  {/* DEPLOY-002 步7：状态面列（读 /api/v1/state/asset 取单，DEPLOY-002 授权） */}
                  <th className="py-1 pr-2">状态面</th>
                  <th className="py-1 pr-2">登记对象</th>
                  <th className="py-1 pr-2">权利人</th>
                  <th className="py-1 pr-2">法域分支</th>
                  <th className="py-1 pr-2">谱系</th>
                  <th className="py-1 pr-2">场景</th>
                  <th className="py-1 pr-2">NCA</th>
                  <th className="py-1 pr-2">来源</th>
                  <th className="py-1 pr-2">历程</th>
                </tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <Fragment key={r.record_id}>
                    <tr className="border-t border-gray-100 align-top">
                      <td className="py-1 pr-2 font-mono text-xs whitespace-nowrap">{r.record_id}</td>
                      <td className="py-1 pr-2 whitespace-nowrap">
                        {r.status === 'registered'
                          ? <span className="rounded bg-green-50 px-1.5 py-0.5 text-[10px] text-green-700">{STATUS_LABEL.registered}</span>
                          : <span className="rounded bg-gray-100 px-1.5 py-0.5 text-[10px] text-gray-400">{STATUS_LABEL[r.status] ?? r.status}</span>}
                      </td>
                      <td className="py-1 pr-2 whitespace-nowrap text-xs"
                        data-testid={`or-regstate-${r.record_id}`}>
                        {r.registration?.state_display ?? '—'}
                      </td>
                      <td className="py-1 pr-2" data-testid={`or-stateface-${r.record_id}`}>
                        <StateFaceBadge assetId={r.record_id} />
                      </td>
                      <td className="py-1 pr-2">{r.work_title}</td>
                      <td className="py-1 pr-2">{r.owner_ref}</td>
                      <td className="py-1 pr-2 whitespace-nowrap">{BRANCH_LABEL[r.jurisdiction_branch] ?? r.jurisdiction_branch}</td>
                      <td className="py-1 pr-2">{r.source_lineage}</td>
                      <td className="py-1 pr-2">{r.scene ?? '—'}</td>
                      <td className="py-1 pr-2 font-mono text-xs whitespace-nowrap">{r.nca_ref}</td>
                      <td className="py-1 pr-2 text-xs text-gray-500">{r.data_provenance}</td>
                      <td className="py-1 pr-2 whitespace-nowrap">
                        <button
                          type="button"
                          data-testid={`or-expand-${r.record_id}`}
                          className="text-xs text-blue-600 underline"
                          onClick={() => {
                            setExpandedId((cur) => (cur === r.record_id ? '' : r.record_id))
                            void loadHistory(r.record_id)
                          }}>
                          {expandedId === r.record_id ? '收起' : '历程'}
                        </button>
                      </td>
                    </tr>
                    {expandedId === r.record_id && (
                      <tr className="border-t border-gray-100 bg-gray-50/60" data-testid={`or-timeline-row-${r.record_id}`}>
                        <td colSpan={11} className="px-3 py-2">
                          {!histories[r.record_id] && <p className="text-xs text-gray-500">载入中…</p>}
                          {histories[r.record_id] && (
                            <div className="flex flex-wrap gap-6">
                              <div>
                                <h4 className="mb-1 text-xs font-semibold text-gray-700">确权历程（登记／变更／注销）</h4>
                                {histories[r.record_id].timeline.length === 0 && (
                                  <p className="text-xs text-gray-500">暂无历程记录。</p>
                                )}
                                <ol className="space-y-1 border-l-2 border-blue-200 pl-3 text-xs">
                                  {histories[r.record_id].timeline.map((e) => (
                                    <li key={e.nca_ref} data-testid="or-timeline-event">
                                      <span className="font-semibold">{e.event}</span>
                                      <span className="text-gray-500"> ｜ {e.actor} ｜ {e.ts}</span>
                                      <span className="block font-mono text-[10px] text-gray-400">{e.nca_ref}</span>
                                    </li>
                                  ))}
                                </ol>
                              </div>
                              <div>
                                <h4 className="mb-1 text-xs font-semibold text-gray-700">四要件齐备度（仅标齐备与否，⛔ 法律判定）</h4>
                                <ul className="space-y-1 text-xs">
                                  {histories[r.record_id].four_requirements.map((f) => (
                                    <li key={f.key} data-testid="or-four-req">
                                      {f.ready
                                        ? <span className="rounded bg-green-50 px-1.5 py-0.5 text-[10px] text-green-700">齐备·{f.key}</span>
                                        : <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] text-amber-600">未齐·{f.key}</span>}
                                      <span className="text-gray-600"> {f.note}</span>
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            </div>
                          )}
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
          {records.length === 0 && <p className="text-sm text-gray-500">暂无登记记录。</p>}
        </section>
      </div>
    </PageShell>
  )
}
