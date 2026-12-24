// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: F0-2 站点地图（页面元数据索引）
// 约束矩阵: FRAMEWORK-001 §四（路由表：界面域/层级/数据源/权限）+ ID92（模拟态）
// 并轨注记: 自旧版 pages.tsx 改造并入（FRONTEND-MERGE 批1）——
//           元数据裁至「本批已迁入之面 ＋ 新版既有之面」；
//           未迁面 ⛔ 不登记（随后续批次渐进扩充）；
//           layer 降为纯数据字段（层级指示器未随迁，不引旧版 @/app/layer-indicator）；
//           MIGRATE 批1（2026-11-09）追加 /search 检索面（8→9）；
//           MIGRATE 批2（L1SI206）追加 /channel/my 与 /channel/register 通道两面（9→11）；
//           MIGRATE 批3（L1SI206）追加严选与节点八面＋/channel 总入口（11→20；权限照 route-parity.md 原栏）；
//           MIGRATE 批4（L1SI206）追加 /lab 与 /demo 演练实验两面（20→22；同栈直拷·场景数8不缩·仅人）
//           MIGRATE 批6（L1SI206）追加 /start 与 /nca-guide 入门指南两面（22→24；start-map.yaml 原字节随批）
//           用组批（L1SI206-USE-GROUP-B1）追加 /use/upload 与 /use/agent「用」组两面（24→26；
//           登录动作面照批3私域面先例入册站点地图，检索索引另按动作页豁免不收录）
// =============================================================================
import { Link } from 'react-router'
import { PageShell } from '@/components/PageShell'
import pageMeta from './page-meta.json'

export interface PageMeta {
  path: string
  title: string
  layer: string
  dataSource: string
  permission: string
  description: string
}

/** 站点地图元数据：本批四面（/overview /about /pages /announcements）＋ 新版既有四面（/ /register /review /docs）；缔约申请页已撤（ACCESS-FIX-001-AMEND-1 交付二：注册已含缔约同意） */
const PAGE_META: PageMeta[] = pageMeta

export const ROUTE_PATHS = PAGE_META.map((m) => m.path)

export function NotFoundPage() {
  return (
    <PageShell
      title="404 · 路由未找到"
      dataSource="—"
      permission="公开"
      description="未知路由 404 兜底。请从导航选择有效页面。"
    />
  )
}

/** 站点地图面：逐面卡片（标题/水印/直达链接），不内嵌页面本体 */
export function PagesIndexPage() {
  return (
    <PageShell
      title="站点地图"
      dataSource="静态元数据（PAGE_META 39 条·MERGEALL-001 D组 +1 闭环结算专栏）"
      permission="公开"
      description="本站各面索引：每面标注数据源与访问权限；未收录面不登记。"
    >
      <div className="grid gap-3 md:grid-cols-2">
        {PAGE_META.map((m) => (
          <Link
            key={m.path}
            to={m.path}
            data-testid={`site-map-${m.path === '/' ? 'home' : m.path.slice(1)}`}
            className="rounded-lg border bg-card p-4 shadow-sm transition-colors hover:bg-muted/50"
          >
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-card-foreground">{m.title}</h3>
              <span className="rounded bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">{m.layer}</span>
            </div>
            <p className="mt-1 text-xs text-muted-foreground">{m.description}</p>
            <div className="mt-2 flex flex-wrap gap-2 text-[10px] text-muted-foreground">
              <span>数据源：{m.dataSource}</span>
              <span>权限：{m.permission}</span>
            </div>
          </Link>
        ))}
      </div>
    </PageShell>
  )
}
