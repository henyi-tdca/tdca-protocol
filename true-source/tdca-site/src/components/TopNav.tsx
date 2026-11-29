// 批 2 骨架：顶部频道横轴（五频道＋右端 我的/管理员）
// 硬约束落实：⛔ 零内部编号（仅通俗名）；管理员入口只做归位、不加门（门槛属制度题，另案）
// 移动修复批（创始人 2026-11-30「移动端需要修」）：小屏折叠为汉堡——
// 口径照 SiteLayout 甲案（md:hidden＋▾/▸ 收展），md 及以上桌面横排原样不动
import { useState } from 'react'
import { Link, useLocation } from 'react-router'

const CHANNELS: { to: string; label: string }[] = [
  { to: '/channel/portal', label: '门户' },
  { to: '/channel/agents', label: '智能体' },
  { to: '/channel/registry', label: '登记与存证' },
  { to: '/channel/market', label: '市场与经济' },
  { to: '/channel/tools', label: '工具与运维' },
]

export function TopNav() {
  const { pathname } = useLocation()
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
          {/* 管理员空间入口（只做归位，⛔ 不加门；门槛另案裁定） */}
          <Link
            to="/ops"
            data-testid="nav-admin"
            className="rounded px-3 py-1 text-muted-foreground hover:bg-muted/60"
          >
            管理员
          </Link>
        </div>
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
            onClick={() => setOpen(!open)}
            className="rounded px-3 py-1 text-xs font-semibold text-muted-foreground hover:bg-muted/60"
          >
            频道 {open ? '▾' : '▸'}
          </button>
        </div>
        {open && (
          <div data-testid="topnav-mobile-panel" className="border-t px-2 py-2">
            {CHANNELS.map((c) => (
              <Link
                key={c.to}
                to={c.to}
                className={`block rounded px-3 py-2 text-sm ${linkCls(c.to)}`}
              >
                {c.label}
              </Link>
            ))}
            <Link
              to="/me"
              className="mt-1 block rounded px-3 py-2 text-sm text-muted-foreground hover:bg-muted/60"
            >
              我的
            </Link>
            <Link
              to="/ops"
              className="block rounded px-3 py-2 text-sm text-muted-foreground hover:bg-muted/60"
            >
              管理员
            </Link>
          </div>
        )}
      </div>
    </nav>
  )
}
