// SITE-001（L1SI226）T-2：客户端 title 同步表（SPA 客户端导航时逐字对齐页面题名）
// /docs 四路值照线上 dist 预渲染实读（scripts/prerender-routes.mjs 之 SUPPLEMENT／PagesIndex PAGE_META 同源）；
// /use 两路值照各页 PageShell title 实读（SITEFIX-001 乙案：补齐客户端导航 title，不动预渲染脚本与 sitemap）。
// ⛔ 不顺带波及任何其他路由。
export const DOCS_ROUTE_TITLES: Record<string, string> = {
  '/docs': '文档库',
  '/docs/papers': '论文族文档',
  '/docs/regulation': '条例族文档',
  // NOTICEFAM-001（L1SI242）：/docs/notice 人读族页（值照预渲染实读同口径）
  '/docs/notice': '说明与通知族文档',
  '/docs/whitepapers': '白皮书族文档',
  // SITEFIX-001（L1SI238）处一乙案：/use 两路标题缺口——无预渲染产物（登录受护面不入 sitemap，
  // 沿 /authorization/panel 先例），直载态 title 停首页壳值；此处补客户端导航 title，值照 PageShell 实读。
  '/use/upload': '交素材（上传一件）',
  '/use/agent': '代办登记（机器人只跑腿）',
  '/delegation': '智能体代办 · 条件判读入口',
}
