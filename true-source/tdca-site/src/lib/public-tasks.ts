// P0-1：公众首屏四类任务单一清单；首页与顶部导航共用，不改路由表。
export const PUBLIC_TASKS = [
  { to: '/rules', label: '读制度', description: '查现行制度、版本与生效状态。' },
  { to: '/use/agent', label: '登记资产', description: '先交素材，再由本人确认登记草稿。' },
  { to: '/channel', label: '接入智能体', description: '查看登记前置与六步接入流程。' },
  { to: '/verify', label: '验证存证', description: '匿名查公开账本、机验徽章与形式化清单。' },
] as const
