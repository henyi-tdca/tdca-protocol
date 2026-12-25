// USAP2-001 P0-3：从 public/openapi.json 单向生成 TypeScript 与 Python TypedDict 类型。
// ⛔ 手改生成件；改契约后运行 npm run generate:api-types。--check 只验一致，不写件。
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const SITE = join(dirname(fileURLToPath(import.meta.url)), '..')
const spec = JSON.parse(readFileSync(join(SITE, 'public', 'openapi.json'), 'utf8'))
const CHECK = process.argv.slice(2).includes('--check')
const TS_OUT = join(SITE, 'src', 'generated', 'openapi-types.ts')
const PY_OUT = join(SITE, 'types', 'openapi_types.py')
const names = Object.keys(spec.components.schemas)
const refName = ref => ref.slice('#/components/schemas/'.length)

function tsType(schema) {
  if (!schema || Object.keys(schema).length === 0) return 'unknown'
  if (schema.$ref) return refName(schema.$ref)
  const union = schema.oneOf || schema.anyOf
  if (union) {
    const base = union.map(tsType).join(' | ')
    return schema.nullable ? `(${base}) | null` : base
  }
  if (schema.allOf) return schema.allOf.map(tsType).join(' & ')
  let base
  if (schema.enum) base = schema.enum.map(value => JSON.stringify(value)).join(' | ')
  else if (schema.type === 'string') base = 'string'
  else if (schema.type === 'integer' || schema.type === 'number') base = 'number'
  else if (schema.type === 'boolean') base = 'boolean'
  else if (schema.type === 'array') base = `Array<${tsType(schema.items)}>`
  else if (schema.type === 'object') {
    const properties = Object.entries(schema.properties || {})
    if (!properties.length) base = 'Record<string, unknown>'
    else {
      const required = new Set(schema.required || [])
      const lines = properties.map(([key, value]) => `  ${JSON.stringify(key)}${required.has(key) ? '' : '?'}: ${tsType(value)};`)
      if (schema.additionalProperties === true) lines.push('  [key: string]: unknown;')
      base = `{\n${lines.join('\n')}\n}`
    }
  } else base = 'unknown'
  return schema.nullable ? `(${base}) | null` : base
}

function pyType(schema) {
  if (!schema || Object.keys(schema).length === 0) return 'Any'
  if (schema.$ref) return refName(schema.$ref)
  const union = schema.oneOf || schema.anyOf
  if (union) {
    const base = union.map(pyType).join(' | ')
    return schema.nullable ? `(${base}) | None` : base
  }
  if (schema.allOf) return 'Any'
  let base
  if (schema.enum && schema.enum.every(value => value === null)) base = 'None'
  else if (schema.type === 'string' || schema.enum) base = 'str'
  else if (schema.type === 'integer') base = 'int'
  else if (schema.type === 'number') base = 'float'
  else if (schema.type === 'boolean') base = 'bool'
  else if (schema.type === 'array') base = `list[${pyType(schema.items)}]`
  else if (schema.type === 'object') base = 'dict[str, Any]'
  else base = 'Any'
  return schema.nullable ? `(${base}) | None` : base
}

// 依 $ref 拓扑排序，保证 Python 类型别名引用已定义名称；环则 fail-closed。
const dependencies = name => {
  const found = new Set()
  function walk(value) {
    if (Array.isArray(value)) return value.forEach(walk)
    if (!value || typeof value !== 'object') return
    if (value.$ref) found.add(refName(value.$ref))
    Object.values(value).forEach(walk)
  }
  walk(spec.components.schemas[name])
  return found
}
const ordered = []
const visiting = new Set()
const visited = new Set()
function visit(name) {
  if (visited.has(name)) return
  if (visiting.has(name)) throw new Error(`Schema 循环引用，Python 类型生成停手：${name}`)
  visiting.add(name)
  for (const dependency of dependencies(name)) visit(dependency)
  visiting.delete(name)
  visited.add(name)
  ordered.push(name)
}
names.forEach(visit)

function pyDefinition(name, schema) {
  const properties = Object.entries(schema.properties || {})
  if (schema.type !== 'object' || !properties.length) return `${name} = ${pyType(schema)}`
  const required = new Set(schema.required || [])
  const fields = properties.map(([key, value]) => {
    const annotation = required.has(key) ? pyType(value) : `NotRequired[${pyType(value)}]`
    return `    ${JSON.stringify(key)}: ${JSON.stringify(annotation)},`
  })
  return `${name} = TypedDict(${JSON.stringify(name)}, {\n${fields.join('\n')}\n})`
}

const banner = 'USAP2-001 P0-3：由 public/openapi.json 自动生成；⛔ 手改。'
const ts = `/* ${banner} */\n\n${ordered.map(name => `export type ${name} = ${tsType(spec.components.schemas[name])};`).join('\n\n')}\n`
const py = `# ${banner}\nfrom typing import Any, NotRequired, TypedDict\n\n\n${ordered.map(name => pyDefinition(name, spec.components.schemas[name])).join('\n\n')}\n`

for (const [path, content] of [[TS_OUT, ts], [PY_OUT, py]]) {
  if (CHECK) {
    let current
    try { current = readFileSync(path, 'utf8') } catch { current = '' }
    if (current !== content) throw new Error(`生成件未同步：${path}；请运行 npm run generate:api-types`)
  } else {
    mkdirSync(dirname(path), { recursive: true })
    writeFileSync(path, content, 'utf8')
  }
}
console.log(`${CHECK ? '✓ 类型生成件一致' : '✓ 双语言类型已生成'}：${ordered.length} Schema → TypeScript＋Python TypedDict`)
