// 批 2 骨架：顶部频道横轴（五频道＋右端 我的/管理员）
// 硬约束落实：⛔ 零内部编号（仅通俗名）；管理员入口只做归位、不加门（门槛属制度题，另案）
// 移动修复批（创始人 2026-11-30「移动端需要修」）：小屏折叠为汉堡——
// 口径照 SiteLayout 甲案（md:hidden＋▾/▸ 收展），md 及以上桌面横排原样不动
// NAVFIX-001 §二.2／NAVPATH-001 N-1：主要栏目直出（分组首层全可见，⛔「更多」一键藏尽）——
// 30 个对外公开栏目分五组直出（清单照 PagesIndex.tsx 筛公开者，⛔ 增删栏目＝⛔ 动路由表）
import { useState } from 'react'
import { Link, useLocation } from 'react-router'
import { useAuth } from '@/lib/auth-context'
import { PUBLIC_TASKS } from '@/lib/public-tasks'

const CHANNELS: { to: string; label: string }[] = [
  { to: '/channel/portal', label: '门户' },
  { to: '/channel/agents', label: '智能体' },
  { to: '/channel/registry', label: '登记与存证' },
  { to: '/channel/market', label: '市场与经济' },
  { to: '/channel/tools', label: '工具与运维' },
]

/** 对外公开主要栏目五组（NAVFIX-002 步1 清单：30 条，照 PagesIndex.tsx 筛公开者） */
const GROUPS: { name: string; items: { to: string; label: string }[] }[] = [
  {
    name: '公开任务',
    items: [...PUBLIC_TASKS],
  },
  {
    name: '入门',
    items: [
      { to: '/start', label: '新手指引' },
      { to: '/about', label: '关于' },
      { to: '/overview', label: '制度总览' },
      { to: '/help', label: '帮助' },
    ],
  },
  {
    name: '制度',
    items: [
      { to: '/rules', label: '制度地图' },
      { to: '/closed-loop-settlement', label: '闭环结算' },
      { to: '/docs', label: '文档库' },
      { to: '/nca-guide', label: '存证说明' },
      { to: '/negativespace', label: '负空间' },
      { to: '/academy/outline', label: '教材目录' },
    ],
  },
  {
    name: '动态',
    items: [
      { to: '/announcements', label: '公告栏' },
      { to: '/curation', label: '严选池' },
      { to: '/nodes', label: '节点网络' },
      { to: '/status', label: '系统健康' },
      { to: '/five-orders', label: '五序资产' },
      { to: '/official-assets', label: '官方资产' },
    ],
  },
  {
    name: '办事',
    items: [
      { to: '/register', label: '注册' },
      { to: '/channel', label: '智能体通道' },
      { to: '/channel/register', label: '智能体登记' },
      { to: '/contribute', label: '我要贡献' },
      { to: '/use/upload', label: '交素材' },
      { to: '/start/three-questions', label: '三问向导' },
      { to: '/delegation', label: '智能体代办' },
    ],
  },
  {
    name: '透明',
    items: [
      { to: '/public-face', label: '匿名可见面' },
      { to: '/private', label: '私域边界' },
      { to: '/disclosure', label: '披露登记簿' },
      { to: '/verify', label: '怎么验证' },
      { to: '/lab', label: '演练区' },
      { to: '/demo', label: '演示' },
      { to: '/pages', label: '站点地图' },
      { to: '/search', label: '全站检索' },
      { to: '/review', label: '审查' },
    ],
  },
]

export function TopNav() {
  const { pathname } = useLocation()
  // SITEFIX-001（L1SI238）处二丙案：nav-admin 匿名态隐藏、登录后显（仅呈现门，
  // ⛔ 不动权限模型；/ops 拦截语义 OPS-001 不动，无角色者登录后点入仍被在册拦截照守）
  const { isAuthenticated } = useAuth()
  // 移动修复批：小屏汉堡收展态
  const [open, setOpen] = useState(false)
  const active = (to: string) =>
    to === '/channel/portal'
      ? pathname === '/' || pathname.startsWith('/channel/portal')
      : pathname.startsWith(to)
  const linkCls = (to: string) =>
    `rounded px-3 py-1 text-sm ${
      active(to) ? 'bg-muted font-semibold' : 'text-muted-foreground hover:bg-muted/60'
    }`

  return (
    <nav data-testid="app-nav" className="border-b bg-background">
      {/* 桌面横排（md 及以上恒显，批 2 原样不动） */}
      <div className="hidden items-center justify-between gap-2 px-4 py-2 md:flex">
        <div className="flex items-center gap-1">
          <Link to="/" className="mr-3 text-sm font-bold">
            TDCA
          </Link>
          {CHANNELS.map((c) => (
            <Link key={c.to} to={c.to} className={linkCls(c.to)}>
              {c.label}
            </Link>
          ))}
        </div>
        <div className="flex items-center gap-1 text-sm">
          <Link to="/me" className="rounded px-3 py-1 text-muted-foreground hover:bg-muted/60">
            我的
          </Link>
          {/* 管理员空间入口（只做归位，⛔ 不加门；SITEFIX-001 丙案：匿名隐藏、登录后显） */}
          {isAuthenticated && (
            <Link
              to="/ops"
              data-testid="nav-admin"
              className="rounded px-3 py-1 text-muted-foreground hover:bg-muted/60"
            >
              管理员
            </Link>
          )}
        </div>
      </div>
      {/* 桌面第二行：主要栏目五组直出（NAVFIX-001 §二.2；分组首层全可见，⛔ 折叠藏尽） */}
      <div data-testid="topnav-groups" className="hidden flex-wrap items-start gap-x-4 gap-y-1 border-t px-4 py-1.5 md:flex">
        {GROUPS.map((g) => (
          <div key={g.name} className="flex items-center gap-1" data-testid={g.name === '公开任务' ? 'topnav-public-tasks' : undefined}>
            <span className="text-[10px] font-semibold uppercase tracking-wide text-muted-foreground/70">
              {g.name}
            </span>
            {g.items.map((it) => (
              <Link
                key={it.to}
                to={it.to}
                className="rounded px-1.5 py-0.5 text-[11px] text-muted-foreground hover:bg-muted/60 hover:text-foreground"
              >
                {it.label}
              </Link>
            ))}
          </div>
        ))}
      </div>
      {/* 小屏（md 以下）：标题行＋频道汉堡，展开为竖排全宽——治 390 视口挤压断字 */}
      <div className="md:hidden">
        <div className="flex items-center justify-between px-4 py-2">
          <Link to="/" className="text-sm font-bold">
            TDCA
          </Link>
          <button
            type="button"
            data-testid="topnav-mobile-toggle"
            aria-expanded={open}
            aria-controls="topnav-mobile-panel"
            onClick={() => setOpen(!open)}
            className="min-h-11 rounded px-3 py-1 text-xs font-semibold text-muted-foreground hover:bg-muted/60"
          >
            频道 {open ? '▾' : '▸'}
          </button>
        </div>
        {open && (
          <div id="topnav-mobile-panel" data-testid="topnav-mobile-panel" className="border-t px-2 py-2">
            {CHANNELS.map((c) => (
              <Link
                key={c.to}
                to={c.to}
                className={`block rounded px-3 py-2 text-sm ${linkCls(c.to)}`}
              >
                {c.label}
              </Link>
            ))}
            {/* 小屏主要栏目：分组直出（各组名＋竖排链接，与桌面同清单） */}
            {GROUPS.map((g) => (
              <div key={g.name} className="mt-2 border-t pt-1">
                <div className="px-3 pt-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground/70">
                  {g.name}
                </div>
                {g.items.map((it) => (
                  <Link
                    key={it.to}
                    to={it.to}
                    className="block rounded px-3 py-1.5 text-sm text-muted-foreground hover:bg-muted/60"
                  >
                    {it.label}
                  </Link>
                ))}
              </div>
            ))}
            <Link
              to="/me"
              className="mt-1 block rounded px-3 py-2 text-sm text-muted-foreground hover:bg-muted/60"
            >
              我的
            </Link>
            {isAuthenticated && (
              <Link
                to="/ops"
                className="block rounded px-3 py-2 text-sm text-muted-foreground hover:bg-muted/60"
              >
                管理员
              </Link>
            )}
          </div>
        )}
      </div>
    </nav>
  )
}
