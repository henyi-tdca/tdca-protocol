// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI206-MIGRATE-B3 /channel 智能体通道总入口（补做项）
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI206-MIGRATE-B3-001 §一.2——批2 令面漏项补做；
//   内容照在册「智能体通道六步」＋前置登记；/channel 为总入口面，五子通道路由 ⛔ 动
// 在册出处（引用来源）：
//   ① 六步硬序＝《智能体定义条例》第 19 条（人读版，六环节字样照录；
//      原文「⛔ 六步不可跳过、⛔ 不可互替」；该件 V1.0-PENDING-SIGNATURE，本页仅照在册表述呈现）
//   ② 「登记」为六步之外的前置＝同条例第 9 条（登记方为创建；未登记者不判创建、不受
//      制度保护，运行而不登记判幽灵态）
//   ③ 子页入口＝既有 /channel/* 五路极简入口＋登记实页（本页只指不建）
// 并轨注记: MIGRATE 批3 自旧树 pages/channel.tsx 同栈直拷适配——
//   ① 引路三换（PageShell→@/components、⛔ dataNature 新壳无此 prop）；
//   ② 「自助登记」入口旧路 /channel/registry 在新版居「登记与存证」频道首页，
//      登记实页改挂 /channel/register（MIGRATE 批2 并轨）——指路随轨，注记在此；
//   ③ 六步硬序／前置登记/testid 一字未动。
// =============================================================================
import { Link } from 'react-router'
import { PageShell } from '@/components/PageShell'

/** 六步硬序（照在册表述，逐字引自条例第 19 条环节名） */
const SIX_STEPS = [
  { no: '①', name: '加载 TDCA 协议', note: '通道准入之唯一验证对象' },
  { no: '②', name: '持根节点执行令牌', note: '' },
  { no: '③', name: '负空间审查', note: '' },
  { no: '④', name: '沙盒验证', note: '执行行为合 TDCA 机制要求' },
  { no: '⑤', name: '正空间执行事务', note: '' },
  { no: '⑥', name: 'NCA 存证', note: '全程' },
] as const

/** 子页入口（既有路由，本页只指不建） */
const SUB_ENTRIES = [
  { to: '/channel/register', label: '自助登记', note: '智能体自助登记入口（登记前先答分流首问）' },
  { to: '/channel/my', label: '我的通道', note: '「我的通道」四屏流水线（须登录）' },
  { to: '/agents', label: '能力与观测', note: '官方智能体观测橱窗' },
  { to: '/agent-shelf', label: '智能体货架', note: '组二 10 件呈现（呈现≠注册）' },
  { to: '/market', label: '配置权市场', note: '使用权／配置权可流转市场' },
  { to: '/toolshelf', label: '工具货架', note: '官方工具展示面' },
  // 两条旧路子路由站内零入链，纳入清单并照实标注「跳转等同」
  { to: '/channel/agents', label: '能力直达（旧路）', note: '旧路跳转，等同「能力与观测」/agents' },
  { to: '/channel/tools', label: '工具直达（旧路）', note: '旧路跳转，等同「工具货架」/toolshelf' },
] as const

/** 智能体通道总入口（批3 补做项）：前置登记照在册＋六步硬序＋子页入口 */
export function ChannelPortalPage() {
  return (
    <PageShell
      title="智能体通道"
      dataSource="在册《智能体定义条例》第 19 条（六步硬序）＋既有 /channel/* 路由"
      permission="公开"
      description="智能体经站点通道接入的总入口：先登记（前置），再按六步硬序走通；六步不可跳过、不可互替。"
    >
      <div data-testid="channel-portal" className="space-y-6">
        {/* 前置：登记（条例第 9 条口径照录） */}
        <section data-testid="channel-preregister" className="rounded-lg border border-gray-200 p-4">
          <h3 className="mb-1 text-sm font-semibold text-gray-800">前置 · 登记</h3>
          <p className="text-xs text-gray-600">
            登记方为创建：未登记者不判创建、不受制度保护；运行而不登记者判幽灵态。
            登记入口见下方「自助登记」。
          </p>
        </section>

        {/* 六步硬序（照在册表述） */}
        <section data-testid="channel-six-steps">
          <h3 className="mb-2 text-sm font-semibold text-gray-800">六步硬序（照在册，不可跳过、不可互替）</h3>
          <ol className="divide-y divide-gray-100 rounded-lg border border-gray-200">
            {SIX_STEPS.map((s) => (
              <li key={s.no} data-testid={`channel-step-${s.no}`} className="flex items-baseline gap-2 px-4 py-2.5">
                <span className="text-sm font-medium text-blue-700">{s.no}</span>
                <span className="text-sm font-medium text-gray-800">{s.name}</span>
                {s.note && <span className="text-xs text-gray-500">（{s.note}）</span>}
              </li>
            ))}
          </ol>
        </section>

        {/* USAP2-001 P0-3：公开 Quickstart 挂既有 /channel，⛔ 新增公开路由 */}
        <section data-testid="agent-quickstart" className="space-y-3 rounded-lg border border-blue-200 bg-blue-50/40 p-4">
          <div>
            <h3 className="text-sm font-semibold text-gray-800">智能体公开读取 Quickstart</h3>
            <p className="mt-1 text-xs leading-5 text-gray-600">
              面向具备基础 HTTP／JSON 能力的开发者：先发现、再读契约、后调用。服务端调用不依赖 CORS；本说明不扩大接口开放范围。
            </p>
          </div>
          <ol className="list-decimal space-y-1 pl-5 text-xs leading-5 text-gray-700">
            <li>读取 <a className="text-blue-700 underline" href="/.well-known/agent.json">agent.json</a>，确认用途、公开入口与认证边界。</li>
            <li>读取 <a className="text-blue-700 underline" href="/openapi.json">openapi.json</a>，核对方法、参数、请求体、响应 Schema 与错误码。</li>
            <li>先跑匿名 GET；检查 HTTP 状态，再解析 JSON，并查看 <code>data_nature</code>，不得把模拟数据改述为真实数据。</li>
            <li>GET 超时可有限退避重试；401／403／422 不原样重试，429 先降频；POST 不做无条件自动重试。</li>
          </ol>
          <pre className="overflow-x-auto rounded bg-gray-950 p-3 text-xs leading-5 text-gray-100"><code>{`const response = await fetch("https://tdca.com.cn/api/v1/health", {
  headers: { Accept: "application/json" },
  signal: AbortSignal.timeout(15_000),
})
if (!response.ok) throw new Error(\`HTTP \${response.status}\`)
const payload = await response.json()`}</code></pre>
          <p className="text-xs leading-5 text-gray-600">
            公开文档可按 <code>sha256(content 的 UTF-8 字节)</code> 复算。条件卡三栏见 OpenAPI 的 <code>OwnerCardInput</code>；证据索引与代办九端点须登录，匿名 401 不得当作公开调用失败重撞。
          </p>
          <a href="/agent-quickstart.md" className="inline-block text-sm font-medium text-blue-700 underline hover:text-blue-900">
            打开完整 Quickstart：Python／TypeScript、哈希复算、错误处理与公共 POST 合成示例 →
          </a>
        </section>

        {/* 子页入口 */}
        <section data-testid="channel-subentries">
          <h3 className="mb-2 text-sm font-semibold text-gray-800">子页入口</h3>
          <ul className="divide-y divide-gray-100 rounded-lg border border-gray-200">
            {SUB_ENTRIES.map((e) => (
              <li key={e.to + e.label}>
                <Link to={e.to} data-testid={`channel-entry-${e.label}`}
                  className="block px-4 py-3 hover:bg-gray-50">
                  <span className="text-sm font-medium text-blue-700 underline hover:text-blue-900">{e.label}</span>
                  <span className="ml-2 text-xs text-gray-500">{e.note} → {e.to}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </PageShell>
  )
}
