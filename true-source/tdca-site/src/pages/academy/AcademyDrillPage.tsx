// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI253-UXWRITE-B4KICK-005 B-4 商学院教学演练（最小上站）
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI253-UXWRITE-B4KICK-005（三场景·驳回两字段结构化·
//   记录一律不保存·话术「商学院教学演练 · 供学员练习」·章目录驱动跳转·素材隔离）
// 题面权属: 三题题面照令 §二之一 审定版逐字落页（⛔ 自拟⛔ 改写）；素材一律中性自撰，⛔ 搬教材正文
// 零留存: 全部状态只存 React 内存——⛔ localStorage ⛔ 接口 ⛔ 站侧库；关闭即失
// =============================================================================
import { useRef, useState } from 'react'
import { Link } from 'react-router'
import { PageShell } from '@/components/PageShell'

/** 必带话术（照 006 两分口径：B-4 学员教学专用，⛔ 用 B-3 之「演示 · 不涉…」） */
const TALK = '商学院教学演练 · 供学员练习'

/** 四要素（授权件四要件）封闭枚举（令 §二之一：条号一律取此四码，⛔ 自由文本） */
const ELEMENTS = [
  { code: 'E1', name: '主体明确', desc: '谁与谁，列得出姓名与联系方式' },
  { code: 'E2', name: '行为可执行', desc: '做什么、做多久，照着能办' },
  { code: 'E3', name: '对价可见', desc: '给多少或怎么算，核得出来' },
  { code: 'E4', name: '责任可追', desc: '违约怎么办，追得有依据' },
] as const

/** 场景 1／3 共用的审定情形（照令 §二之一 逐字） */
const SITUATION =
  '甲（已列姓名与联系方式）将一件素材交付乙（已列姓名与联系方式），约定乙可使用三个月，使用费每月 100 元，但未约定违约如何处理。'

/** 章目录（卷四·案例与实训 + 运行卷对应章，章名照 /academy/outline 公开目录，⛔ 搬正文）——目录驱跳转 */
const CHAPTERS = [
  { no: 29, title: '教学模拟器实训：亲手走一遍制度', scenes: [1] },
  { no: 31, title: '注册、权属与配置权市场：东西是谁的、谁许你用', scenes: [2] },
  { no: 32, title: '结算、计税与风险：算得清，才敢做大', scenes: [3] },
] as const

interface Attempt {
  scene: 1 | 2 | 3
  ok: boolean
  note: string
}

const SCENE_META = {
  1: { learned: '识别一份约定缺哪个要素：主体、行为、对价齐了，违约没约定就是 E4 责任不可追。' },
  2: { learned: '照示范填四要素（授权件四要件）：每一栏都要落到看得见的具体值，「双方另议」等于没填对价。' },
  3: { learned: '驳回是结构化的：不合哪条条号／改成什么样算合；改稿要把条号落成具体条款。' },
} as const

export function AcademyDrillPage() {
  // ── 全部状态只存内存：⛔ localStorage ⛔ 接口 ⛔ 站侧库（关闭即失）──
  const [s1Pick, setS1Pick] = useState('')
  const [s1Done, setS1Done] = useState<null | boolean>(null)
  const [s2, setS2] = useState({ e1: '', e2: '', e3: '双方另议', e4: '' })
  const [s2Err, setS2Err] = useState<Record<string, string>>({})
  const [s2Pass, setS2Pass] = useState(false)
  const [s3Draft, setS3Draft] = useState('')
  const [s3Msg, setS3Msg] = useState('')
  const [s3Pass, setS3Pass] = useState(false)
  const [attempts, setAttempts] = useState<Attempt[]>([])
  const sceneRefs = { 1: useRef<HTMLElement>(null), 2: useRef<HTMLElement>(null), 3: useRef<HTMLElement>(null) }

  const log = (a: Attempt) => setAttempts((prev) => [...prev, a])
  const jump = (scene: number) => {
    const el = sceneRefs[scene as 1 | 2 | 3].current
    // jsdom 等环境无 scrollIntoView：存在才调（纯渐进增强，不影响状态）
    if (el && typeof el.scrollIntoView === 'function') el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const allPass = s1Done === true && s2Pass && s3Pass
  const fails = attempts.filter((a) => !a.ok)

  return (
    <PageShell
      title="教学演练"
      dataSource="纯前端内存态（零接口调用·零落库）"
      permission="公开"
      description="商学院教材配套教学演练：三场景走完出演练小结；全部记录只留本页内存，关闭即失。"
    >
      <div data-testid="academy-drill" className="space-y-6">
        <div className="mb-4 text-sm">
          <Link to="/academy" className="text-blue-700 underline hover:text-blue-900">
            ← 返回知识学院
          </Link>
        </div>

        {/* 必带话术横幅（照 006 两分口径） */}
        <p
          data-testid="drill-talk"
          className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-800"
        >
          {TALK}　·　题面为教学用中性自撰素材，与真实件无关
        </p>

        {/* 零留存与学籍口径（照 005／007：一律不保存；结业凭证线下发放） */}
        <p data-testid="drill-nosave" className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-800">
          本演练不保存任何记录：关闭即失——不落浏览器本地、不落站侧库、不对外可见；本演练不建学籍，结业凭证由组织方线下发放，不在屏内发放。
        </p>

        {/* 章目录（照 006 判据①：内容与教材章对应·章目录驱动跳转） */}
        <nav data-testid="drill-chapters" className="rounded-lg border border-gray-200 p-4">
          <h3 className="mb-2 text-sm font-semibold text-gray-700">章目录（点击跳对应场景）</h3>
          <ul className="space-y-1">
            {CHAPTERS.map((c) => (
              <li key={c.no}>
                <button
                  type="button"
                  data-testid={`drill-chapter-${c.no}`}
                  onClick={() => jump(c.scenes[0])}
                  className="text-left text-sm text-blue-700 underline hover:text-blue-900"
                >
                  第 {c.no} 章　{c.title}
                </button>
              </li>
            ))}
          </ul>
        </nav>

        {/* ── 场景 1：条款识别（照令 §二之一 审定题面·单选可判对错） ── */}
        <section ref={sceneRefs[1]} data-testid="drill-s1" className="rounded-xl border border-gray-200 p-4">
          <h3 className="mb-1 text-sm font-semibold text-gray-800">
            场景 1 · 条款识别　<span className="text-xs font-normal text-gray-500">对应第 29 章</span>
          </h3>
          <p className="mb-3 text-sm text-gray-700">
            情形：{SITUATION}　问：最缺哪一要素？
          </p>
          <div className="mb-3 grid gap-2 sm:grid-cols-2">
            {ELEMENTS.map((el) => (
              <label key={el.code} className="flex items-start gap-2 rounded border border-gray-200 p-2 text-sm">
                <input
                  type="radio"
                  name="drill-s1"
                  data-testid={`drill-s1-opt-${el.code.toLowerCase()}`}
                  checked={s1Pick === el.code}
                  onChange={() => setS1Pick(el.code)}
                />
                <span>
                  <strong>{el.code}</strong> {el.name}——{el.desc}
                </span>
              </label>
            ))}
          </div>
          <button
            type="button"
            data-testid="drill-s1-submit"
            disabled={!s1Pick}
            onClick={() => {
              const ok = s1Pick === 'E4'
              setS1Done(ok)
              log({ scene: 1, ok, note: ok ? '一次判对' : `误选 ${s1Pick}` })
            }}
            className="rounded bg-blue-700 px-3 py-1.5 text-sm text-white disabled:opacity-40"
          >
            判定
          </button>
          {s1Done !== null && (
            <p data-testid="drill-s1-feedback" className={`mt-2 text-sm ${s1Done ? 'text-green-700' : 'text-red-600'}`}>
              {s1Done
                ? '判对了：E4 责任可追——主体、行为、对价都已写明，唯独没约定违约怎么办，责任无从追起。'
                : `判错了：题面里甲、乙、用途、期限、费用都齐了，缺的是违约怎么办。正解 E4 责任可追。`}
            </p>
          )}
        </section>

        {/* ── 场景 2：要素填写（照 B-1 示范件练四要素·内置错项示例·错项给具体改法） ── */}
        <section ref={sceneRefs[2]} data-testid="drill-s2" className="rounded-xl border border-gray-200 p-4">
          <h3 className="mb-1 text-sm font-semibold text-gray-800">
            场景 2 · 要素填写　<span className="text-xs font-normal text-gray-500">对应第 31 章</span>
          </h3>
          <p className="mb-3 text-sm text-gray-700">
            照示范件的样子，把下面这份约定的四要素（授权件四要件）逐栏填齐（对价栏已预置一个常见错法，先看它错在哪）：
          </p>
          <p className="mb-3 rounded bg-muted px-3 py-2 text-sm text-gray-700">甲将一件素材交付乙使用三个月，使用费每月 100 元。</p>
          <div className="mb-3 grid gap-2">
            {ELEMENTS.map((el) => (
              <label key={el.code} className="block text-sm">
                <span className="mb-0.5 block text-xs text-gray-500">
                  {el.code} {el.name}
                </span>
                <input
                  data-testid={`drill-s2-${el.code.toLowerCase()}`}
                  value={s2[el.code.toLowerCase() as 'e1' | 'e2' | 'e3' | 'e4']}
                  onChange={(e) => setS2({ ...s2, [el.code.toLowerCase()]: e.target.value })}
                  className="w-full max-w-md rounded border border-gray-300 px-3 py-1.5"
                  placeholder={el.code === 'E3' ? '错项示例：双方另议' : `填${el.name}`}
                />
              </label>
            ))}
          </div>
          <button
            type="button"
            data-testid="drill-s2-submit"
            onClick={() => {
              const errs: Record<string, string> = {}
              if (!s2.e1.trim()) errs.e1 = '主体栏是空的：须列得出姓名与联系方式'
              if (!s2.e2.trim()) errs.e2 = '行为栏是空的：须写明做什么、做多久'
              if (!s2.e3.trim() || s2.e3.trim() === '双方另议') errs.e3 = '须给可核算之数或计价方式'
              if (!s2.e4.trim()) errs.e4 = '责任栏是空的：须约定违约怎么办'
              setS2Err(errs)
              const ok = Object.keys(errs).length === 0
              setS2Pass(ok)
              if (!ok) log({ scene: 2, ok, note: `未过栏：${Object.keys(errs).join('/').toUpperCase()}` })
            }}
            className="rounded bg-blue-700 px-3 py-1.5 text-sm text-white"
          >
            交卷
          </button>
          {Object.keys(s2Err).length > 0 && (
            <ul data-testid="drill-s2-feedback" className="mt-2 list-inside list-disc space-y-0.5 text-sm text-red-600">
              {Object.entries(s2Err).map(([k, v]) => (
                <li key={k}>
                  {k.toUpperCase()}：{v}
                </li>
              ))}
            </ul>
          )}
          {s2Pass && (
            <p data-testid="drill-s2-pass" className="mt-2 text-sm text-green-700">
              四要素（授权件四要件）齐了：这份约定现在可以照着执行、照着核了。
            </p>
          )}
        </section>

        {/* ── 场景 3：驳回改稿（驳回两字段结构化·非自由文本·改到合格） ── */}
        <section ref={sceneRefs[3]} data-testid="drill-s3" className="rounded-xl border border-gray-200 p-4">
          <h3 className="mb-1 text-sm font-semibold text-gray-800">
            场景 3 · 驳回改稿　<span className="text-xs font-normal text-gray-500">对应第 32 章</span>
          </h3>
          <p className="mb-3 text-sm text-gray-700">你收到一条驳回，按两字段把它读懂，再把稿件改到合格：</p>
          <div data-testid="drill-s3-rejection" className="mb-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm">
            <p className="mb-1 font-semibold text-red-800">驳回（结构化两字段）</p>
            <ol className="list-inside list-decimal space-y-0.5 text-red-700">
              <li>字段一：不合 E4</li>
              <li>字段二：补一条违约处理即算合</li>
            </ol>
          </div>
          <p className="mb-2 text-sm text-gray-700">待改稿（场景 1 之情形）：{SITUATION}</p>
          <textarea
            data-testid="drill-s3-draft"
            value={s3Draft}
            onChange={(e) => setS3Draft(e.target.value)}
            rows={4}
            placeholder="在此写改后稿：补一条具体的违约处理（例：逾期未付按日万分之五计）"
            className="mb-2 w-full max-w-2xl rounded border border-gray-300 px-3 py-1.5 text-sm"
          />
          <div>
            <button
              type="button"
              data-testid="drill-s3-submit"
              onClick={() => {
                const hasDuty = /违约|逾期/.test(s3Draft)
                const hasRate = /万分之[一二三四五六七八九十百千0-9]+|百分之[一二三四五六七八九十]+|[0-9]+(\.[0-9]+)?%/.test(s3Draft)
                const ok = hasDuty && hasRate
                setS3Pass(ok)
                setS3Msg(
                  ok
                    ? '改稿合格：E4 落成了具体条款，责任可追。'
                    : '还不合格：驳回说的是 E4——改稿里要出现一条具体的违约处理（例：逾期未付按日万分之五计），光有态度不够。',
                )
                log({ scene: 3, ok, note: ok ? '一次改合' : '改稿未落到具体条款' })
              }}
              className="rounded bg-blue-700 px-3 py-1.5 text-sm text-white"
            >
              提交改稿
            </button>
          </div>
          {s3Msg && (
            <p data-testid="drill-s3-feedback" className={`mt-2 text-sm ${s3Pass ? 'text-green-700' : 'text-red-600'}`}>
              {s3Msg}
            </p>
          )}
        </section>

        {/* ── 演练小结（跑完出·可截图；截图属用户端留存向量，本站仍不留存） ── */}
        {allPass && (
          <section data-testid="drill-summary" className="rounded-xl border border-green-300 bg-green-50 p-4">
            <h3 className="mb-2 text-sm font-semibold text-green-900">演练小结（三场景已过·本页可截图带走）</h3>
            <ul className="list-inside list-disc space-y-1 text-sm text-green-900">
              <li>学了什么：{SCENE_META[1].learned}</li>
              <li>学了什么：{SCENE_META[2].learned}</li>
              <li>学了什么：{SCENE_META[3].learned}</li>
              <li data-testid="drill-summary-miss">
                哪步错：
                {fails.length === 0 ? '三场景一次通过，没有错步。' : fails.map((f) => `场景 ${f.scene}（${f.note}）`).join('；') + '。'}
              </li>
              <li>怎么改：{fails.length === 0 ? '保持按条号逐格核对的习惯。' : '按当场提示逐格补齐：缺哪条补哪条，对价给可核算之数，E4 落成具体条款。'}</li>
            </ul>
          </section>
        )}
      </div>
    </PageShell>
  )
}
