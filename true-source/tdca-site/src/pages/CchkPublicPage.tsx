// 合规检查公开查询面（CCHKAPP-OUT-001 面①／面⑤人读承载）
// 匿名只读：原生 fetch 读取 /api/public/cchk/rules 与 /api/public/cchk/check-result-spec，
// 与机器接口同一事实源；数据源异常时显式 fail-soft 提示且不展示猜测结果。
import { useEffect, useState } from 'react'
import {
  CCHK_DISCLAIMER,
  CCHK_NOT_VERDICT,
  CCHK_FORMAL_FACE_NOTE,
  CCHK_RATE_LIMIT_TEXT,
  CCHK_AUTH_NOTES,
  CCHK_SEMANTICS,
  CCHK_STATES,
  CCHK_ON_FAIL,
  CCHK_VERIFY_NOTES,
  CCHK_AS_OF_NOTE,
  CCHK_TRACEABILITY_NOTE,
  CCHK_HASH_STEPS,
  CCHK_RINGS,
} from '../lib/cchkPublicCopy.mjs'
import type { CchkSemanticItem, CchkLabeledValue } from '../lib/cchkPublicCopy.mjs'

export interface CchkRuleItem {
  rule_id: string
  title: string
  law_source: string
  article: string
  version: string
  verification_level: string
  on_fail: string
  owner: string
  element_class: string
  law_layer: string
  applies_to: string
  rule_api: string
  source_doc_url: string
  source_doc_page: string
}

interface SourceInfo {
  family: string
  doc_filename: string
  doc_slug: string
  doc_sha256: string
  doc_sha256_16: string
  doc_api_url: string
  doc_page_url: string
}

interface RateLimitInfo {
  limit_per_minute: number
  window_seconds: number
  scope: string
  over_limit_status: number
  text: string
}

interface BaseResp {
  pack: string
  rule_pack_version: string
  pack_status: string
  rule_count: number
  digest: string
  source: SourceInfo
  disclaimer: string
  check_not_verdict: string
  formal_face_note: string
  rate_limit: RateLimitInfo
}

interface RulesResp extends BaseResp {
  online_check: boolean
  auth: string
  endpoint_paths: string[]
  rules: CchkRuleItem[]
}

interface NameMeaning {
  name: string
  meaning: string
}

interface VisibilityLevel {
  level: string
  audience: string
  content: string
}

interface ReportSpec {
  report_schema_version: string
  disclaimer: string
  check_not_verdict: string
  as_of_note: string
  header_fields: NameMeaning[]
  result_fields: NameMeaning[]
  coverage_fields: NameMeaning[]
  visibility_levels: VisibilityLevel[]
  traceability: string
  traceability_template: string
  traceability_example_url: string
  hash_verify_steps: string[]
  uncovered_note: string
  boundary_note: string
}

interface SpecResp extends BaseResp {
  online_check: boolean
  semantics: CchkSemanticItem[]
  states: CchkLabeledValue[]
  on_fail_levels: CchkLabeledValue[]
  on_fail_counts: Record<string, number>
  verification_level_counts: Record<string, number>
  verification_notes: string[]
  rings: string[]
  auth_boundary: { principle: string; notes: string[]; anonymous_read: boolean; write_route_defined: boolean }
  report_spec: ReportSpec
}

const RULE_HEADERS = ['规则号', '题名', '法源', '条文', '版本', '核验档', '失败级', '归属', '要素类', '法源层', '适用环']

function fieldRows(fields: NameMeaning[]) {
  return (
    <tbody>
      {fields.map((f) => (
        <tr key={f.name}>
          <td className="border border-slate-200 px-3 py-2 font-mono text-xs break-all">{f.name}</td>
          <td className="border border-slate-200 px-3 py-2 text-sm">{f.meaning}</td>
        </tr>
      ))}
    </tbody>
  )
}

export function CchkPublicPage() {
  const [rulesData, setRulesData] = useState<RulesResp | null>(null)
  const [specData, setSpecData] = useState<SpecResp | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const [r1, r2] = await Promise.all([
          fetch('/api/public/cchk/rules', { headers: { Accept: 'application/json' }, cache: 'no-store' }),
          fetch('/api/public/cchk/check-result-spec', { headers: { Accept: 'application/json' }, cache: 'no-store' }),
        ])
        if (!r1.ok || !r2.ok) throw new Error('http')
        const rj = (await r1.json()) as RulesResp
        const sj = (await r2.json()) as SpecResp
        if (
          !rj || !sj || !Array.isArray(rj.rules) || !Array.isArray(sj.semantics) ||
          !Array.isArray(sj.states) || !sj.report_spec || rj.rule_count !== rj.rules.length ||
          rj.rule_count === 0 || sj.rule_count !== rj.rule_count
        ) {
          throw new Error('shape')
        }
        if (!cancelled) {
          setRulesData(rj)
          setSpecData(sj)
        }
      } catch {
        if (!cancelled) setFailed(true)
      }
    }
    void load()
    return () => { cancelled = true }
  }, [])

  const disclaimer = rulesData ? rulesData.disclaimer : CCHK_DISCLAIMER
  const notVerdict = rulesData ? rulesData.check_not_verdict : CCHK_NOT_VERDICT
  const formalNote = rulesData ? rulesData.formal_face_note : CCHK_FORMAL_FACE_NOTE
  const rateText = specData ? specData.rate_limit.text : CCHK_RATE_LIMIT_TEXT
  const semantics = specData ? specData.semantics : CCHK_SEMANTICS
  const states = specData ? specData.states : CCHK_STATES
  const onFails = specData ? specData.on_fail_levels : CCHK_ON_FAIL
  const verifyNotes = specData ? specData.verification_notes : CCHK_VERIFY_NOTES
  const rings = specData ? specData.rings : CCHK_RINGS
  const authNotes = specData ? specData.auth_boundary.notes : CCHK_AUTH_NOTES

  return (
    <section data-testid="cchk-page" className="mx-auto max-w-6xl min-w-0 break-words space-y-6 p-4 text-slate-800">
      <header className="space-y-3 border-b border-slate-200 pb-4">
        <h1 className="text-2xl font-bold">合规检查公开查询</h1>
        <p data-testid="cchk-disclaimer" className="rounded bg-amber-50 px-3 py-2 font-semibold text-amber-900">{disclaimer}</p>
        <p data-testid="cchk-not-verdict" className="font-medium text-slate-700">{notVerdict}</p>
        <p className="text-sm text-slate-600">{formalNote}</p>
        {rulesData && (
          <div data-testid="cchk-pack-meta" className="space-y-1 text-sm text-slate-700">
            <p data-testid="cchk-rule-count">公开规则条数：{rulesData.rule_count} 条</p>
            <p>规则包：{rulesData.pack}　版本：{rulesData.rule_pack_version}　状态：{rulesData.pack_status}</p>
            <p className="break-all">规则包摘要值：<span className="font-mono">{rulesData.digest}</span></p>
          </div>
        )}
        {!rulesData && !failed && <p data-testid="cchk-loading" className="text-sm text-slate-500">正在加载公开规则数据…</p>}
        {failed && (
          <p data-testid="cchk-error" className="rounded bg-red-50 px-3 py-2 text-sm text-red-800">
            规则查询数据源暂不可用，本页不展示猜测结果，请稍后重试。
          </p>
        )}
      </header>

      {rulesData && (
        <section data-testid="cchk-section-rules" className="space-y-3">
          <h2 className="text-xl font-semibold">一、公开规则清单（共 {rulesData.rule_count} 条，照在册公开索引原文）</h2>
          <div className="overflow-x-auto">
            <table data-testid="cchk-rules-table" className="w-full border-collapse border border-slate-300 text-sm">
              <thead>
                <tr className="bg-slate-50">
                  {RULE_HEADERS.map((h) => <th key={h} className="border border-slate-300 px-2 py-2 text-left">{h}</th>)}
                </tr>
              </thead>
              <tbody>
                {rulesData.rules.map((r) => (
                  <tr key={r.rule_id} data-testid="cchk-rule-row">
                    <td className="border border-slate-200 px-2 py-2 font-mono text-xs whitespace-nowrap">
                      <a href={r.rule_api} target="_blank" rel="noreferrer" className="text-blue-700 underline">{r.rule_id}</a>
                    </td>
                    <td className="border border-slate-200 px-2 py-2">{r.title}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.law_source}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.article}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.version}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.verification_level}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.on_fail}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.owner}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.element_class}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.law_layer}</td>
                    <td className="border border-slate-200 px-2 py-2">{r.applies_to}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-sm">
            原文出处：
            <a href={rulesData.source.doc_page_url} target="_blank" rel="noreferrer" className="text-blue-700 underline">公开规则索引人读页</a>
            {'　｜　'}
            <a href={rulesData.source.doc_api_url} target="_blank" rel="noreferrer" className="text-blue-700 underline">公开规则索引只读接口</a>
          </p>
          <p className="text-xs text-slate-600 break-all">
            原文 sha256：<span className="font-mono">{rulesData.source.doc_sha256}</span>（前 16 位大写：{rulesData.source.doc_sha256_16}）
          </p>
        </section>
      )}

      <section data-testid="cchk-section-semantics" className="space-y-3">
        <h2 className="text-xl font-semibold">二、检查判定口径（八项）</h2>
        <ol className="list-decimal space-y-3 pl-6">
          {semantics.map((s) => (
            <li key={s.key} data-testid="cchk-semantics-item">
              <p className="font-semibold">{s.title}</p>
              <p className="text-sm">{s.detail}</p>
              <p className="text-sm text-slate-600">下一步建议：{s.next_step}</p>
            </li>
          ))}
        </ol>
      </section>

      <section data-testid="cchk-section-states" className="space-y-4">
        <h2 className="text-xl font-semibold">三、检查五态、失败级与核验规则</h2>
        <div className="grid gap-4 md:grid-cols-2">
          <ul className="space-y-2">
            {states.map((s) => <li key={s.value}><span className="font-semibold">{s.label}（{s.value}）</span>：{s.meaning}</li>)}
          </ul>
          <ul className="space-y-2">
            {onFails.map((s) => <li key={s.value}><span className="font-semibold">{s.label}</span>：{s.meaning}</li>)}
          </ul>
        </div>
        <ul className="list-disc space-y-1 pl-6 text-sm">
          {verifyNotes.map((v) => <li key={v}>{v}</li>)}
        </ul>
        <p className="text-sm text-slate-600">检查环节权威顺序（十四环）：{rings.join(' → ')}</p>
      </section>

      <section data-testid="cchk-section-auth" className="space-y-3">
        <h2 className="text-xl font-semibold">四、鉴权分级与限流说明</h2>
        <ul className="list-disc space-y-2 pl-6 text-sm">
          {authNotes.map((a) => <li key={a}>{a}</li>)}
        </ul>
        <p className="text-sm">{rateText}</p>
      </section>

      <section data-testid="cchk-section-report" className="space-y-4">
        <h2 className="text-xl font-semibold">五、检查报告对外格式与依据回指</h2>
        <p className="text-sm">{CCHK_TRACEABILITY_NOTE}</p>
        <p className="text-sm">{CCHK_AS_OF_NOTE}</p>
        {specData && (
          <>
            <p className="text-sm">报告结构版本：<span className="font-mono">{specData.report_spec.report_schema_version}</span></p>
            <h3 className="font-semibold">报告头与摘要字段</h3>
            <table className="w-full border-collapse text-sm">
              <thead><tr className="bg-slate-50"><th className="border border-slate-200 px-3 py-2 text-left">字段名</th><th className="border border-slate-200 px-3 py-2 text-left">含义与回指方式</th></tr></thead>
              {fieldRows(specData.report_spec.header_fields)}
            </table>
            <h3 className="font-semibold">单条检查结果字段（results 数组元素）</h3>
            <table className="w-full border-collapse text-sm">
              <thead><tr className="bg-slate-50"><th className="border border-slate-200 px-3 py-2 text-left">字段名</th><th className="border border-slate-200 px-3 py-2 text-left">含义与回指方式</th></tr></thead>
              {fieldRows(specData.report_spec.result_fields)}
            </table>
            <h3 className="font-semibold">覆盖统计字段</h3>
            <table className="w-full border-collapse text-sm">
              <thead><tr className="bg-slate-50"><th className="border border-slate-200 px-3 py-2 text-left">字段名</th><th className="border border-slate-200 px-3 py-2 text-left">含义与回指方式</th></tr></thead>
              {fieldRows(specData.report_spec.coverage_fields)}
            </table>
            <h3 className="font-semibold">报告三级可见范围</h3>
            <ul className="list-disc space-y-1 pl-6 text-sm">
              {specData.report_spec.visibility_levels.map((v) => (
                <li key={v.level}>{v.level}（{v.audience}）：{v.content}</li>
              ))}
            </ul>
            <p className="text-sm">{specData.report_spec.uncovered_note}</p>
          </>
        )}
        <h3 className="font-semibold">报告哈希三步复算方法</h3>
        <ol className="list-decimal space-y-1 pl-6 text-sm">
          {CCHK_HASH_STEPS.map((s) => <li key={s}>{s}</li>)}
        </ol>
        <p className="text-sm text-slate-600">{CCHK_DISCLAIMER}。{CCHK_NOT_VERDICT}</p>
      </section>

      <footer className="border-t border-slate-200 pt-4 text-sm space-y-2">
        <h2 className="font-semibold">机器可读匿名只读接口</h2>
        <ul className="list-disc space-y-1 pl-6 font-mono text-xs">
          <li><a href="/api/public/cchk/rules" target="_blank" rel="noreferrer" className="text-blue-700 underline">/api/public/cchk/rules</a></li>
          <li><a href="/api/public/cchk/check-result-spec" target="_blank" rel="noreferrer" className="text-blue-700 underline">/api/public/cchk/check-result-spec</a></li>
          {rulesData && (
            <li><a href={rulesData.rules[0].rule_api} target="_blank" rel="noreferrer" className="text-blue-700 underline">单条规则接口示例：{rulesData.rules[0].rule_api}</a></li>
          )}
        </ul>
        <p className="text-xs text-slate-500">本查询面不开放匿名在线提交个案检查，不生成个案检查结论。</p>
      </footer>
    </section>
  )
}
