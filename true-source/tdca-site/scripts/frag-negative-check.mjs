// 负样本验证（MAIL6-ACK-001 须办1·最终实现口径）：
// 禁则表＝ENDFIX-004 正典原样；净名豁免＝占位保护 + 检测器跳过 TDCA-PUB- 链内命中。
// ① 旧管线（无占位保护）跑源题名 → 应复现线上掉段题名；
// ② 新管线（占位保护）跑源题名 → 应得全值题名（与文档页题名一致）；
// ③ TITLE_FRAGMENTATION 检测器：旧管线语义下应报 1 处（创世区块件），新管线（净名链豁免）应报 0 处。
const SRC = 'TDCA-PUB-NCA-GENESIS-EVID-001-官方可信认知资产·创世区块完整证据（三块·算法·签批·自验）-对外版'
const SRC2 = 'TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）'
const FORBIDDEN = [/\bCOP-\d+\b/gi, /\bGSEQ[\s-]?\d{2,6}\b/g, /\bL1SI[\s-]?\d{2,4}\b/g, /\bNCA-[A-Z0-9][A-Z0-9-]*[A-Z0-9]\b/g,
  /(^|[^A-Z0-9])A-\d+(?![0-9])/g, /\bT-\d{3}\b/g, /base_protocol/gi,
  /\bTDCA-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}\b/g, /\bPUB-CORPUS-\d+\b/g]
const PUBLIC_NAME_RE = /\bTDCA-PUB-[A-Z0-9]+(?:-[A-Z0-9]+)*\b/g
const norm = (s) => s.replace(/-{2,}/g, '-').replace(/\s{2,}/g, ' ').replace(/^[-\s·]+|[-\s·]+$/g, '').trim()
const stripOld = (s) => { let out = s; for (const re of FORBIDDEN) out = out.replace(re, ''); return norm(out) }
const stripNew = (s) => {
  let out = s; const saved = []
  out = out.replace(PUBLIC_NAME_RE, (m) => { saved.push(m); return `qxz${saved.length - 1}qxz` })
  for (const re of FORBIDDEN) out = out.replace(re, '')
  out = out.replace(/qxz(\d+)qxz/g, (_, i) => saved[+i])
  return norm(out)
}
const detect = (s, protect) => {
  const pubSpans = []
  if (protect) {
    PUBLIC_NAME_RE.lastIndex = 0
    let pm
    while ((pm = PUBLIC_NAME_RE.exec(s)) !== null) pubSpans.push([pm.index, pm.index + pm[0].length])
  }
  const hits = []
  for (const re of FORBIDDEN) {
    re.lastIndex = 0
    let fm
    while ((fm = re.exec(s)) !== null) {
      const i = fm.index
      const inPubSpan = pubSpans.some(([a, b]) => i >= a && i < b)
      if (!inPubSpan && i >= 2 && s[i - 1] === '-' && /[A-Z0-9]/.test(s[i - 2])) hits.push(`${s.slice(Math.max(0, i - 12), i + fm[0].length + 2)}`)
      if (fm.index === re.lastIndex) re.lastIndex++
    }
  }
  return hits
}
for (const [tag, s] of [['NCA件', SRC], ['CORPUS件', SRC2]]) {
  console.log(`— ${tag} —`)
  console.log('  ① 旧管线剥后：', stripOld(s))
  console.log('  ② 新管线剥后：', stripNew(s))
  console.log('  ③ 检测器(旧语义,不豁免净名)：', detect(s, false).length, '处', detect(s, false))
  console.log('  ③ 检测器(新语义,净名豁免)：', detect(s, true).length, '处')
}
