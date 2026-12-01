// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: L1SI206-MIGRATE-B3 节点网络面 三处同源唯一数据源
// 约束矩阵: 私域两卡、公域状态栏/可视图、后续转正表共读此件；无真值一律
//   「未设置／待复算／尚无」原句，⛔ 假数、⛔ 假节点、⛔ 内部编号进页面文案
// 取值依据: 条例件头与第 12/15 条（对外公开版 V1.0）；节点身份类字段实查无数据源 → 未设置
// 并轨注记: MIGRATE 批3 自旧树 pages/node-net-data.ts 逐字照拷（数据件零改动）
// =============================================================================

/** 已披露真节点（现仅创世节点一个——照令面与在册现状；⛔ 演示点、⛔ 占位名） */
export interface NodeView {
  name: string
  status: string
  heartbeat: string
  regulationVersion: string
  sink: string
  phase: string
  adaptation: string
}

export const NODES: NodeView[] = [
  {
    name: '创世节点',
    status: '运行中（以站点在架为据）',
    heartbeat: '未实现 · 心跳上报机制未建（照条例第 14 条：未实现即 ⛔ 开放）',
    regulationVersion: 'V1.0',
    sink: '待复算',
    phase: '未设置',
    adaptation: '已适配',
  },
]

/** 可视图空位固定句（⛔ 占位名：其余位置一律此句） */
export const NODE_EMPTY_TEXT = '尚无其他节点接入'

/** 制度适配四态（图例同源） */
export const ADAPT_STATES = ['已适配', '待适配', '冲突·不可启用', '父级直承'] as const

/** 连线两态（图例同源） */
export const LINK_KINDS = ['制度同构', '未适配'] as const

/** 在册条例与契约（真值照条例件头；弃用期在册未列明 → 未设置） */
export const NODE_REGULATION = {
  name: '《业务端节点接入与同构契约条例》',
  version: 'V1.0',
  effect: '已生效 · 生效日 2026-10-17',
  humanSlug: 'TDCA-REG-NODE-ACCESS-001（对外公开版·V1.0）.md',
  machineSlug: 'TDCA-REG-NODE-ACCESS-001-COMPILED（对外公开版·V1.0）.yaml',
  contractVersion: 'V1.0（随条例冻结）',
  contractDeprecation: '未设置（在册未列明）',
  changelog: '暂无',
}

/** 九类接口（照条例第 12 条逐类一行；三类标法照 TEXTFIX-001 实测归类，⛔ 混写「未实现／未开放」）：
 *  open＝已开放（可用）；implemented＝已实现·⛔ 对外开放（照条例第 14 条）；unimplemented＝未实现。
 *  归类依据（2026-12-01 公网实测＋源码直核）：
 *  加入／注册→POST /api/site/join 401；身份交换→POST /api/site/agent-card/handshake 401；
 *  名录／发现→GET /api/site/directory 200（空名录）；计量上报→POST /api/site/meter 401；
 *  额度／配额→POST /api/site/credits 401；令牌／锚定→POST /api/v1/agent-channel/register 400（校验在）；
 *  存证回传／校验→/api/v1/attestation/{meta,dynamic} 401（history／queue 读面匿名公开）；
 *  心跳／状态→无节点心跳端点（仅 WS ping 为前端断线检测，api_v1 注「真实心跳待设备接入」）。 */
export type NineApiStatus = 'open' | 'implemented' | 'unimplemented'
export const NINE_APIS: { name: string; status: NineApiStatus }[] = [
  { name: '加入／注册', status: 'implemented' },
  { name: '身份交换／协议加载', status: 'implemented' },
  { name: '名录／发现', status: 'implemented' },
  { name: '计量上报', status: 'implemented' },
  { name: '额度／配额', status: 'implemented' },
  { name: '令牌／锚定', status: 'implemented' },
  { name: '文档／协议包分发', status: 'open' }, // 唯一可用：条例人读/机读可下载
  { name: '心跳／状态', status: 'unimplemented' },
  { name: '存证回传／校验', status: 'implemented' },
]

/** 卡1「我的节点」本机字段（实查无节点配置/身份/指纹/首启数据源 → 未设置） */
export const MY_NODE = {
  nodeName: '未设置',
  identity: '创世节点',
  rootFingerprint8: '未设置',
  deployForm: '未设置',
  firstStart: '未设置',
  sink: '待复算',
  phase: '未设置',
}

/** 卡底固定句（令面原文） */
export const CARD_FOOTER = '本节点为分层最低层场景；制度不减项、门槛不降低。'
