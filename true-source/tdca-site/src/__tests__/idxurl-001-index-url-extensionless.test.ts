// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-002 | 目标函数: IDXURL-001（L1SI243）检索索引 url 去扩展名口径收敛
// 约束: TDCA-HANDOFF-EXEC-L1SI243-IDXURL-001 §二.1／§三.B-C——
//   ① 全部分段产物 entries[].url 无一以 .md/.yaml 结尾（机检，fail-closed）
//   ② 清单 total／missing_exempt 与在册判据同数（total>0、missing_exempt 为空）
// 产物路径: public/search-index.seg.*.json（入库件，构建脚本同源重建）
// =============================================================================
import { describe, expect, it } from 'vitest'
import { readFileSync, readdirSync } from 'node:fs'

const siteRoot = process.cwd().replace(/\\/g, '/')

function segFiles(): string[] {
  return readdirSync(siteRoot + '/public')
    .filter((f) => /^search-index\.seg\..*\.json$/.test(f))
}

describe('IDXURL-001：检索索引 url 去扩展名（L1SI243）', () => {
  it('分段产物存在（≥9 族分段）', () => {
    expect(segFiles().length).toBeGreaterThanOrEqual(9)
  })

  it('entries[].url 零条以 .md/.yaml 结尾（fail-closed）', () => {
    const bad: string[] = []
    let total = 0
    for (const f of segFiles()) {
      const seg = JSON.parse(readFileSync(siteRoot + '/public/' + f, 'utf-8'))
      for (const e of seg.entries ?? []) {
        total += 1
        if (typeof e.url === 'string' && /\.(md|yaml)$/.test(e.url)) bad.push(`${f} :: ${e.url}`)
      }
    }
    expect(total).toBeGreaterThan(0)
    expect(bad).toEqual([])
  })

  it('清单 total>0 且 missing_exempt 为空', () => {
    const idx = JSON.parse(readFileSync(siteRoot + '/public/search-index.json', 'utf-8'))
    expect(idx.total).toBeGreaterThan(0)
    expect(idx.missing_exempt).toEqual([])
  })
})
