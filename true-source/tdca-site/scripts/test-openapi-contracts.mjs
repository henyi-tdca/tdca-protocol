// USAP2-001 P0-3：OpenAPI 静态契约与匿名只读 live 校验。
// 默认离线；--live 只执行 34 个公共 GET，⛔ 任何 POST／生产写／登录态测试会话。
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import Ajv from 'ajv'
import { readPublicGetSamples } from './openapi-live-reads.mjs'

const SITE = join(dirname(fileURLToPath(import.meta.url)), '..')
const spec = JSON.parse(readFileSync(join(SITE, 'public', 'openapi.json'), 'utf8'))
const LIVE = process.argv.slice(2).includes('--live')
const operations = []
for (const [path, methods] of Object.entries(spec.paths)) {
  for (const [method, operation] of Object.entries(methods)) operations.push({ path, method, operation })
}
const assert = (condition, message) => { if (!condition) throw new Error(`契约测试失败：${message}`) }
assert(operations.length === 55, `操作数 ${operations.length} ≠ 55`)
assert(Object.keys(spec.paths).length === 53, `路径数 ${Object.keys(spec.paths).length} ≠ 53`)
assert(new Set(operations.map(x => x.operation.operationId)).size === 55, 'operationId 不唯一')

const ajv = new Ajv({ allErrors: true, strict: false, allowUnionTypes: true })
ajv.addFormat('date-time', /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/)
ajv.addSchema(spec, 'openapi')
const validators = new Map()
function validator(schema) {
  if (!schema.$ref) return ajv.compile(schema)
  if (!validators.has(schema.$ref)) validators.set(schema.$ref, ajv.compile({ $ref: schema.$ref.replace('#/', 'openapi#/') }))
  return validators.get(schema.$ref)
}
function check(schema, value, label) {
  const validate = validator(schema)
  assert(validate(value), `${label}：${ajv.errorsText(validate.errors)}`)
}
function jsonContent(response, label) {
  assert(response?.content?.['application/json']?.schema, `${label} 缺 application/json Schema`)
  return response.content['application/json']
}

let successCount = 0
let postBodyCount = 0
let errorCount = 0
let exampleCount = 0
const seenRefs = new Set()
function collectRefs(value) {
  if (Array.isArray(value)) return value.forEach(collectRefs)
  if (!value || typeof value !== 'object') return
  if (typeof value.$ref === 'string') seenRefs.add(value.$ref)
  Object.values(value).forEach(collectRefs)
}
collectRefs(spec)
for (const ref of seenRefs) {
  assert(ref.startsWith('#/components/schemas/'), `存在未支持或外部 $ref：${ref}`)
  const name = ref.slice('#/components/schemas/'.length)
  assert(spec.components.schemas[name], `$ref 无法解析：${ref}`)
}
for (const [name, schema] of Object.entries(spec.components.schemas)) {
  validator({ $ref: `#/components/schemas/${name}` })
  assert(schema && typeof schema === 'object', `Schema ${name} 非对象`)
}

for (const { path, method, operation } of operations) {
  const label = `${method.toUpperCase()} ${path}`
  const successCode = Object.keys(operation.responses).find(code => /^2\d\d$/.test(code))
  assert(successCode, `${label} 缺成功响应`)
  const successResponse = operation.responses[successCode]
  if (successResponse?.content?.['application/json']) {
    const success = jsonContent(successResponse, `${label} ${successCode}`)
    assert(Object.hasOwn(success, 'example'), `${label} 成功响应缺示例`)
    check(success.schema, success.example, `${label} 成功示例`)
    exampleCount++
  } else {
    // 非 JSON 二进制下载（human-sign 附件流）：仍强制二进制字符串 Schema 与 octet-stream 媒体类型
    const media = successResponse?.content || {}
    const mediaTypes = Object.keys(media)
    assert(mediaTypes.length > 0 && mediaTypes.every(mt => media[mt]?.schema?.type === 'string'), `${label} 非 JSON 响应须为字符串/二进制 Schema`)
    assert(media['application/octet-stream'], `${label} 二进制下载缺 application/octet-stream`)
  }
  successCount++
  for (const [code, response] of Object.entries(operation.responses)) {
    if (Number(code) < 400) continue
    const error = jsonContent(response, `${label} ${code}`)
    check(error.schema, error.example, `${label} ${code} 错误示例`)
    errorCount++
    exampleCount++
  }
  if (method === 'post') {
    const request = jsonContent(operation.requestBody, `${label} requestBody`)
    postBodyCount++
    assert(Object.hasOwn(request, 'example'), `${label} 请求体缺示例`)
    check(request.schema, request.example, `${label} 请求示例`)
    exampleCount++
  } else {
    assert(!operation.requestBody, `${label} 非 POST 不应有 requestBody`)
  }
  const declaredPathParameters = (operation.parameters || []).filter(x => x.in === 'path')
  for (const match of path.matchAll(/\{([^}]+)\}/g)) {
    const parameter = declaredPathParameters.find(x => x.name === match[1])
    assert(parameter?.required === true && parameter.schema?.type === 'string', `${label} 路径参数 ${match[1]} 契约不全`)
  }
}
assert(successCount === 55, `成功响应覆盖 ${successCount}/55`)
assert(postBodyCount === 12, `POST 请求体覆盖 ${postBodyCount}/12`)
console.log(`✓ 静态契约：55 操作／53 路径；成功响应覆盖 ${successCount}/55（JSON 54＋二进制 1）；POST 请求体 ${postBodyCount}/12；Schema ${Object.keys(spec.components.schemas).length}；$ref ${seenRefs.size} 全解析；${exampleCount} 示例 Ajv 全过；错误面 ${errorCount}`)

if (LIVE) {
  const samples = await readPublicGetSamples(spec)
  assert(samples.length === 34, `live 公共 GET 数 ${samples.length} ≠ 34`)
  let ok200 = 0
  let expectedErrors = 0
  for (const sample of samples) {
    const expected = sample.template === '/api/public/registrations/{record_id}/evidence'
      ? 401
      : sample.syntheticNotFound ? 404 : 200
    assert(sample.status === expected, `GET ${sample.concretePath} 实返 ${sample.status}，预期 ${expected}`)
    const response = spec.paths[sample.template].get.responses[String(expected)]
    const content = jsonContent(response, `live GET ${sample.template} ${expected}`)
    check(content.schema, sample.body, `live GET ${sample.concretePath}`)
    if (expected === 200) ok200++
    else expectedErrors++
  }
  assert(ok200 + expectedErrors === 34, 'live 校验计数不闭合')
  console.log(`✓ live 只读契约：34/34 公共 GET 全过；200=${ok200}；符合现行安全门／空清单预期错误=${expectedErrors}；POST=0`)
}
