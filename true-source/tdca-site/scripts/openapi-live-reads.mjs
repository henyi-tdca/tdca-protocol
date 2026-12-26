// USAP2-001 P0-3：只读实网契约取样。仅公共 GET；⛔ POST／登录态／测试会话／写请求。
// 公开 nca_ref 也可能是“已存证”等状态词；只有完整 NCA 编号可用于动态路径。
export const isPublicNcaId = value => /^NCA-[A-Z0-9-]{6,}$/i.test(value)
export async function readPublicGetSamples(spec, base = 'https://tdca.com.cn') {
  const samples = new Map()
  async function get(path) {
    if (samples.has(path)) return samples.get(path)
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 45000)
    try {
      const response = await fetch(base + path, {
        headers: { Accept: 'application/json', 'User-Agent': 'TDCA-USAP2-Anonymous-Contract-Test/1.0' },
        signal: controller.signal,
      })
      const text = await response.text()
      let body
      try { body = JSON.parse(text) } catch { throw new Error(`GET ${path} 未返回 JSON`) }
      const value = { operationPath: path, status: response.status, body }
      samples.set(path, value)
      return value
    } finally { clearTimeout(timer) }
  }
  async function pool(items, worker, size = 4) {
    let index = 0
    await Promise.all(Array.from({ length: Math.min(size, items.length) }, async () => {
      while (index < items.length) await worker(items[index++])
    }))
  }
  function walk(value, visit) {
    visit(value)
    if (Array.isArray(value)) for (const item of value) walk(item, visit)
    else if (value && typeof value === 'object') for (const item of Object.values(value)) walk(item, visit)
  }
  function findValue(root, keys, predicate = () => true) {
    let found
    walk(root, value => {
      if (found !== undefined || !value || typeof value !== 'object' || Array.isArray(value)) return
      for (const key of keys) {
        if (typeof value[key] === 'string' && value[key] && predicate(value[key], value)) { found = value[key]; return }
      }
    })
    return found
  }

  const entries = []
  for (const [path, methods] of Object.entries(spec.paths)) {
    if (methods.get && !path.startsWith('/api/v1/delegation/') && !path.startsWith('/api/v1/human-sign/')) entries.push({ template: path })
  }
  if (entries.length !== 34) throw new Error(`公共 GET 应恰 34 项，实得 ${entries.length}`)
  await pool(entries.filter(x => !x.template.includes('{')), async entry => {
    entry.concretePath = entry.template
    entry.sample = await get(entry.template)
  })
  const byPrefix = prefix => [...samples.values()].find(x => x.operationPath.startsWith(prefix) && x.status === 200)?.body

  for (const entry of entries.filter(x => x.template.includes('{'))) {
    let concrete = entry.template
    if (concrete === '/api/public/docs/{family}') concrete = concrete.replace('{family}', 'regulation')
    if (concrete === '/api/public/docs/{family}/{slug}') {
      const slug = findValue(byPrefix('/api/public/docs/regulation'), ['slug', 'id'])
      if (!slug) throw new Error('公开条例清单未给出 slug，停止动态路径取样')
      concrete = concrete.replace('{family}', 'regulation').replace('{slug}', encodeURIComponent(slug))
    }
    if (concrete.includes('/api/public/registrations/{record_id}')) {
      const id = findValue(byPrefix('/api/public/registrations'), ['record_id', 'recordId', 'id'])
      if (!id) throw new Error('公开登记清单未给出 record_id，停止动态路径取样')
      concrete = concrete.replace('{record_id}', encodeURIComponent(id))
    }
    if (concrete.includes('/api/v1/audit/nca/{nca_id}')) {
      const roots = [...samples.values()].map(x => x.body)
      const id = findValue(roots, ['nca_id', 'ncaId', 'evidence_nca_id', 'nca_ref'], isPublicNcaId)
      if (!id) throw new Error('公开响应未给出可复算 NCA 编号，停止动态路径取样')
      concrete = concrete.replace('{nca_id}', encodeURIComponent(id))
    }
    if (concrete.includes('/api/v1/library/{family}')) {
      const family = findValue(byPrefix('/api/v1/library/families'), ['family', 'slug', 'id', 'name'], value => /^[a-z][a-z0-9-]*$/i.test(value))
      if (!family) throw new Error('公开资料库未给出 family，停止动态路径取样')
      concrete = concrete.replace('{family}', encodeURIComponent(family))
      if (concrete.includes('{slug}')) {
        const listing = await get(concrete.replace('/{slug}', ''))
        const slug = findValue(listing.body, ['slug', 'id'])
        if (!slug) throw new Error(`公开资料库 ${family} 未给出 slug，停止动态路径取样`)
        concrete = concrete.replace('{slug}', encodeURIComponent(slug))
      }
    }
    if (concrete.includes('/api/v1/market-admin/public/listings/{listing_id}')) {
      const id = findValue(byPrefix('/api/v1/market-admin/public/listings'), ['listing_id', 'listingId', 'id'])
      concrete = concrete.replace('{listing_id}', encodeURIComponent(id || 'USAP2-NONEXISTENT-READ-ONLY-PROBE'))
      entry.syntheticNotFound = !id
    }
    if (concrete.includes('{')) throw new Error(`动态路径未解析：${concrete}`)
    entry.concretePath = concrete
    entry.sample = await get(concrete)
  }
  return entries.map(entry => ({
    template: entry.template,
    concretePath: entry.concretePath,
    status: entry.sample.status,
    body: entry.sample.body,
    syntheticNotFound: Boolean(entry.syntheticNotFound),
  }))
}
