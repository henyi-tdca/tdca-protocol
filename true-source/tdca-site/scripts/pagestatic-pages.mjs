// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-002 | 目标函数: PAGESTATIC-001（L1SI249）＋PAGESTATIC2-001（L1SI249）页级真静态化清单
// 约束矩阵: PAGESTATIC-001 §三-4（首次实现页级静态化）；PAGESTATIC2-001 §二（/status 只许入五项）
//   ⛔ 清单以外不入；数据源＝在册匿名机读面＋构建期公网实测（⛔ 私域、⛔ 登录面）；同源不双写
// 令文范围: /formal、/negativespace（PAGESTATIC-001）与 /status（PAGESTATIC2-001）；其余页 ⛔ 夹带
// =============================================================================

/** 本清单三页之生成清单（路由须与 SITEMAP_ROUTES 内既有头壳一一对应，⛔ 新增公开面） */
export const PAGESTATIC_PAGES = [
  {
    route: '/negativespace',
    kind: 'negspace',
    api: '/api/v1/three-state/negative-space',
    // 用途句（一句说明本页是做什么的；照接口信封 purpose 口径，令件判据②）
    purposeLine: '本页做什么：公开呈现 TDCA 负空间清单（五类 × 三操作符逐格到款），只讲原则与类别，不列具体禁项词面。',
  },
  {
    route: '/formal',
    kind: 'formal',
    api: '/api/v1/formal/conclusion/catalog',
    purposeLine: '本页做什么：形式化与实验线「结论面」的公开清单——只收结论文字，不转公式、不引数值、不带内部编号；数据性质随文显式标注，不构成对外发布。',
  },
  // PAGESTATIC2-001（L1SI249，2026-12-12）：/status 公开健康面（只许入五项：health status/deps、
  // 证书到期日与余期、公开端口面 80/443/8080、最近一次静态化（快照）时点、一句用途句；
  // ⛔ 运维异常/告警明细/日志行/内部编号/主机名/路径/容器名/私域读数——内容边界写死）
  {
    route: '/status',
    kind: 'status',
    api: '/api/v1/health',
    purposeLine: '本页做什么：公开健康面——只呈现对外可见的运行健康项（服务状态、依赖、证书余期与公开端口面），不含任何运维明细与内部编号。',
  },
]
