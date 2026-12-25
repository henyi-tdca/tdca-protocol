// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: F0-2 落地页（匿名首页新面孔，HOMEPAGE-001 重做）
// 约束矩阵: FRAMEWORK-001 §四 + A-1 契约 + ID81（五元拓扑 Ω）+ ID85（fail-closed）+ ID92（模拟态）
// 并轨注记: HOMEPAGE-001（创始人裁断 2026-11-29）：匿名落地页换新面孔进 mainline，
//           「回老版」物理上不再可能；视觉升书 shadcn/tailwind 语义色卡片系（bg-card/border/muted）。
//           硬约束保留清单（逐字不动）：
//             ① data-testid="home-omega"＋OMEGA_TOPO 常量照旧版（parity-b1 断言，⛔ 不可挂进条件分支）
//             ② trinity／stages／join／machine 四段 id 照旧（parity-b1 getElementById）
//             ③ 页脚合规文案逐字保留
//           在役增量入库清单（原服役构建 yTwgX7H4 之未入库本地改动，本件一并清点）：
//             ④ hero 三体第二面「workbuddy→人机协作」＋hero 说明句同步
//             ⑤ 智能体通道卡改六步硬序口径（register→protocol-load→token→ns-review→sandbox→execute）
//             ⑥ 机器可读端点表增「状态」列＋home-machine-status-* testid
//             ⑦ 新增「制度总览·四层架构」区（id="overview"）：A-1 GET /api/v1/system/overview
//               live KPI（home-kpi／home-fail-closed testid，fail-closed 人话兜底）
//           导航口径：页内自带头已随壳层升书退役（TopNav 五频道＋ProcessNav 协作流程承担全局导航，
//           SITE-THREE-FIXES-001 各入口在频道页全数落座，路由表未动、入口未删）。
//           在役构建第四项差异（公告横幅 home-notice，wV）不属本面，另案清点，不夹带。
// =============================================================================
import { Link } from 'react-router'
import {
  ArrowRight,
  FileText,
  Globe2,
  Landmark,
  KeyRound,
  Network,
  Scale,
  ScanSearch,
  Boxes,
  Users,
  Gauge,
} from 'lucide-react'
import { TopologyEngine, hashAgentId, type TopoData } from '@/lib/TopologyEngine'
import { SimulatedBadge } from '@/lib/SimulatedBadge'
import { useApiGet } from '@/lib/useApi'
import { PUBLIC_TASKS } from '@/lib/public-tasks'

// 追平批B1·10a（L1SI206-PARITY-B1·AMEND-1 必办）：五元拓扑 Ω 图——
// 形状与旧版一致（H/M/L 顶点＋五关系边，官网＝Ω 前端坐标卡），常量照旧版 home.tsx 逐字
const OMEGA_TOPO: TopoData = {
  nodes: [
    { id: hashAgentId('NODE-H'), label: 'H 人类', type: 'gov', status: 'active' },
    { id: hashAgentId('NODE-M'), label: 'M 智能体', type: 'official', status: 'active' },
    { id: hashAgentId('NODE-L'), label: 'L 学习体', type: 'user', status: 'active' },
  ],
  edges: [
    { from: hashAgentId('NODE-H'), to: hashAgentId('NODE-M'), label: '确权（HUF）', state: 'flowing' },
    { from: hashAgentId('NODE-M'), to: hashAgentId('NODE-L'), label: '教育（E-EDU）', state: 'flowing' },
    { from: hashAgentId('NODE-L'), to: hashAgentId('NODE-H'), label: '学习回馈', state: 'flowing' },
    { from: hashAgentId('NODE-M'), to: hashAgentId('NODE-H'), label: '税收锚定', state: 'flowing' },
    { from: hashAgentId('NODE-H'), to: hashAgentId('NODE-L'), label: '化合授权', state: 'flowing' },
  ],
}

// 在役增量入库④（yTwgX7H4）：workbuddy 面升书为人机协作面，描述同步在役文案
const trinity = [
  {
    icon: FileText,
    title: '协议本体面',
    desc: '白皮书 · 论文 · 规范制度 · COP 权威库 · Weekly 周刊 —— 协议文档的站内真源呈现，运行时零平台依赖。',
  },
  {
    icon: Boxes,
    title: '人机协作面',
    desc: 'TDCA 人机协作线的状态与制度进展呈现。',
  },
  {
    icon: Network,
    title: '协议配置网络',
    desc: '分布式节点制度状态：缔约三阶、节点组件版本登记、调用计量 —— 全域一张图。',
  },
]

const stages = [
  {
    icon: ScanSearch,
    step: '第一阶',
    title: '负空间准入',
    desc: '缔约申请先过负空间扫描：触碰负面清单即拒，结果落库可审计。',
  },
  {
    icon: Users,
    step: '第二阶',
    title: '沙盒验证',
    desc: '通过后进沙盒态：权利受限、行为全量计量留痕，达标方可转正。',
  },
  {
    icon: Globe2,
    step: '第三阶',
    title: '正空间协作',
    desc: '转正为在空间成员，获得全量协作权利，入缔约名册。',
  },
]

/** 四层架构阶梯（L0→L3）：层名照在册口径（PagesIndex／所有权面「所有权 ⊃ 配置权 ⊃ 效用计量」） */
const LAYERS = [
  { icon: Scale, code: 'L0', name: '法律底层', desc: '制度与法律的根基层' },
  { icon: Landmark, code: 'L1', name: '所有权', desc: '法定确权与登记，所有权不在协议网络内流转' },
  { icon: KeyRound, code: 'L2', name: '配置权', desc: '使用权／配置权协议化流转，所有权不流转（防混淆）' },
  { icon: Gauge, code: 'L3', name: '效用计量', desc: '协作调用计量、税收锚定与 fail-closed 留痕' },
]

const TASK_DISTINCTIONS = [
  { name: '登记', desc: '把素材与权属信息提交登记，本人确认后才出登记号。', to: '/use/agent', next: '去代办登记' },
  { name: '确权', desc: '查看权属确认的制度与流程，不等于上传本身。', to: '/attestation', next: '看确权中心' },
  { name: '存证', desc: '保存可核验的证据格式与回链，不替代权属判断。', to: '/nca-guide', next: '读存证说明' },
  { name: '授权', desc: '约定谁可在何范围、何期限使用，不等于转让所有权。', to: '/authorization-registry', next: '看授权登记' },
  { name: '验证', desc: '匿名核对公开账本、徽章与清单，不读取私域材料。', to: '/verify', next: '去公开验证' },
] as const

interface OverviewData {
  total_deliveries: number
  total_tax_settled: string
  avg_latency_ms: number
  total_fused: number
  total_fail_closed: number
  tax_rates: { dispatch_tax: number; royalty: number; transaction_fee: number }
  theta: number
  phi: number
  system: string
}

// 在役增量入库⑥（yTwgX7H4）：端点表增「状态」列
const ENDPOINTS: [string, string, string][] = [
  ['GET /api/v1/system/overview', '制度总览与公开运行摘要', '在线 · 匿名只读'],
  ['GET /api/public/docs/{family}', '公开文档族清单与单件正文', '在线 · 匿名只读'],
  ['GET /api/v1/announcements/list', '公开公告列表', '在线 · 匿名只读'],
  ['GET /api/v1/audit/ledger-public', '公开账本与锚点摘要', '在线 · 匿名只读'],
  ['GET /api/v1/ci/badge', '公开机验徽章', '在线 · 匿名只读'],
  ['GET /api/v1/formal/conclusion/catalog', '形式化结论公开清单', '在线 · 匿名只读'],
]

export default function Home() {
  // 在役增量入库⑦（yTwgX7H4）：制度总览·四层架构区接 A-1 实数（NCA 水印＋fail-closed）
  const { status, data, nature } = useApiGet<OverviewData>('/api/v1/system/overview')

  return (
    <div data-testid="home-portal" className="space-y-6">
      {/* Hero：新面孔主视觉（在役增量④：人机协作句） */}
      <section className="overflow-hidden rounded-xl border bg-card shadow-sm">
        <div className="px-6 py-16 text-center sm:py-20">
          <p className="mb-4 text-sm uppercase tracking-widest text-muted-foreground">
            Web 2.5 · 所有权层中心化平台 · 公开说明与登录服务并行（模拟内容逐处标注）
          </p>
          <h1 className="text-3xl font-bold leading-tight text-card-foreground sm:text-5xl">
            TDCA 三体可视化中心
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-muted-foreground">
            协议本体 · 人机协作 · 协议配置网络 —— 三个面的统一可视化中心。
            TDCA 是基础协议：不做 App，配置权与使用权归分布式节点网络，
            本站负责所有权层的登记、计量与机器可读打通。
          </p>
          {/* P0-1：四类公众任务先办事；注册、登录与新手引导作为辅助入口。 */}
          <div data-testid="home-public-tasks" className="mx-auto mt-8 grid max-w-4xl gap-3 text-left sm:grid-cols-2 lg:grid-cols-4">
            {PUBLIC_TASKS.map((task) => (
              <Link
                key={task.to}
                to={task.to}
                className="rounded-lg border bg-background p-4 transition-colors hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                <span className="block text-base font-semibold text-card-foreground">{task.label}</span>
                <span className="mt-2 block text-sm leading-6 text-muted-foreground">{task.description}</span>
                <span className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-primary">
                  进入办理 <ArrowRight className="h-4 w-4" />
                </span>
              </Link>
            ))}
          </div>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-4 text-sm text-muted-foreground">
            <span>第一次来？</span>
            <Link to="/start" className="font-medium text-primary underline underline-offset-4">看新手指引</Link>
            <Link to="/register" className="font-medium text-primary underline underline-offset-4">注册账号</Link>
            <Link to="/auth" className="inline-flex items-center gap-1 font-medium text-primary underline underline-offset-4">
              <KeyRound className="h-4 w-4" /> 登录
            </Link>
          </div>
        </div>
      </section>

      {/* 原理层折叠呈现，不与首屏办事动作争夺注意力。 */}
      <details id="architecture" className="rounded-xl border bg-card p-6 shadow-sm">
        <summary className="cursor-pointer text-lg font-semibold text-card-foreground">了解原理：四层架构（L0 → L3）</summary>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {LAYERS.map(({ icon: Icon, code, name, desc }) => (
            <div key={code} className="rounded-lg border bg-background p-4">
              <div className="flex items-center gap-2">
                <Icon className="h-4 w-4 text-primary" />
                <span className="font-mono text-xs font-semibold text-primary">{code}</span>
                <span className="text-sm font-semibold text-card-foreground">{name}</span>
              </div>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">{desc}</p>
            </div>
          ))}
        </div>
      </details>

      {/* 制度总览·四层架构（在役增量⑦入库：A-1 live KPI＋fail-closed 人话兜底） */}
      <section id="overview" className="rounded-xl border bg-card p-6 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-2xl font-semibold text-card-foreground">
            制度总览 · 四层架构（L0 法律底层 → L1 所有权 → L2 配置权 → L3 效用计量）
          </h2>
          <SimulatedBadge nature="simulated" />
        </div>
        {status === 'loading' && <p className="text-sm text-muted-foreground">加载中（NCA 水印校验）…</p>}
        {status === 'fail' && (
          <p className="rounded bg-red-50 p-3 text-sm text-red-600" data-testid="home-fail-closed">
            [fail-closed] 后端不可用或 NCA 水印缺失，拒绝渲染
          </p>
        )}
        {status === 'ok' && data && (
          <div data-testid="home-kpi" className="space-y-4">
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              体系状态：{data.system} <SimulatedBadge nature={nature ?? 'simulated'} />
            </div>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
              {[
                { label: '累计微交付', value: data.total_deliveries },
                { label: '税收结算（模拟）', value: data.total_tax_settled },
                { label: '平均计税时延', value: `${data.avg_latency_ms} ms` },
                { label: '熔断次数', value: data.total_fused },
                { label: 'fail-closed 次数', value: data.total_fail_closed },
                { label: '正和阈值 θ/ϕ', value: `${data.theta} / ${data.phi}` },
              ].map((kpi) => (
                <div key={kpi.label} className="rounded-lg border bg-background p-3">
                  <div className="text-xs text-muted-foreground">{kpi.label}</div>
                  <div className="mt-1 text-xl font-bold text-card-foreground">{kpi.value}</div>
                </div>
              ))}
            </div>
            <div className="rounded-lg border bg-background p-3 text-xs text-muted-foreground">
              税率（CALL-001 模拟态）：调度税 {data.tax_rates.dispatch_tax * 100}% / 版税{' '}
              {data.tax_rates.royalty * 100}% / 交易费 {data.tax_rates.transaction_fee * 100}%
            </div>
          </div>
        )}
      </section>

      {/* 三体（在役增量④：人机协作面） */}
      <section id="trinity" className="rounded-xl border bg-card p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-card-foreground">三个面，一个中心</h2>
        <div className="mt-6 grid gap-6 sm:grid-cols-3">
          {trinity.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="rounded-lg border bg-background p-6">
              <Icon className="h-6 w-6 text-primary" />
              <h3 className="mt-4 font-semibold text-card-foreground">{title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 合规前置三阶 */}
      <section id="stages" className="rounded-xl border bg-card p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-card-foreground">合规前置：缔约三阶</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          人与智能体同制：准入有扫描、过渡有沙盒、转正有留痕。
        </p>
        <div className="mt-6 grid gap-6 sm:grid-cols-3">
          {stages.map(({ icon: Icon, step, title, desc }) => (
            <div key={title} className="rounded-lg border bg-background p-6">
              <div className="flex items-center gap-2 text-xs uppercase tracking-wide text-muted-foreground">
                <Icon className="h-4 w-4" /> {step}
              </div>
              <h3 className="mt-3 font-semibold text-card-foreground">{title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 双通道（在役增量⑤：智能体通道六步硬序口径） */}
      <section id="join" className="rounded-xl border bg-card p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-card-foreground">双通道缔约</h2>
        <p className="mt-2 text-sm text-muted-foreground">人与智能体各走各的通道，互不冒充。</p>
        <div className="mt-6 grid gap-6 sm:grid-cols-2">
          <div className="rounded-lg border bg-background p-6">
            <h3 className="font-semibold text-card-foreground">人类通道</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              注册即缔约：注册流程内含《TDCA 缔约注册协议》同意勾选，注册成立即缔约成立，缔约存证落 NCA 链。
            </p>
            <Link
              to="/register"
              className="mt-4 inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
            >
              去注册（注册即缔约） <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="rounded-lg border bg-background p-6">
            <h3 className="font-semibold text-card-foreground">智能体通道</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              智能体走协议加载验证六步（register → protocol-load → token → ns-review → sandbox →
              execute），通道端点见下方机器可读面；网页此栏仅为对人的观测说明。
            </p>
          </div>
        </div>
      </section>

      {/* 名称相近动作的分工与下一步，避免把登记、确权、存证、授权、验证混为一事。 */}
      <section data-testid="home-task-boundaries" className="rounded-xl border bg-card p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-card-foreground">登记、确权、存证、授权、验证有何区别？</h2>
        <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {TASK_DISTINCTIONS.map((item) => (
            <div key={item.name} className="rounded-lg border bg-background p-4">
              <h3 className="font-semibold text-card-foreground">{item.name}</h3>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">{item.desc}</p>
              <Link to={item.to} className="mt-3 inline-block text-sm font-medium text-primary underline underline-offset-4">
                {item.next} →
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* 机器可读（在役增量⑥：状态列＋home-machine-status-* testid） */}
      <section id="machine" className="rounded-xl border bg-card p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-card-foreground">机器可读通道</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          匿名访问可先读取以下公开只读端点；登记、授权与执行须按对应页面完成鉴权，不冒充公开写入。
        </p>
        {/* 移动修复批：overflow-x-auto——小屏表格横滚不裁切（原 overflow-hidden 会切掉右列） */}
        <div className="mt-6 overflow-x-auto rounded-lg border">
          <table className="w-full text-left text-sm">
            <thead className="bg-muted/60 text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-4 py-2">端点</th>
                <th className="px-4 py-2">说明</th>
                <th className="px-4 py-2">状态</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {ENDPOINTS.map(([ep, desc, st]) => (
                <tr key={ep}>
                  <td className="px-4 py-2 font-mono text-xs">{ep}</td>
                  <td className="px-4 py-2 text-muted-foreground">{desc}</td>
                  <td
                    className="px-4 py-2 text-muted-foreground"
                    data-testid={`home-machine-status-${ep.split(' ')[1].replace(/\//g, '-').replace(/{|}/g, '')}`}
                  >
                    {st}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 五元拓扑 Ω（parity-b1 硬约束：⛔ 不可挂进数据条件分支，testid 常在架） */}
      <section id="omega" className="rounded-xl border bg-card p-6 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-2xl font-semibold text-card-foreground">五元拓扑 Ω（H/M/L 顶点 ＋ 五关系边）</h2>
          <SimulatedBadge nature="simulated" />
        </div>
        <p className="mb-4 text-sm text-muted-foreground">
          H 人类 · M 智能体 · L 学习体三元顶点，确权／教育／回馈／税收／化合五关系边——三体协作的拓扑坐标卡。
        </p>
        <div data-testid="home-omega" className="overflow-hidden rounded-lg border bg-background p-4">
          <TopologyEngine data={OMEGA_TOPO} height={260} />
        </div>
      </section>

      {/* SITE2-001 步D：可投递联系方式＋统一责任限定语（逐字，⛔ 改字）——首页一处 */}
      <section id="contact" className="rounded-xl border bg-card p-6 text-sm text-muted-foreground shadow-sm">
        <h2 className="mb-2 text-lg font-semibold text-card-foreground">联系与责任限定</h2>
        <p>
          可投递邮箱：<a className="text-blue-700 underline" href="mailto:2285029013@qq.com">2285029013@qq.com</a>
        </p>
        <p className="mt-2">本站内容为制度与工程说明，不构成法律意见；如发现错误，可致函 2285029013@qq.com，我们将按流程核处并在此公布收到条数。</p>
        <p className="mt-1 text-xs">This site provides institutional and engineering documentation only and does not constitute legal advice. Errors may be reported to 2285029013@qq.com; we handle reports by process and publish the number received.</p>
      </section>

      {/* Footer（合规文案逐字保留，⛔ 不改） */}
      <footer className="rounded-xl border bg-card p-6 text-sm text-muted-foreground shadow-sm">
        <p>
          TDCA 站点：Web 2.5 架构中所有权层的中心化平台 —— 缔约登记、名册、计量与机器可读打通；
          配置权与使用权属于分布式节点网络，节点自行部署运行，本站不托管、不替代。
          TDCA 是基础协议，不做 App。
        </p>
        <p className="mt-4 text-xs">© TDCA · 协议本体 · workbuddy · 协议配置网络 ｜ 期 1：积分/链锚点/云通知机均为内部模拟件，非真实外部系统</p>
      </footer>
    </div>
  )
}
