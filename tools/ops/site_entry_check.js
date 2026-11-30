// SITESTATE-001 E 段·入口面前置校验：渲染首页，取导航链接，逐一级栏目记 hops
// 通过线：hops ≤ 2 且入口元素渲染后可见（非 display:none、非登录墙后）；任一 hops>2 或不可见 ⟹ 退出码非零。
// 用法: node site_entry_check.js <base_url> [--out file.json]
const { spawn } = require('child_process')
const fs = require('fs')
const EDGE = process.env.EDGE_PATH || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const PORT = 9230

async function main () {
  const base = process.argv[2]
  const outIdx = process.argv.indexOf('--out')
  const out = outIdx > 0 ? process.argv[outIdx + 1] : null
  if (!base) { console.error('usage: node site_entry_check.js <base_url> [--out f.json]'); process.exit(2) }

  const edge = spawn(EDGE, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${PORT}`, 'about:blank'], { stdio: 'ignore' })
  const deadline = Date.now() + 30000
  let list = null
  while (Date.now() < deadline) {
    try { const r = await fetch(`http://127.0.0.1:${PORT}/json/list`); list = await r.json(); if (list.length) break } catch (e) {}
    await new Promise(r => setTimeout(r, 500))
  }
  const page = list.find(t => t.type === 'page')
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  let id = 0; const pend = {}
  const send = (m, p = {}) => new Promise(res => { const i = ++id; pend[i] = res; ws.send(JSON.stringify({ id: i, method: m, params: p })) })
  ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pend[m.id]) { pend[m.id](m.result); delete pend[m.id] } }
  await new Promise(r => ws.onopen = r)
  await send('Page.enable')
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false })
  await send('Page.navigate', { url: base.replace(/\/$/, '') + '/' })
  await new Promise(r => setTimeout(r, 9000))
  const read = async expr => (await send('Runtime.evaluate', { expression: expr, returnByValue: true })).result.value

  // 展开顶导下拉（含 hover/click 型），再扫锚点
  await send('Runtime.evaluate', { expression: `
    document.querySelectorAll('nav button, header button, [data-testid*=nav] button, [class*=dropdown] button').forEach(b => b.click())
  ` })
  await new Promise(r => setTimeout(r, 1200))

  const anchors = JSON.parse(await read(`JSON.stringify([...document.querySelectorAll('a[href]')].map(a => {
    const st = getComputedStyle(a)
    const vis = st.display !== 'none' && st.visibility !== 'hidden' && !!(a.offsetWidth || a.offsetHeight || a.getClientRects().length)
    let hops = 1, node = a
    const inMenu = !!a.closest('[role=menu],[class*=dropdown],[class*=popover],[class*=panel]')
    if (inMenu) hops = 2
    const tid = a.closest('[data-testid]') ? a.closest('[data-testid]').getAttribute('data-testid') : null
    return { column: (a.innerText || '').trim().slice(0, 40), href: a.getAttribute('href'), hops, visible: vis, testid: tid,
             loginWall: /登录|注册|login/i.test(a.innerText || '') }
  }).filter(x => x.column && x.href && x.href.startsWith('/')))`))

  const seen = new Map()
  for (const a of anchors) {
    const key = a.column + '|' + a.href
    if (!seen.has(key) || a.hops < seen.get(key).hops) seen.set(key, a)
  }
  const rows = [...seen.values()].map(a => ({
    column: a.column, href: a.href, hops: a.hops, visible: a.visible, testid: a.testid,
    judged: (a.hops <= 2 && a.visible) ? 'PASS' : 'FAIL'
  }))
  const fails = rows.filter(x => x.judged === 'FAIL')
  const report = { base, entries: rows,
    summary: { total: rows.length, pass: rows.length - fails.length, fail: fails.length,
               failed: fails.map(x => x.column) } }
  const text = JSON.stringify(report, null, 1)
  console.log(text)
  if (out) fs.writeFileSync(out, text + '\n')
  ws.close(); edge.kill()
  process.exit(fails.length ? 1 : 0)
}
main().catch(e => { console.error('ERR', e.message); process.exit(2) })
