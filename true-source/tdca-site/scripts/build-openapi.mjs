// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: DELEGFIX-001 丙块——OpenAPI 构建期自动生成
// 输入一：docs/site/openapi-route-table.json（既有 36 操作机械迁移表）
// 输入二：gateway/delegation_pub_ops.py（APIRouter 前缀、装饰器与函数 docstring）
// 输入三：docs/site/openapi-contracts.json（45 既有操作成功响应、7 POST 请求体与适用错误契约）
// 输入四：gateway/human_sign_ops.py（APIRouter 前缀、装饰器方法/路径/status_code）
// 产物：public/openapi.json；36 既有操作＋自动发现 9 代办＋10 human-sign＝55 操作／53 路径键。
// ⛔ 在手写清单补录代办九条；⛔ 改匿名开放范围；human-sign 十端点全部挂 LoginSession；--check 只验产物一致，不写文件。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const SITE = join(dirname(fileURLToPath(import.meta.url)), '..')
const ROOT = join(SITE, '..', '..')
const TABLE = join(SITE, 'docs', 'site', 'openapi-route-table.json')
const CONTRACTS = join(SITE, 'docs', 'site', 'openapi-contracts.json')
const GATEWAY = join(ROOT, 'true-source', 'tdca-web', 'gateway', 'delegation_pub_ops.py')
const HUMAN_SIGN_GATEWAY = join(ROOT, 'true-source', 'tdca-web', 'gateway', 'human_sign_ops.py')
const OUT = join(SITE, 'public', 'openapi.json')
const CHECK = process.argv.slice(2).includes('--check')
const METHOD_ORDER = ['get', 'post', 'put', 'patch', 'delete', 'options', 'head', 'trace']
const AUTH_NOTE = '须持有效登录会话；匿名请求返回 401。写端点另过统一四档鉴权之 login 档；本声明不扩大匿名开放范围。'
const EVIDENCE_OPERATION = 'get /api/public/registrations/{record_id}/evidence'
const LOGIN_SECURITY = [{ LoginSession: [] }]

function fail(message) {
  throw new Error(`OpenAPI 生成失败：${message}`)
}

function delegationOperations() {
  const source = readFileSync(GATEWAY, 'utf8')
  const prefixMatches = [...source.matchAll(/^router\s*=\s*APIRouter\(prefix="([^"]+)"/gm)]
  if (prefixMatches.length !== 1) fail(`APIRouter 前缀应恰 1 处，实得 ${prefixMatches.length}`)
  const prefix = prefixMatches[0][1]
  const lines = source.split(/\r?\n/)
  const found = []

  for (let i = 0; i < lines.length; i++) {
    const decorator = lines[i].match(/^@router\.(get|post|put|patch|delete)\("([^"]+)"\)\s*$/)
    if (!decorator) continue
    const method = decorator[1]
    const suffix = decorator[2]
    let defIndex = i + 1
    while (defIndex < lines.length && !/^(?:async\s+)?def\s+[A-Za-z_]\w*\(/.test(lines[defIndex])) {
      if (/^@router\./.test(lines[defIndex])) fail(`${method} ${suffix} 后未找到函数定义`)
      defIndex++
    }
    if (defIndex >= lines.length) fail(`${method} ${suffix} 后函数定义越界`)

    let signatureEnd = defIndex
    if (!/^(?:async\s+)?def\s+[A-Za-z_]\w*\(.*\)\s*->\s*dict:\s*$/.test(lines[defIndex])) {
      while (signatureEnd < lines.length && !/^\)\s*->\s*dict:\s*$/.test(lines[signatureEnd])) signatureEnd++
    }
    if (signatureEnd >= lines.length) fail(`${method} ${suffix} 函数签名未闭合`)
    let docIndex = signatureEnd + 1
    while (docIndex < lines.length && lines[docIndex].trim() === '') docIndex++
    const docstring = lines[docIndex]?.match(/^\s+"""([^"\r\n]+)"""\s*$/)
    if (!docstring) fail(`${method} ${suffix} 缺单行函数 docstring`)
    const summary = docstring[1].trim()
    found.push({
      method,
      path: `${prefix}${suffix}`,
      operation: {
        summary,
        description: `${summary}${AUTH_NOTE}`,
        responses: {
          200: { description: '已认证请求成功' },
          401: { description: '匿名或会话失效' },
        },
      },
    })
  }

  if (found.length !== 9) fail(`代办装饰器自动发现应得 9 操作，实得 ${found.length}`)
  if (new Set(found.map((item) => `${item.method} ${item.path}`)).size !== found.length) {
    fail('代办源内出现重复方法—路径操作')
  }
  return found
}

// human-sign 十端点内联 Schema/示例（不改 components.schemas，故双语言类型生成件零变动；
// 路径/方法/状态码全部从 human_sign_ops.py 装饰器实测解析并与本表交叉核对，缺一或多一即 fail）。
const HS_SUMMARY_SCHEMA = {
  type: 'object',
  required: ['receipt_id', 'version', 'kind', 'kind_label', 'state', 'status', 'title', 'object_text', 'deadline', 'action', 'created_at', 'content_sha256', 'can_withdraw', 'withdraw_deadline'],
  properties: {
    receipt_id: { type: 'string' }, version: { type: 'integer' },
    kind: { type: 'string', enum: ['human_sign', 'ruling_confirm'] }, kind_label: { type: 'string' },
    state: { type: 'string', enum: ['received', 'pending_sign', 'effective', 'revoked'] }, status: { type: 'string' },
    title: { type: 'string' }, object_text: { type: 'string' }, deadline: { type: 'string' },
    action: { type: 'string' }, created_at: { type: 'string' }, content_sha256: { type: 'string' },
    can_withdraw: { type: 'boolean' }, withdraw_deadline: { anyOf: [{ type: 'string' }, { type: 'null' }] },
  },
}
const HS_SUMMARY_EXAMPLE = {
  receipt_id: 'HW-0123456789ABCDEF', version: 1, kind: 'human_sign', kind_label: '人类签署',
  state: 'received', status: '已收', title: '2027 年度场景接入确认', object_text: '场景接入方案 V1.2',
  deadline: '2027-01-31T17:00:00+08:00', action: 'receive', created_at: '2026-12-27T06:00:00+08:00',
  content_sha256: '0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef',
  can_withdraw: false, withdraw_deadline: null,
}
const HS_DETAIL_SCHEMA = {
  type: 'object',
  required: [...HS_SUMMARY_SCHEMA.required, 'outcome', 'fields', 'opinion_label', 'attachments', 'confirmations', 'nca_ref', 'append_only', 'status_options', 'summary', 'notice', 'history'],
  properties: {
    ...HS_SUMMARY_SCHEMA.properties,
    outcome: { type: 'string' }, fields: { type: 'object' }, opinion_label: { type: 'string' },
    attachments: { type: 'array', items: { type: 'object' } }, confirmations: { type: 'object' },
    nca_ref: { type: 'string' }, append_only: { type: 'boolean' },
    status_options: { type: 'array', items: { type: 'string' } },
    summary: { type: 'array', items: { type: 'object', required: ['key', 'text'], properties: { key: { type: 'string' }, text: { type: 'string' } } } },
    notice: { type: 'string' }, history: { type: 'array', items: HS_SUMMARY_SCHEMA },
  },
}
const HS_DETAIL_EXAMPLE = {
  ...HS_SUMMARY_EXAMPLE, outcome: 'ok',
  fields: { title: '2027 年度场景接入确认', object_text: '场景接入方案 V1.2', opinion: 'agree', note: '', deadline: '2027-01-31T17:00:00+08:00', attachment_ids: [] },
  opinion_label: '同意', attachments: [], confirmations: {}, nca_ref: 'NCA-HW-EXAMPLE01',
  append_only: true, status_options: ['已收', '待签', '已生效', '已撤'],
  summary: [{ key: 'matter', text: '什么事：人类签署「2027 年度场景接入确认」，被签对象为「场景接入方案 V1.2」；意见为同意。' }],
  notice: '撕回只撤回本提交件；授权 revoke 撤销的是授权卡、始终可办且不受 24 小时窗限制。',
  history: [HS_SUMMARY_EXAMPLE],
}
const HS_FORM_REQ_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['kind', 'title', 'object_text', 'opinion'],
  properties: {
    kind: { type: 'string', enum: ['human_sign', 'ruling_confirm'] },
    title: { type: 'string' }, object_text: { type: 'string' },
    opinion: { type: 'string', enum: ['agree', 'disagree', 'conditional'] },
    note: { type: 'string' }, deadline: { type: 'string' },
    attachment_ids: { type: 'array', items: { type: 'string' } },
  },
}
const HS_FORM_REQ_EXAMPLE = {
  kind: 'human_sign', title: '2027 年度场景接入确认', object_text: '场景接入方案 V1.2',
  opinion: 'agree', note: '', deadline: '2027-01-31T17:00:00+08:00', attachment_ids: [],
}
const HS_CONFIRM_REQ_SCHEMA = {
  type: 'object', additionalProperties: false, required: ['confirmations'],
  properties: {
    confirmations: {
      type: 'object', additionalProperties: false,
      required: ['matter', 'who', 'when', 'permission', 'responsibility', 'withdrawal'],
      properties: {
        matter: { type: 'boolean' }, who: { type: 'boolean' }, when: { type: 'boolean' },
        permission: { type: 'boolean' }, responsibility: { type: 'boolean' }, withdrawal: { type: 'boolean' },
      },
    },
  },
}
const HS_CONFIRM_REQ_EXAMPLE = {
  confirmations: { matter: true, who: true, when: true, permission: true, responsibility: true, withdrawal: true },
}
const HS_UPLOAD_RESP_SCHEMA = {
  type: 'object',
  required: ['outcome', 'attachment_id', 'filename', 'size_bytes', 'bytes', 'sha256', 'content_type', 'created_at', 'storage'],
  properties: {
    outcome: { type: 'string' }, attachment_id: { type: 'string' }, filename: { type: 'string' },
    size_bytes: { type: 'integer' }, bytes: { type: 'integer' }, sha256: { type: 'string' },
    content_type: { type: 'string' }, created_at: { type: 'string' }, storage: { type: 'string' },
  },
}
const pathParam = name => ({ name, in: 'path', required: true, schema: { type: 'string' } })
const HS_LIST_RESP_PROPS = extra => ({
  type: 'object', required: ['outcome', 'count', ...Object.keys(extra)],
  properties: { outcome: { type: 'string' }, count: { type: 'integer' }, ...extra },
})

const HUMAN_SIGN_SPECS = {
  'get /api/v1/human-sign/templates': {
    summary: '获取人类签署 A 档表单模板与字段说明', success: 200, errors: [401],
    responseSchema: {
      type: 'object', required: ['outcome', 'templates'],
      properties: {
        outcome: { type: 'string' },
        templates: {
          type: 'array', items: {
            type: 'object', required: ['kind', 'label', 'tier', 'fields'],
            properties: {
              kind: { type: 'string' }, label: { type: 'string' }, tier: { type: 'string' },
              fields: {
                type: 'array', items: {
                  type: 'object', required: ['key', 'label', 'required', 'description', 'example'],
                  properties: { key: { type: 'string' }, label: { type: 'string' }, required: { type: 'boolean' }, description: { type: 'string' }, example: { type: 'string' } },
                },
              },
            },
          },
        },
      },
    },
    responseExample: {
      outcome: 'ok', templates: [{ kind: 'human_sign', label: '人类签署', tier: 'A', fields: [{ key: 'title', label: '签署事项题名', required: true, description: '用一句话写明本次要确认的具体事项，不要只写编号。', example: '2027 年度场景接入确认' }] }],
    },
  },
  'get /api/v1/human-sign/todos': {
    summary: '查询本人当前待签回执清单', success: 200, errors: [401],
    responseSchema: HS_LIST_RESP_PROPS({ todos: { type: 'array', items: HS_SUMMARY_SCHEMA } }),
    responseExample: { outcome: 'ok', todos: [HS_SUMMARY_EXAMPLE], count: 1 },
  },
  'get /api/v1/human-sign/receipts': {
    summary: '查询本人回执列表（可按状态筛选）', success: 200, errors: [401],
    parameters: [{ name: 'status', in: 'query', required: false, schema: { type: 'string' } }],
    responseSchema: HS_LIST_RESP_PROPS({ receipts: { type: 'array', items: HS_SUMMARY_SCHEMA } }),
    responseExample: { outcome: 'ok', receipts: [HS_SUMMARY_EXAMPLE], count: 1 },
  },
  'get /api/v1/human-sign/receipts/{receipt_id}': {
    summary: '读取本人单份回执详情与版本历史', success: 200, errors: [401, 404],
    parameters: [pathParam('receipt_id')],
    responseSchema: HS_DETAIL_SCHEMA, responseExample: HS_DETAIL_EXAMPLE,
  },
  'get /api/v1/human-sign/attachments/{attachment_id}': {
    summary: '下载本人附件原始字节流（受护私域）', success: 200, errors: [401, 404], binarySuccess: true,
    parameters: [pathParam('attachment_id')],
  },
  'post /api/v1/human-sign/attachments': {
    summary: '上传本人私域签署附件（base64 JSON，上限 2MB）', success: 201, errors: [400, 401, 413, 422],
    requestSchema: {
      type: 'object', additionalProperties: false, required: ['filename', 'content_base64'],
      properties: { filename: { type: 'string' }, content_base64: { type: 'string' } },
    },
    requestExample: { filename: 'note.txt', content_base64: 'aGVsbG8=' },
    responseSchema: HS_UPLOAD_RESP_SCHEMA,
    responseExample: {
      outcome: 'ok', attachment_id: 'AT-0123456789ABCDEF', filename: 'note.txt', size_bytes: 5, bytes: 5,
      sha256: '2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824',
      content_type: 'text/plain; charset=utf-8', created_at: '2026-12-27T06:00:00+08:00', storage: 'private',
    },
  },
  'post /api/v1/human-sign/receipts': {
    summary: '提交新的人类签署／裁决确认回执（生成 v1 已收版）', success: 201, errors: [401, 404, 422],
    requestSchema: HS_FORM_REQ_SCHEMA, requestExample: HS_FORM_REQ_EXAMPLE,
    responseSchema: HS_DETAIL_SCHEMA, responseExample: { ...HS_DETAIL_EXAMPLE, receipt_id: 'HW-0123456789ABCDEF' },
  },
  'post /api/v1/human-sign/receipts/{receipt_id}/confirm': {
    summary: '本人六项确认后签署生效（生成新版已生效）', success: 200, errors: [401, 404, 409, 422],
    parameters: [pathParam('receipt_id')],
    requestSchema: HS_CONFIRM_REQ_SCHEMA, requestExample: HS_CONFIRM_REQ_EXAMPLE,
    responseSchema: HS_DETAIL_SCHEMA, responseExample: { ...HS_DETAIL_EXAMPLE, state: 'effective', status: '已生效' },
  },
  'post /api/v1/human-sign/receipts/{receipt_id}/amend': {
    summary: '对已签回执追加更正（生成新版待签，旧版留痕）', success: 200, errors: [401, 404, 409, 422],
    parameters: [pathParam('receipt_id')],
    requestSchema: HS_FORM_REQ_SCHEMA,
    requestExample: { ...HS_FORM_REQ_EXAMPLE, title: '2027 年度场景接入确认（更正）' },
    responseSchema: HS_DETAIL_SCHEMA, responseExample: { ...HS_DETAIL_EXAMPLE, version: 2, state: 'pending_sign', status: '待签' },
  },
  'post /api/v1/human-sign/receipts/{receipt_id}/withdraw': {
    summary: '在 24 小时窗内撕回已生效提交件（生成已撤新版）', success: 200, errors: [401, 404, 409, 410, 422],
    parameters: [pathParam('receipt_id')],
    requestSchema: {
      type: 'object', additionalProperties: false,
      properties: { reason: { type: 'string' } },
    },
    requestExample: { reason: '经本人复核撤回本提交件' },
    responseSchema: HS_DETAIL_SCHEMA, responseExample: { ...HS_DETAIL_EXAMPLE, state: 'revoked', status: '已撤' },
  },
}

function humanSignOperations() {
  const source = readFileSync(HUMAN_SIGN_GATEWAY, 'utf8')
  const prefixMatches = [...source.matchAll(/^router\s*=\s*APIRouter\(prefix="([^"]+)"/gm)]
  if (prefixMatches.length !== 1) fail(`human-sign APIRouter 前缀应恰 1 处，实得 ${prefixMatches.length}`)
  const prefix = prefixMatches[0][1]
  const lines = source.split(/\r?\n/)
  const found = []

  for (let i = 0; i < lines.length; i++) {
    const decorator = lines[i].match(/^@router\.(get|post|put|patch|delete)\("([^"]+)"(?:,\s*status_code=(\d+))?\)\s*$/)
    if (!decorator) continue
    const method = decorator[1]
    const suffix = decorator[2]
    const statusCode = decorator[3] ? Number(decorator[3]) : 200
    const path = `${prefix}${suffix}`
    const key = `${method} ${path}`
    const spec = HUMAN_SIGN_SPECS[key]
    if (!spec) fail(`human-sign 源内出现未登记契约的装饰器：${key}`)
    if (statusCode !== spec.success) fail(`${key} 装饰器 status_code=${statusCode} 与契约 ${spec.success} 不符`)
    let defIndex = i + 1
    while (defIndex < lines.length && !/^(?:async\s+)?def\s+[A-Za-z_]\w*\(/.test(lines[defIndex])) {
      if (/^@router\./.test(lines[defIndex])) fail(`${key} 后未找到函数定义`)
      defIndex++
    }
    if (defIndex >= lines.length) fail(`${key} 后函数定义越界`)
    found.push({
      method,
      path,
      humanContract: { success: spec.success, errors: spec.errors, description: `${spec.summary}${AUTH_NOTE}` },
      operation: {
        summary: spec.summary,
        description: `${spec.summary}${AUTH_NOTE}`,
        responses: { [spec.success]: { description: spec.success === 201 ? '已认证请求成功创建' : '已认证请求成功' } },
      },
    })
  }

  const foundKeys = found.map(item => `${item.method} ${item.path}`)
  if (found.length !== 10) fail(`human-sign 装饰器自动发现应得 10 操作，实得 ${found.length}`)
  if (new Set(foundKeys).size !== found.length) fail('human-sign 源内出现重复方法—路径操作')
  const missingSpec = found.filter(item => !HUMAN_SIGN_SPECS[`${item.method} ${item.path}`])
  const extraSpec = Object.keys(HUMAN_SIGN_SPECS).filter(key => !foundKeys.includes(key))
  if (missingSpec.length || extraSpec.length) {
    fail(`human-sign 源与契约不对位：多 ${missingSpec.map(x => `${x.method} ${x.path}`).join('、') || '无'}；缺 ${extraSpec.join('、') || '无'}`)
  }
  return found
}

const table = JSON.parse(readFileSync(TABLE, 'utf8'))
if (!Array.isArray(table.operations)) fail('操作输入表缺 operations 数组')
if (table.operations.length !== 36) fail(`既有操作表应恰 36 条，实得 ${table.operations.length}`)
const discovered = delegationOperations()
const humanSign = humanSignOperations()
const baseAll = [...table.operations, ...discovered]
const all = [...baseAll, ...humanSign]
const operationKeys = all.map((item) => `${item.method} ${item.path}`)
const baseOperationKeys = baseAll.map((item) => `${item.method} ${item.path}`)
const authenticatedKeys = new Set([...discovered.map((item) => `${item.method} ${item.path}`), EVIDENCE_OPERATION])
if (authenticatedKeys.size !== 10 || authenticatedKeys.size - discovered.length !== 1) {
  fail(`须登录操作应恰为代办 9＋证据索引 1，实得 ${authenticatedKeys.size}`)
}
const humanSignKeys = new Set(humanSign.map((item) => `${item.method} ${item.path}`))
for (const key of [...authenticatedKeys, ...humanSignKeys]) {
  if (!operationKeys.includes(key)) fail(`须登录操作未在路由总表：${key}`)
}
if (new Set(operationKeys).size !== all.length) fail('合并后出现方法—路径键冲突')
if (all.length !== 55) fail(`总操作数应为 55（既有 45＋human-sign 10），实得 ${all.length}`)

const contracts = JSON.parse(readFileSync(CONTRACTS, 'utf8'))
if (!contracts.operations || !contracts.components?.schemas) fail('契约事实源缺 operations 或 components.schemas')
const contractKeys = Object.keys(contracts.operations)
if (contractKeys.length !== 45) fail(`契约事实源应恰覆盖既有 45 操作，实得 ${contractKeys.length}`)
const missingContracts = baseOperationKeys.filter(key => !contracts.operations[key])
const extraContracts = contractKeys.filter(key => !baseOperationKeys.includes(key))
if (missingContracts.length || extraContracts.length) {
  fail(`契约事实源与既有 45 操作不对位：缺 ${missingContracts.join('、') || '无'}；多 ${extraContracts.join('、') || '无'}`)
}
const postKeys = baseOperationKeys.filter(key => key.startsWith('post '))
if (postKeys.length !== 7 || postKeys.some(key => !contracts.operations[key].requestRef)) {
  fail('既有 7 个 POST 必须逐一具有 requestBody 契约（revoke 可为可省略空对象）')
}

all.sort((a, b) => a.path.localeCompare(b.path) || METHOD_ORDER.indexOf(a.method) - METHOD_ORDER.indexOf(b.method))
const paths = {}
for (const item of all) {
  if (!paths[item.path]) paths[item.path] = {}
  const key = `${item.method} ${item.path}`
  const hs = item.humanContract
  const hsSpec = hs ? HUMAN_SIGN_SPECS[key] : null
  const contract = hs || contracts.operations[key]
  const operation = structuredClone(item.operation)
  if (authenticatedKeys.has(key) || humanSignKeys.has(key)) operation.security = structuredClone(LOGIN_SECURITY)
  operation.operationId = `${item.method}${item.path.replace(/[^A-Za-z0-9]+/g, '_')}`
  if (hsSpec) operation.description = hsSpec.summary + AUTH_NOTE
  else if (contract.description) operation.description = contract.description
  const success = operation.responses[contract.success] || { description: '请求成功' }
  if (hsSpec && hsSpec.binarySuccess) {
    success.description = '已认证请求成功；返回附件原始字节流（Content-Type 依附件类型，Content-Disposition: attachment，Cache-Control: private, no-store）'
    success.content = { 'application/octet-stream': { schema: { type: 'string', format: 'binary' } } }
  } else {
    success.content = {
      'application/json': hsSpec
        ? { schema: hsSpec.responseSchema, example: hsSpec.responseExample }
        : { schema: { $ref: contract.responseRef }, example: contract.example },
    }
  }
  operation.responses[contract.success] = success
  for (const code of contract.errors || []) {
    const current = operation.responses[code] || { description: '请求未通过该端点适用校验' }
    current.content = {
      'application/json': {
        schema: { $ref: '#/components/schemas/ErrorResponse' },
        example: { detail: current.description },
      },
    }
    operation.responses[code] = current
  }
  if (hsSpec && hsSpec.requestSchema) {
    operation.requestBody = {
      required: true,
      content: {
        'application/json': {
          schema: hsSpec.requestSchema,
          example: hsSpec.requestExample,
        },
      },
    }
  } else if (contract.requestRef) {
    operation.requestBody = {
      required: contract.requestRequired !== false,
      ...(contract.requestDescription ? { description: contract.requestDescription } : {}),
      content: {
        'application/json': {
          schema: { $ref: contract.requestRef },
          example: contract.requestExample,
        },
      },
    }
  }
  const parameters = new Map()
  for (const parameter of [...(operation.parameters || []), ...(hsSpec?.parameters || contract.parameters || [])]) {
    parameters.set(`${parameter.in}:${parameter.name}`, parameter)
  }
  if (parameters.size) operation.parameters = [...parameters.values()]
  paths[item.path][item.method] = operation
}
const pathCount = Object.keys(paths).length
if (pathCount !== 53) fail(`路径键应为 53（44 既有＋human-sign 9 路径键），实得 ${pathCount}`)
const generated = `${JSON.stringify({
  ...table.meta,
  info: { ...table.meta.info, version: '1.1.0' },
  paths,
  components: contracts.components,
}, null, 2)}\n`

if (CHECK) {
  let current
  try {
    current = readFileSync(OUT, 'utf8')
  } catch (error) {
    fail(`--check 读取产物失败：${error.message}`)
  }
  if (current !== generated) fail('--check 产物与路由表、代办源、契约事实源不一致；请运行 node scripts/build-openapi.mjs')
  console.log('✓ OpenAPI --check 逐字节一致：36 既有＋9 代办＋10 human-sign＝55 操作／53 路径键／键冲突 0')
} else {
  mkdirSync(dirname(OUT), { recursive: true })
  writeFileSync(OUT, generated, 'utf8')
  console.log('✓ public/openapi.json 自动生成：36 既有＋9 代办＋10 human-sign＝55 操作／53 路径键／键冲突 0')
}
