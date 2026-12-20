// 合规检查对外公开查询面共享文案（页面组件、构建期静态注入与网关测试三方同源）
// 正式对外面：不适用沙盒六标与沙盒演习句；正式免责句依在册合规检查规范第二十一条原文。

export const CCHK_DISCLAIMER = '本检查不构成法律意见，绿不排除个案违法'

export const CCHK_NOT_VERDICT = '检查不等于裁定：检查器只出报告与风险等级，不替代裁定，检查器无任何裁定权。'

export const CCHK_FORMAL_FACE_NOTE = '本面为正式对外查询面，不适用沙盒六标与沙盒演习声明；公开页与只读接口读取同一份在册公开规则索引文件。'

export const CCHK_RATE_LIMIT_TEXT = '匿名只读访问按客户端网络地址限流：每分钟 60 次（60 秒滑动窗口），超出限额的请求返回 429 状态并附机器可读错误码。'

export const CCHK_AUTH_NOTES = [
  '读：本组查询接口全部开放匿名只读访问（仅支持 GET、HEAD 安全方法），无需登录或令牌，人与机器读取同一事实源。',
  '写：本组接口不开放写入，也不匿名接收在线提交个案检查；非只读方法一律拒绝并返回非成功状态（401 或 405）及机器可读错误码，按失败即关闭处理。',
  '签：签名须由签署人本人一次性签署并留痕；本公开查询面不代签、不重放、不代收签名材料。',
]

export const CCHK_SEMANTICS = [
  {
    key: 'hit',
    title: '命中规则：拒绝并给出完整依据',
    detail: '命中规则时拒绝放行，并同时给出规则号、依据条文、失败级与下一步处置建议，做到信号完备。',
    next_step: '按返回的规则号查询对应条文与法源，依失败级处置并补齐要件。',
  },
  {
    key: 'miss',
    title: '不命中规则：放行且记录',
    detail: '未命中规则时不拦截放行，同时保留检查记录，不做无记录的静默放行。',
    next_step: '在检查报告中核对本次通过项与覆盖范围记录。',
  },
  {
    key: 'version_mismatch',
    title: '规则版本不符：拒绝或给出明确版本信号',
    detail: '规则版本与要求不符时拒绝判定或发出明确版本信号，不使用错误版本作出通过判定。',
    next_step: '核对规则包版本号与规则包摘要值，确认版本一致后再判断。',
  },
  {
    key: 'missing_input',
    title: '检查输入缺字段：返回 4xx 与下一步指引',
    detail: '检查所需字段缺失时返回 4xx 客户端错误状态，响应体携带机器可读错误码 code 与人话处置建议 next_step，不以成功状态加空结果敷衍。',
    next_step: '按 next_step 提示补齐缺失字段后重新提交。',
  },
  {
    key: 'engine_unavailable',
    title: '引擎或规则源不可用：返回 503 且不放行',
    detail: '检查引擎或规则数据源不可用时返回 503 服务不可用，并按失败即关闭原则停止放行，绝不降级放行。',
    next_step: '稍后重试；若持续不可用，暂停依赖本结果的放行流程。',
  },
  {
    key: 'repeat_consistency',
    title: '同输入重复调用：幂等得到同结果',
    detail: '同一输入在相同规则版本下重复调用得到一致结论；本组只读接口对相同请求返回字节一致的响应。',
    next_step: '可比对两次请求的响应字节或摘要值验证一致性。',
  },
  {
    key: 'human_machine_same_source',
    title: '页面与接口同源：同一事实源同一结论',
    detail: '人读公开页与机器可读接口读取同一在册公开规则索引文件与同一口径说明，二者结论一致。',
    next_step: '可对照公开页展示字段与接口返回字段逐项核验。',
  },
  {
    key: 'report_basis',
    title: '检查报告：正式免责句齐、依据可回指、时点明确',
    detail: '对外检查报告附正式免责句并声明检查不等于裁定；每条结论可回指规则号与法源条文；报告时点 as_of 由服务器接口层或存证记录给出；正式对外面不使用沙盒六标。',
    next_step: '凭报告中的规则号查询条文与依据，并按哈希三步法复核报告完整性。',
  },
]

export const CCHK_STATES = [
  { value: 'green', label: '绿', meaning: '要件齐备、判定通过（仍不排除个案违法，且不构成法律意见）。' },
  { value: 'yellow', label: '黄', meaning: '要件存疑，须经裁定后方可放行，且放行必须留痕。' },
  { value: 'red', label: '红', meaning: '红线命中，触发熔断禁止放行。' },
  { value: 'uncovered', label: '未覆盖', meaning: '本次检查未覆盖该项；外部依赖不可用或超出覆盖范围时如实标注，不冒充通过。' },
  { value: 'not_applicable', label: '不适用', meaning: '该规则对当前检查对象不适用，不计入覆盖环统计。' },
]

export const CCHK_ON_FAIL = [
  { value: 'green', label: '失败级 green', meaning: '失败处置级为绿：本包公开 14 条规则均未采用此档。' },
  { value: 'yellow', label: '失败级 yellow', meaning: '失败处置级为黄：规则未通过时判为存疑，须经裁定后方可放行且放行留痕。' },
  { value: 'red', label: '失败级 red', meaning: '失败处置级为红：规则未通过时触发红线熔断，禁止放行且无豁免。' },
  { value: 'observe', label: '失败级 observe', meaning: '失败处置级为观察级：仅作记录不进入放行闸口；本包公开 14 条规则均未采用此档。' },
]

export const CCHK_VERIFY_NOTES = [
  '规则核验分级为 unverified（未核验）的规则一律拒载，不进入检查与放行。',
  '核验级别为 mirror（镜像核验）的规则，失败级最高只能为 yellow（黄），不得硬化为红色阻断。',
  '未到生效日期的规则可读、可列、可报，记入未生效条文观测项，不出红也不出绿。',
  '依赖外部接口的检查点在外部接口不可用时必须报未覆盖（uncovered），不得报通过（green）。',
  '黄区放行不是豁免：须一次裁定并留痕四要素（裁定人、时点、理由、证据摘要哈希）；红区无豁免。',
  '规则包目录版本超规定时限（SLA）未更新时，拒出检查报告，只出具规则陈旧告警。',
]

export const CCHK_AS_OF_NOTE = '报告时点（as_of）由服务器接口层或存证记录给出；离线求值内核不读系统时钟，以保证同案同包两次计算哈希一致。'

export const CCHK_TRACEABILITY_NOTE = '报告 results 数组每条记录的 rule 值即规则号，可代入 /api/public/cchk/rules/{rule_id} 查询对应题名、法源、条文、版本、核验档与失败级，并经 source_doc_url 与 doc_sha256 回指公开规则索引原文及校验完整性；报告中的 rule_pack_version 与 evidence_digest 对应接口返回的 rule_pack_version 与 digest。'

export const CCHK_HASH_STEPS = [
  '第一步：取待核报告对象，移除其中的 report_sha256 字段（其余字段名与字段值保持原样，不做删改）。',
  '第二步：对该副本作 JSON 序列化，参数固定为 ensure_ascii=False、sort_keys=True、separators=(",", ":")（对象键按字典序排列、非 ASCII 字符不转义、无多余空白），并将结果按 UTF-8 编码为字节序列。',
  '第三步：对所得字节序列计算 SHA-256 摘要并取小写十六进制字符串，与报告中的 report_sha256 逐字符比对，一致即通过完整性复算。',
]

export const CCHK_RINGS = [
  '授权配置', '结算计税', '注册缔约', '发现', '相遇', '握手', '签约',
  '交付', '验收', '履约准备', '履约', '结算分配', '信用及遗产管理', '争议裁决',
]
