// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: MERGEALL-001 D组 —「闭环结算」专栏面
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI238-MERGEALL-001 §五（栏名净名·⛔带编号⛔带版本号入栏名；
//           内容六件人读版·⛔机读版⛔旧版⛔内部件；三验：列表可点⛔死链空页／正文可读⛔空正文／
//           题名净名且与公告一致）；件体经对外白名单只读面 /api/public/docs 取得（单一事实源）
// 数据源: 六件净名照 MERGEALL-001 C组在册六件（docs/regulations/ V1.0-FROZEN 之人读版净名上站件）
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================
import { PageShell } from '@/components/PageShell'

/** 六件在册闭环结算制度（净名·题名与公告一致）；正文经公开只读白名单面取得 */
const CLS_DOCS: { name: string; note: string }[] = [
  { name: '闭环结算条例.md', note: '总则·各方权责·结算作业基本规范' },
  { name: '闭环结算管理办法.md', note: '管理办法·组织与职责与执行口径' },
  { name: '闭环结算操作规范.md', note: '操作规范·作业步骤与技术要求' },
  { name: '闭环结算流程.md', note: '流程件·环节顺序与衔接关系' },
  { name: '闭环结算模板集.md', note: '模板集·配套文书格式' },
  { name: '闭环结算材料清单.md', note: '材料清单·应备文件一览' },
]

export function ClosedLoopSettlementPage() {
  return (
    <PageShell
      title="闭环结算"
      dataSource="在册六件人读版（对外白名单只读面 /api/public/docs/regulation/）"
      permission="公开"
      description="闭环结算专栏：六部制度（人读版·已生效）在此一栏查阅，逐件点开即读原文；制度正文以在册件为唯一口径。"
    >
      <ul data-testid="cls-doc-list" className="space-y-2">
        {CLS_DOCS.map((d) => (
          <li
            key={d.name}
            data-testid="cls-doc-row"
            className="rounded-lg border border-gray-200 bg-white px-3 py-2"
          >
            <div className="flex flex-wrap items-center gap-2">
              <a
                data-testid="cls-doc-link"
                className="text-sm font-medium text-blue-700 underline"
                href={`/api/public/docs/regulation/${encodeURIComponent(d.name)}`}
              >
                {d.name.replace(/\.md$/, '')}
              </a>
              <span className="rounded bg-green-100 px-1.5 py-0.5 text-[11px] font-medium text-green-800 border border-green-300">
                生效
              </span>
            </div>
            <p className="mt-1 text-xs text-gray-600">{d.note}</p>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-xs text-gray-500">
        注：六件均为 V1.0-FROZEN 人读版在册件；机器可读版与内部件不在本站公开面。
      </p>
    </PageShell>
  )
}
