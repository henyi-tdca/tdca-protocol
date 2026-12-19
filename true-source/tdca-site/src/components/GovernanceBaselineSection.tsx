// =============================================================================
// TDCA 制度水印
// 制度基线 · 运行态观测区块（/overview 内嵌）：
//   - 六块齐：头条状态／基线构成／三读数与计数／对表与触发／运行读数／可核与不可核
//   - 状态一律取接口按数据实时算得之 status，前端不自行判红绿；非 ACTIVE/DUE/EXPIRED 一律 fail-closed 样式
//   - 缺数据／接口失败：显式「未建立／未对表」，⛔ 以 0 冒充、⛔ 给绿、⛔ 造综合百分比
// =============================================================================
import type { ReactNode } from 'react'
import { useApiGet } from '@/lib/useApi'
import { SimulatedBadge } from '@/lib/SimulatedBadge'

interface BaselineBlock {
  id?: string | null
  name?: string | null
  version?: string | null
  effective_at?: string | null
  status?: string
  status_label?: string
  fail_closed?: boolean
  status_reasons?: string[]
  next_review?: string | null
  signed?: boolean | null
  digest?: string | null
  as_of?: string | null
}

interface PillarBlock {
  id?: string | null
  version?: string | null
  effective_at?: string | null
  current?: boolean | null
  baseline_pillar_version?: string | null
  signed?: boolean | null
}

interface MemberItem {
  id: string | null
  name: string | null
  role: string | null
  version: string | null
  file_version?: string | null
  effective: string | null
  status: string | null
  public: boolean | null
}

interface TriggerItem {
  hit: boolean | null
  basis: string
}

interface SourceItem {
  label: string | null
  sha256_16: string | null
  as_of: string | null
  nca_registered: boolean | null
}

interface ProvItem {
  as_of: string | null
  source: string
  endpoint: string
}

interface GovernanceBaselineData {
  as_of: string | null
  generated_at: string | null
  projection_built_at?: string | null
  nca_registry_as_of?: string | null
  data_nature: string
  data_nature_note?: string
  baseline: BaselineBlock
  pillar: PillarBlock
  members: MemberItem[]
  counts: {
    current: number | null
    retired: number | null
    pending: number | null
    name_conflicts: number | null
  }
  counts_meta?: {
    ledger_version?: string | null
    ledger_as_of?: string | null
    ledger_rows?: number | null
    scope?: string
    retired_note?: string
    name_conflicts_note?: string
    pending_note?: string | null
  }
  last_check: {
    at: string | null
    result: string
    overdue_days: number | null
    days_since_last_check: number | null
    ledger_as_of?: string | null
  }
  triggers_hit: string[]
  triggers: { 'TR-1': TriggerItem; 'TR-2': TriggerItem; 'TR-3': TriggerItem }
  triggers_note?: string
  cycle_rule?: { mode?: string; as_of?: string | null; workday_limit?: number | null } | null
  readings: { inflation: number | null; ossification: number | null; failure: number | null }
  readings_note?: { inflation: string; ossification: string; failure: string }
  runtime: {
    deliveries: number | null
    tax_settled: string | number | null
    fused: number | null
    fail_closed: number | null
    theta: number | null
    data_nature?: string | null
  }
  provenance?: Record<string, ProvItem>
  can_prove: string[]
  cannot_prove: string[]
  sources: SourceItem[]
}

/** 空值一律显式「未建立」，⛔ 以 0 冒充；自定义缺失文案用于对表日与到期日 */
export function fmtBaselineValue(v: string | number | null | undefined, missingLabel = '未建立', suffix = ''): string {
  if (v === null || v === undefined || v === '') return missingLabel
  return `${v}${suffix}`
}

function statusBadgeClass(status: string | undefined): string {
  if (status === 'ACTIVE') return 'border-green-300 bg-green-50 text-green-800'
  if (status === 'DUE') return 'border-amber-300 bg-amber-50 text-amber-800'
  if (status === 'EXPIRED') return 'border-red-300 bg-red-50 text-red-700'
  return 'border-red-400 bg-stone-100 text-red-900' // UNESTABLISHED 等一律 fail-closed，绝不给绿
}

function triggerHitLabel(hit: boolean | null): string {
  if (hit === true) return '命中'
  if (hit === false) return '代理口径内未命中'
  return '未建立'
}

function BlockShell({
  testId,
  title,
  prov,
  fallbackAsOf,
  children,
}: {
  testId: string
  title: string
  prov?: ProvItem
  fallbackAsOf?: string | null
  children: ReactNode
}) {
  const asOf = prov?.as_of ?? fallbackAsOf ?? null
  const endpoint = prov?.endpoint || '/api/v1/governance/baseline'
  return (
    <section data-testid={testId} className="rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold text-gray-900">{title}</h3>
      {children}
      <div className="mt-3 border-t border-gray-100 pt-2 text-xs text-gray-500">
        as_of：{fmtBaselineValue(asOf, '未建立')} ｜ 来源：
        <a href={endpoint} target="_blank" rel="noreferrer" className="ml-1 text-blue-700 underline underline-offset-2">
          {prov?.source || '接口/台账投影（/api/v1/governance/baseline）'}
        </a>
      </div>
    </section>
  )
}

function FailClosedBody() {
  return (
    <p className="rounded bg-red-50 p-2 text-xs text-red-700">
      [fail-closed] 未建立／未对表（接口不可用、投影缺失或水印未过；不以 0 代未建立）
    </p>
  )
}

export function GovernanceBaselineSection() {
  const { status, data, nature } = useApiGet<GovernanceBaselineData>('/api/v1/governance/baseline')
  const d = status === 'ok' ? data : null
  const unavailable = status === 'fail'
  const st = d?.baseline?.status
  const prov = d?.provenance

  return (
    <section
      data-testid="gov-baseline-section"
      data-status={unavailable ? 'FETCH_FAIL' : st || status}
      data-fail-closed={unavailable || !d ? 'true' : d.baseline.fail_closed ? 'true' : 'false'}
      className="mt-8 space-y-4 rounded-xl border border-gray-300 bg-gray-50 p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-gray-900">制度基线 · 运行态观测</h2>
        <span className="text-xs text-gray-500">匿名只读投影 · 状态由数据实时算得</span>
      </div>

      <div className="grid grid-cols-1 gap-2 rounded bg-white p-3 text-xs text-gray-700 md:grid-cols-3">
        <div>
          数据口径 <code>as_of</code>：<span data-testid="gb-as-of">{fmtBaselineValue(d?.as_of)}</span>
        </div>
        <div>
          生成时点 <code>generated_at</code>：<span data-testid="gb-generated-at">{fmtBaselineValue(d?.generated_at)}</span>
        </div>
        <div>
          数据性质 <code>data_nature</code>：
          <span data-testid="gb-data-nature">{fmtBaselineValue(d?.data_nature ?? (nature || null))}</span>
        </div>
      </div>

      {/* 1. 头条状态 */}
      <BlockShell testId="gb-block-headline" title="一、头条状态" prov={prov?.baseline} fallbackAsOf={d?.as_of}>
        {!d ? (
          unavailable ? <FailClosedBody /> : <p className="text-xs text-gray-400">加载中（读取基线投影）…</p>
        ) : (
          <div className="space-y-2">
            <div
              data-testid="gb-status-badge"
              data-status={d.baseline.status}
              className={`inline-block rounded-lg border px-3 py-2 text-sm font-bold ${statusBadgeClass(d.baseline.status)}`}
            >
              {d.baseline.fail_closed || !['ACTIVE', 'DUE', 'EXPIRED'].includes(d.baseline.status || '') ? '[fail-closed] ' : ''}
              {d.baseline.status_label || '未建立'}（{d.baseline.status || '未建立'}）
            </div>
            <div className="grid grid-cols-1 gap-1 text-xs text-gray-700 md:grid-cols-3">
              <div>复审到期日 next_review：{fmtBaselineValue(d.baseline.next_review, '未设')}</div>
              <div>基线版本：{fmtBaselineValue(d.baseline.version)} ｜ 签批生效：{d.baseline.signed === true ? '是' : d.baseline.signed === false ? '否' : '未建立'}</div>
              <div>基线件摘要：{fmtBaselineValue(d.baseline.digest)}</div>
            </div>
            <ul className="list-disc pl-5 text-xs text-gray-600">
              {(d.baseline.status_reasons || []).map((r, i) => (
                <li key={`${i}-${r.slice(0, 12)}`}>{r}</li>
              ))}
            </ul>
          </div>
        )}
      </BlockShell>

      {/* 2. 基线构成 */}
      <BlockShell testId="gb-block-members" title="二、基线构成（柱＋四件＋第六类）" prov={prov?.members} fallbackAsOf={d?.as_of}>
        {!d ? (
          unavailable ? <FailClosedBody /> : <p className="text-xs text-gray-400">加载中…</p>
        ) : (
          <div className="space-y-2 text-xs text-gray-700">
            <div>
              柱版本比对：基线载柱 {fmtBaselineValue(d.pillar.baseline_pillar_version)} ／ 现行柱 {fmtBaselineValue(d.pillar.version)}（生效 {fmtBaselineValue(d.pillar.effective_at)}）→{' '}
              {d.pillar.current === true ? '一致' : d.pillar.current === false ? '不一致（红）' : '未建立'}
            </div>
            {d.members.length === 0 ? (
              <p>成员清单未建立</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b bg-gray-50">
                      <th className="p-1.5">件名／族码</th>
                      <th className="p-1.5">角色</th>
                      <th className="p-1.5">基线载版本（件头版本）</th>
                      <th className="p-1.5">生效日</th>
                      <th className="p-1.5">基线表态</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.members.map((m, idx) => (
                      <tr key={`${m.id || idx}`} className="border-b border-gray-100">
                        <td className="p-1.5">
                          <div className="font-medium text-gray-900">{fmtBaselineValue(m.name)}</div>
                          <div className="font-mono text-[11px] text-gray-500">{fmtBaselineValue(m.id)}</div>
                        </td>
                        <td className="p-1.5">{fmtBaselineValue(m.role)}</td>
                        <td className="p-1.5">
                          {fmtBaselineValue(m.version)}
                          {m.file_version && m.file_version !== m.version ? `（${m.file_version}）` : ''}
                        </td>
                        <td className="p-1.5">{fmtBaselineValue(m.effective)}</td>
                        <td className="p-1.5">{fmtBaselineValue(m.status)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </BlockShell>

      {/* 3. 膨胀·僵化·失效三读数＋计数 */}
      <BlockShell testId="gb-block-readings" title="三、膨胀 · 僵化 · 失效三读数与在登计数" prov={prov?.readings} fallbackAsOf={d?.as_of}>
        {!d ? (
          unavailable ? <FailClosedBody /> : <p className="text-xs text-gray-400">加载中…</p>
        ) : (
          <div className="space-y-3 text-xs text-gray-700">
            <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
              <div className="rounded border border-gray-200 p-2" data-testid="gb-reading-inflation">
                <div className="font-semibold">膨胀读数：{fmtBaselineValue(d.readings.inflation)}</div>
                <p className="mt-1 text-gray-500">{d.readings_note?.inflation || '口径未建立'}</p>
              </div>
              <div className="rounded border border-gray-200 p-2" data-testid="gb-reading-ossification">
                <div className="font-semibold">
                  僵化读数：{d.readings.ossification === null || d.readings.ossification === undefined ? '未建立' : `${d.readings.ossification} 天`}
                </div>
                <p className="mt-1 text-gray-500">{d.readings_note?.ossification || '距上次对表自然日数'}</p>
              </div>
              <div className="rounded border border-gray-200 p-2" data-testid="gb-reading-failure">
                <div className="font-semibold">失效读数：{fmtBaselineValue(d.readings.failure)}</div>
                <p className="mt-1 text-gray-500">{d.readings_note?.failure || '口径未建立'}</p>
              </div>
            </div>
            <div className="rounded border border-gray-200 bg-gray-50 p-2" data-testid="gb-counts-row">
              <div className="flex flex-wrap gap-x-4 gap-y-1">
                <span>现行在登：{fmtBaselineValue(d.counts.current)}</span>
                <span>退役计数：{fmtBaselineValue(d.counts.retired)}</span>
                <span>待定计数：{fmtBaselineValue(d.counts.pending)}</span>
                <span>同名冲突：{fmtBaselineValue(d.counts.name_conflicts)}</span>
              </div>
              <p className="mt-1 text-gray-500">
                口径：{d.counts_meta?.scope || '现行性登记台账在登行'}（台账时点 {fmtBaselineValue(d.counts_meta?.ledger_as_of ?? d.last_check.ledger_as_of)}）；件数不等于健康度，不设百分比综合评分。
              </p>
              {d.counts_meta?.retired_note && <p className="text-gray-500">{d.counts_meta.retired_note}；{d.counts_meta.name_conflicts_note || ''}</p>}
            </div>
          </div>
        )}
      </BlockShell>

      {/* 4. 对表与触发 */}
      <BlockShell testId="gb-block-checks" title="四、对表与触发（上次／下次／TR-1·TR-2·TR-3）" prov={prov?.last_check} fallbackAsOf={d?.as_of}>
        {!d ? (
          unavailable ? <FailClosedBody /> : <p className="text-xs text-gray-400">加载中…</p>
        ) : (
          <div className="space-y-2 text-xs text-gray-700">
            <div className="grid grid-cols-1 gap-1 md:grid-cols-4">
              <div>上次对表：{fmtBaselineValue(d.last_check.at, '未对表')}</div>
              <div>下次复审：{fmtBaselineValue(d.baseline.next_review, '未设')}</div>
              <div>逾期天数：{fmtBaselineValue(d.last_check.overdue_days, '未建立', ' 天')}</div>
              <div>周期：{fmtBaselineValue(d.cycle_rule?.mode ?? null)}</div>
            </div>
            <p className="text-gray-600">{d.last_check.result}</p>
            <div className="space-y-1">
              {(['TR-1', 'TR-2', 'TR-3'] as const).map((k) => (
                <div key={k} data-testid={`gb-trigger-${k}`} className="rounded bg-gray-50 p-2">
                  <span className="font-semibold">{k}：{triggerHitLabel(d.triggers[k]?.hit ?? null)}</span>
                  <span className="ml-2 text-gray-600">{d.triggers[k]?.basis || ''}</span>
                </div>
              ))}
            </div>
            <div className="text-gray-500">
              命中汇总 triggers_hit：{d.triggers_hit.length ? d.triggers_hit.join('、') : '（无已确认命中项；未建立项不计入）'}
              {d.triggers_note ? ` ｜ ${d.triggers_note}` : ''}
            </div>
          </div>
        )}
      </BlockShell>

      {/* 5. 运行读数 */}
      <BlockShell testId="gb-block-runtime" title="五、运行读数（来自 /api/v1/system/overview）" prov={prov?.runtime} fallbackAsOf={d?.generated_at}>
        {!d ? (
          unavailable ? <FailClosedBody /> : <p className="text-xs text-gray-400">加载中…</p>
        ) : (
          <div className="space-y-2 text-xs text-gray-700">
            <div className="grid grid-cols-2 gap-2 md:grid-cols-5">
              <div>累计交付：{fmtBaselineValue(d.runtime.deliveries)}</div>
              <div>结算税额：{fmtBaselineValue(d.runtime.tax_settled)}</div>
              <div>熔断次数：{fmtBaselineValue(d.runtime.fused)}</div>
              <div>fail-closed 次数：{fmtBaselineValue(d.runtime.fail_closed)}</div>
              <div>正和阈值 θ：{fmtBaselineValue(d.runtime.theta)}</div>
            </div>
            <div className="flex items-center gap-2 text-gray-600">
              运行读数口径 runtime.data_nature：<span data-testid="gb-runtime-nature">{fmtBaselineValue(d.runtime.data_nature ?? null)}</span>
              {(d.runtime.data_nature === 'real' || d.runtime.data_nature === 'simulated') && (
                <SimulatedBadge nature={d.runtime.data_nature} label="模拟口径（演示数据）" />
              )}
            </div>
          </div>
        )}
      </BlockShell>

      {/* 6. 可核·不可核 */}
      <BlockShell testId="gb-block-boundary" title="六、可核与不可核（边界与来源）" prov={prov?.baseline} fallbackAsOf={d?.as_of}>
        {!d ? (
          unavailable ? <FailClosedBody /> : <p className="text-xs text-gray-400">加载中…</p>
        ) : (
          <div className="space-y-3 text-xs text-gray-700">
            <div className="rounded border border-green-200 bg-green-50/40 p-2.5">
              <div className="mb-1 font-semibold text-gray-900">可核（can_prove）｜ data_nature={d.data_nature}</div>
              <p data-testid="gb-can-prove">{d.can_prove.join(' ')}</p>
            </div>
            <div className="rounded border border-amber-200 bg-amber-50/40 p-2.5">
              <div className="mb-1 font-semibold text-gray-900">不可核与未建立边界（cannot_prove）</div>
              <p data-testid="gb-cannot-prove">{d.cannot_prove.join(' ')}</p>
            </div>
            {d.data_nature_note && <p className="text-gray-500">{d.data_nature_note}</p>}
            <div>
              <div className="mb-1 font-semibold text-gray-900">来源件与原件摘要（sha256 前 16 位大写，可回核在册原件）：</div>
              <ul className="list-disc pl-5">
                {d.sources.map((s, i) => (
                  <li key={`${s.label || 'src'}-${i}`}>
                    {fmtBaselineValue(s.label)} — sha256_16：{fmtBaselineValue(s.sha256_16)} ｜ as_of：{fmtBaselineValue(s.as_of)}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </BlockShell>
    </section>
  )
}
