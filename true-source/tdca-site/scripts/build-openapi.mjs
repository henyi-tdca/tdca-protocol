// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-SITE-001 | 目标函数: DELEGFIX-001 丙块——OpenAPI 构建期自动生成
// 输入一：docs/site/openapi-route-table.json（既有 36 操作机械迁移表）
// 输入二：gateway/delegation_pub_ops.py（APIRouter 前缀、装饰器与函数 docstring）
// 产物：public/openapi.json；36 既有操作＋自动发现 9 代办操作＝45 操作／44 路径键。
// ⛔ 在手写清单补录代办九条；⛔ 改匿名开放范围；--check 只验产物一致，不写文件。
// SPDX-License-Identifier: TDCA-Internal
// =============================================================================
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const SITE = join(dirname(fileURLToPath(import.meta.url)), '..')
const ROOT = join(SITE, '..', '..')
const TABLE = join(SITE, 'docs', 'site', 'openapi-route-table.json')
const GATEWAY = join(ROOT, 'true-source', 'tdca-web', 'gateway', 'delegation_pub_ops.py')
const OUT = join(SITE, 'public', 'openapi.json')
const CHECK = process.argv.slice(2).includes('--check')
const METHOD_ORDER = ['get', 'post', 'put', 'patch', 'delete', 'options', 'head', 'trace']
const AUTH_NOTE = '须持有效登录会话；匿名请求返回 401。写端点另过统一四档鉴权之 login 档；本声明不扩大匿名开放范围。'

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

const table = JSON.parse(readFileSync(TABLE, 'utf8'))
if (!Array.isArray(table.operations)) fail('操作输入表缺 operations 数组')
if (table.operations.length !== 36) fail(`既有操作表应恰 36 条，实得 ${table.operations.length}`)
const discovered = delegationOperations()
const all = [...table.operations, ...discovered]
const operationKeys = all.map((item) => `${item.method} ${item.path}`)
if (new Set(operationKeys).size !== all.length) fail('合并后出现方法—路径键冲突')
if (all.length !== 45) fail(`总操作数应为 45，实得 ${all.length}`)

all.sort((a, b) => a.path.localeCompare(b.path) || METHOD_ORDER.indexOf(a.method) - METHOD_ORDER.indexOf(b.method))
const paths = {}
for (const item of all) {
  if (!paths[item.path]) paths[item.path] = {}
  paths[item.path][item.method] = item.operation
}
const pathCount = Object.keys(paths).length
if (pathCount !== 44) fail(`路径键应为 44（/owner-cards 合并 GET/POST），实得 ${pathCount}`)
const generated = `${JSON.stringify({ ...table.meta, paths }, null, 2)}\n`

if (CHECK) {
  let current
  try {
    current = readFileSync(OUT, 'utf8')
  } catch (error) {
    fail(`--check 读取产物失败：${error.message}`)
  }
  if (current !== generated) fail('--check 产物与两输入源不一致；请运行 node scripts/build-openapi.mjs')
  console.log('✓ OpenAPI --check 逐字节一致：36 既有＋9 代办＝45 操作／44 路径键／键冲突 0')
} else {
  mkdirSync(dirname(OUT), { recursive: true })
  writeFileSync(OUT, generated, 'utf8')
  console.log('✓ public/openapi.json 自动生成：36 既有＋9 代办＝45 操作／44 路径键／键冲突 0')
}
