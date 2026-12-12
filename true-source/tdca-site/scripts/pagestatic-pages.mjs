// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-002 | 目标函数: PAGESTATIC-001（L1SI249）＋PAGESTATIC2-001（L1SI249）＋PAGEGROUP3-001（L1SI250）页级真静态化清单
// 约束矩阵: PAGESTATIC-001 §三-4（首次实现页级静态化）；PAGESTATIC2-001 §二（/status 只许入五项）
//   ⛔ 清单以外不入；数据源＝在册匿名机读面＋构建期公网实测（⛔ 私域、⛔ 登录面）；同源不双写
// 令文范围: /formal、/negativespace（PAGESTATIC-001）与 /status（PAGESTATIC2-001）；
//   /acceptance、/market-sim、/node-net（PAGEGROUP3-001，2026-12-12）；其余页 ⛔ 夹带
// =============================================================================

/** 本清单六页之生成清单（路由须与 SITEMAP_ROUTES 内既有头壳一一对应，⛔ 新增公开面） */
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
  // PAGEGROUP3-001（L1SI250，2026-12-12，依 TDCA-HANDOFF-EXEC-L1SI250-PAGEGROUP3-001 §一）：
  // /acceptance＋/market-sim＋/node-net 三页真静态化；数据源皆在册匿名机读面（12-12 公网实测：
  // verdicts 200/674 B/count 2；chains 200/1,797 B/count 3/simulated；条例 slug 200/6,238 B）；
  // /node-net 之 slug 全角括号路径本体须 URL 编码（api 字段存编码后路，⛔ 依赖 dual-channel 表值）；
  // market-sim 之 simulated 性质随文显式标注（硬约束）；⛔ 改内容、⛔ 动其余页。
  {
    route: '/acceptance',
    kind: 'acceptance',
    api: '/api/v1/acceptance/verdicts',
    purposeLine: '本页做什么：交付验收公示面——公开呈现验收结论（对象类型／对象引用／结论／判定时刻），作业与处置留痕在私域面，不在本页。',
  },
  {
    route: '/market-sim',
    kind: 'marketsim',
    api: '/api/v1/market-sim/chains',
    purposeLine: '本页做什么：规范索引与沙盒最小链公示面——只呈现最小链运行记录（要约／逐步结果），全链 SIMULATED 性质随文显式标注，不构成 L2 市场功能。',
  },
  {
    route: '/node-net',
    kind: 'nodenet',
    // slug 原文＝业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）（全角括号为路径本体）
    api: '/api/public/docs/regulation/%E4%B8%9A%E5%8A%A1%E7%AB%AF%E8%8A%82%E7%82%B9%E6%8E%A5%E5%85%A5%E4%B8%8E%E5%90%8C%E6%9E%84%E5%A5%91%E7%BA%A6%E6%9D%A1%E4%BE%8B%EF%BC%88%E6%9C%BA%E8%AF%BB%E7%89%88%C2%B7%E5%AF%B9%E5%A4%96%E5%85%AC%E5%BC%80%E7%89%88%C2%B7V1.0%EF%BC%89',
    purposeLine: '本页做什么：业务端节点接入的公开制度面——呈现《业务端节点接入与同构契约条例》机读版条目标题与要点（三端界分、同构接口与接入规程），节点可视图与状态以站内实时页为准。',
  },
]
