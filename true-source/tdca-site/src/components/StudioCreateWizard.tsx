// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI252-UXWRITE-004 B-2 原生智能体创建收敛三步
// 约束矩阵: TDCA-AMEND-L1SI252-UXWRITE-010 §三（纯前端模拟跑·零接口零后端写入）／
//   UXWRITE-004 §三（选模板→填四要素→沙盒试跑；「沙盒跑通 ≠ 已生效」界面可见；
//   四要件与人类签名照旧 ⛔简化 ⛔代签）
// 停手自查: 未改制度四要件与签名流程（S-3）；第三步纯前端模拟（S 本批不真调沙盒面）
// =============================================================================
import { useState } from 'react'
import { SimulatedBadge } from '@/lib/SimulatedBadge'

/** 可跑最小体模板（2~3 个；每模板一句「它能做什么」） */
const TEMPLATES = [
  {
    key: 'inspector',
    name: '定时巡检员',
    desc: '它能做什么：按日程巡检站点各项读数，异常时上报一条结构化告警。',
    defaults: { role: '巡检', knowledge: '站点巡检清单', device: '云端容器', compute: '轻量', protocol: 'TDCA', permission_ttl: '24h' },
  },
  {
    key: 'qa',
    name: '文档问答员',
    desc: '它能做什么：就站内公开文档回答提问，并随答给出出处。',
    defaults: { role: '问答', knowledge: '站内公开文档目录', device: '云端容器', compute: '轻量', protocol: 'TDCA', permission_ttl: '24h' },
  },
  {
    key: 'recon',
    name: '数据对账员',
    desc: '它能做什么：按清单比对两处数据分发是否一致，并列出差异项。',
    defaults: { role: '对账', knowledge: '数据分发清单', device: '云端容器', compute: '轻量', protocol: 'TDCA', permission_ttl: '24h' },
  },
]

interface FourElements {
  goal: string // 做什么
  tools: string // 能用什么
  owner: string // 谁负责
  done: string // 怎么算完成
}

const STEP_LABELS = ['选模板', '填四要素（向导四栏）', '沙盒试跑']

export function StudioCreateWizard() {
  const [step, setStep] = useState(0)
  const [tpl, setTpl] = useState<(typeof TEMPLATES)[number] | null>(null)
  const [four, setFour] = useState<FourElements>({ goal: '', tools: '', owner: '', done: '' })
  const [overrides, setOverrides] = useState<Record<string, string>>({})
  const [runState, setRunState] = useState<'idle' | 'pass' | 'fail'>('idle')
  const [failText, setFailText] = useState('')

  const field = (k: string) => overrides[k] ?? tpl?.defaults[k as keyof typeof tpl.defaults] ?? ''

  function pick(t: (typeof TEMPLATES)[number]) {
    setTpl(t)
    setOverrides({})
    setRunState('idle')
    setStep(1)
  }

  function runSim() {
    // 向导内纯前端模拟跑（UXWRITE-010 §三：零接口、零后端写入；真跑留待沙盒面口径另令）
    const missing: string[] = []
    if (!four.goal.trim()) missing.push('「做什么」为空')
    if (!four.tools.trim()) missing.push('「能用什么」为空')
    if (!four.owner.trim()) missing.push('「谁负责」为空')
    if (!four.done.trim()) missing.push('「怎么算完成」为空')
    if (!tpl) missing.push('未选模板')
    if (missing.length > 0) {
      setRunState('fail')
      setFailText(`未跑通：${missing.join('；')}。改法：回第二步把缺的那项填上再跑。`)
      return
    }
    setRunState('pass')
    setFailText('')
  }

  return (
    <section data-testid="studio-create-wizard" className="rounded-lg border border-gray-200 p-4">
      <h3 className="mb-1 flex items-center gap-2 text-sm font-semibold text-gray-900">
        创建一只智能体（三步） <SimulatedBadge nature="simulated" />
      </h3>
      {/* 硬边界（UXWRITE-004 §三）：界面明写 */}
      <p data-testid="studio-wizard-boundary" className="mb-3 text-xs text-gray-600">
        四要件（做什么／能用什么／谁负责／怎么算完成）与人类签名照旧，⛔ 简化、⛔ 代签；转正仍走缔约三阶与签批。
      </p>
      <ol className="mb-3 flex flex-wrap gap-2 text-xs">
        {STEP_LABELS.map((t, i) => (
          <li
            key={t}
            data-testid={`studio-wizard-step-${i + 1}`}
            className={`rounded-full border px-2 py-0.5 ${step === i ? 'border-emerald-500 bg-emerald-50 font-semibold text-emerald-800' : 'border-gray-300 text-gray-500'}`}
          >
            {i + 1} · {t}
          </li>
        ))}
      </ol>

      {step === 0 && (
        <div data-testid="studio-wizard-pick" className="space-y-2">
          {TEMPLATES.map((t) => (
            <button
              key={t.key}
              data-testid={`studio-wizard-tpl-${t.key}`}
              onClick={() => pick(t)}
              className="block w-full rounded border border-gray-300 px-3 py-2 text-left text-xs hover:border-emerald-500"
            >
              <span className="font-semibold text-gray-800">{t.name}</span>
              <span className="ml-2 text-gray-600">{t.desc}</span>
            </button>
          ))}
        </div>
      )}

      {step === 1 && tpl && (
        <div data-testid="studio-wizard-four" className="space-y-2">
          <p className="text-xs text-gray-600">已选模板：{tpl.name}——下一步做什么：填下面四要素（向导四栏），其余字段默认可见可改。</p>
          {([
            ['goal', '做什么'],
            ['tools', '能用什么'],
            ['owner', '谁负责'],
            ['done', '怎么算完成'],
          ] as const).map(([k, label]) => (
            <label key={k} className="block text-xs text-gray-700">
              {label}
              <input
                data-testid={`studio-wizard-four-${k}`}
                value={four[k]}
                onChange={(e) => setFour({ ...four, [k]: e.target.value })}
                className="mt-0.5 w-full rounded border border-gray-300 px-2 py-1.5"
              />
            </label>
          ))}
          {/* 其余字段：默认值可见且可改（⛔ 藏在高级里） */}
          <fieldset className="rounded border border-gray-200 p-2">
            <legend className="px-1 text-[11px] text-gray-500">其余字段（默认可见、可改；提交时映射为在册六要素＋锚定项）</legend>
            {(['role', 'knowledge', 'device', 'compute', 'protocol', 'permission_ttl'] as const).map((k) => (
              <label key={k} className="mt-1 block text-[11px] text-gray-600">
                {k}
                <input
                  data-testid={`studio-wizard-default-${k}`}
                  value={field(k)}
                  onChange={(e) => setOverrides({ ...overrides, [k]: e.target.value })}
                  className="mt-0.5 w-full rounded border border-gray-300 px-2 py-1"
                />
              </label>
            ))}
          </fieldset>
          <div className="flex gap-2">
            <button data-testid="studio-wizard-back" onClick={() => setStep(0)} className="rounded border border-gray-400 px-3 py-1 text-xs text-gray-700">上一步</button>
            <button data-testid="studio-wizard-to-run" onClick={() => setStep(2)} className="rounded bg-emerald-700 px-3 py-1 text-xs text-white">下一步：沙盒试跑</button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div data-testid="studio-wizard-run" className="space-y-2">
          <button data-testid="studio-wizard-run-btn" onClick={runSim} className="rounded bg-gray-800 px-3 py-1.5 text-xs text-white">
            跑一次（向导内模拟）
          </button>
          {/* 必写两句（UXWRITE-010 §三／UXWRITE-004 §三，逐字） */}
          <p data-testid="studio-wizard-not-effective" className="rounded border border-amber-300 bg-amber-50 p-2 text-xs font-semibold text-amber-800">
            沙盒跑通 ≠ 已生效
          </p>
          {runState === 'fail' && (
            <p data-testid="studio-wizard-fail" className="text-xs text-red-700">{failText}</p>
          )}
          {runState === 'pass' && (
            <div data-testid="studio-wizard-pass" className="space-y-1 text-xs text-gray-700">
              <p className="font-semibold text-emerald-700">✓ 本次试跑通过（创建完成的预演）。</p>
              <p data-testid="studio-wizard-next">下一步指引：由负责人「{four.owner}」完成人类签署与缔约签批，签批通过后才算创建生效。</p>
            </div>
          )}
          <p data-testid="studio-wizard-sim-note" className="text-[11px] text-gray-500">
            本次为向导内模拟，未调沙盒面
          </p>
          <button data-testid="studio-wizard-back2" onClick={() => setStep(1)} className="rounded border border-gray-400 px-3 py-1 text-xs text-gray-700">返回修改</button>
        </div>
      )}
    </section>
  )
}
