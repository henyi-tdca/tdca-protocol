// USAP3-001 / P1-2：十条 P0 直出页的自动无障碍扫描；只读 dist，不发网络请求。
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { JSDOM } from 'jsdom'
import axe from 'axe-core'
import { USAP0_P04_ROUTES } from './usap0-p04-pages.mjs'

const siteRoot = join(dirname(fileURLToPath(import.meta.url)), '..')
const serious = []
let totalViolations = 0

for (const route of USAP0_P04_ROUTES) {
  const file = join(siteRoot, 'dist', route === '/' ? 'index.html' : `${route.slice(1)}/index.html`)
  const html = readFileSync(file, 'utf8')
  const dom = new JSDOM(html, { url: `https://tdca.com.cn${route}`, runScripts: 'outside-only', pretendToBeVisual: true })
  try {
    dom.window.eval(axe.source)
    const result = await dom.window.axe.run(dom.window.document, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
    })
    totalViolations += result.violations.length
    const blocking = result.violations.filter((row) => row.impact === 'serious' || row.impact === 'critical')
    console.log(`A11Y ${route}: serious/critical=${blocking.length}; all=${result.violations.length}; incomplete=${result.incomplete.length}`)
    for (const row of blocking) {
      serious.push(`${route} ${row.id} (${row.impact}): ${row.help} :: ${row.nodes.map((node) => node.target.join(' ')).join(', ')}`)
    }
  } finally {
    dom.window.close()
  }
}

if (serious.length) {
  console.error(`P0 直出页严重／致命无障碍问题 ${serious.length} 项：\n${serious.join('\n')}`)
  process.exit(1)
}
console.log(`USAP3 P1-2：P0 直出页 ${USAP0_P04_ROUTES.length}/10 严重／致命问题 0；其他等级 ${totalViolations} 项另留观察，不冒称全等级清零。`)
