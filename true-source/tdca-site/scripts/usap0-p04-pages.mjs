// USAP0-001 / P0-4：十条既有路由的公开静态说明真源。
// 只描述既有页面能力与登录边界；不新增路由，不写入任何私域记录。
export const USAP0_P04_PAGES = [
  {
    route: '/', mode: 'guide',
    who: '任何匿名访客都可阅读首页公开说明并选择任务。',
    next: '第一次使用先看新手指引；也可直接选择读制度、登记资产、接入智能体或验证存证。',
    login: '首页与任务入口无需登录；实际上传、本人确认登记和查看私域记录时须按目标页要求登录。',
    links: [{ to: '/start', label: '新手指引' }, { to: '/rules', label: '读制度' }, { to: '/verify', label: '验证存证' }],
  },
  {
    route: '/start', mode: 'guide',
    who: '初次了解站点的人类用户与智能体接入者均可匿名阅读。',
    next: '先读六步指引，再按任务进入登记资产、接入智能体或验证存证页面。',
    login: '指引与公开制度目录无需登录；走到素材上传、登记提交或本人记录操作时才须登录。',
    links: [{ to: '/use/agent', label: '登记资产' }, { to: '/channel', label: '接入智能体' }, { to: '/verify', label: '验证存证' }],
  },
  {
    route: '/about', mode: 'guide',
    who: '希望先理解站点规则、账本与信任边界的普通读者可匿名阅读。',
    next: '读完概念说明后进入新手指引，或直接查现行制度。',
    login: '本页公开介绍无需登录；本页不提供本人数据或业务提交。',
    links: [{ to: '/start', label: '新手指引' }, { to: '/rules', label: '现行制度' }],
  },
  {
    route: '/docs', mode: 'guide',
    who: '需要查制度、白皮书、论文、说明、帮助或操作指引的读者可匿名使用。',
    next: '先选文档族，再打开具体件；查现行制度可从条例族文档进入。',
    login: '公开件索引与公开正文无需登录；其他页面的本人提交和私域记录仍须登录。',
    links: [{ to: '/docs/regulation', label: '条例族文档' }, { to: '/docs/help', label: '帮助族文档' }, { to: '/docs/ops-guides', label: '操作指引' }],
  },
  {
    route: '/help', mode: 'guide',
    who: '遇到查找、理解或操作问题的访客可匿名阅读公开帮助。',
    next: '先看帮助族公开件；刚接触站点可回到新手指引按任务操作。',
    login: '公开帮助与联系说明无需登录；不得在此页读取或提交本人私域信息。',
    links: [{ to: '/docs/help', label: '帮助族文档' }, { to: '/start', label: '新手指引' }],
  },
  {
    route: '/channel', mode: 'guide',
    who: '准备了解或办理智能体接入的用户与运维人员可匿名阅读公开流程。',
    next: '先读登记前置与六步硬序，再进入登记与存证频道查看对应入口。',
    login: '公开流程与入口说明无需登录；实际登记、授权和本人操作按目标页要求登录。',
    links: [{ to: '/channel/registry', label: '登记与存证频道' }, { to: '/start', label: '新手指引' }],
  },
  {
    route: '/verify', mode: 'guide',
    who: '任何需要核对公开账本、机验徽章或形式化清单的访客均可匿名使用。',
    next: '依次完成三件自查；需要继续查公开登记记录时进入登记查询。',
    login: '三件自查与公开登记查询无需登录；本页不展示本人私域记录。',
    links: [{ to: '/registrations', label: '登记查询' }, { to: '/audit', label: '审计透明' }],
  },
  {
    route: '/use/upload', mode: 'full', metaSource: 'page-meta',
    preconditions: [
      '准备一件素材原件；文档、数据、图像、音频、压缩包等常见类型可按实时页提示选择。',
      '匿名访客只能阅读公开说明；上传文件与查看本人上传结果须先登录 DID。',
      '同一件重复上传不会重复收；实际收件编号、哈希、大小、归属和时间以登录后的实时返回为准。',
    ],
    steps: ['启用浏览器脚本并登录，选择一件文件。', '在实时页点击上传，等待站点返回结果。', '记下哈希作为收件凭据，再决定是否继续代办登记。'],
    boundaries: ['无脚本静态页不接收文件，也不生成上传结果；本段不是上传回执。'],
    who: '需要把一件素材原件交给站方的已登录用户；匿名访客可先看办理说明。',
    next: '启用脚本并登录后使用本页实时表单；上传成功后再进入代办登记。',
    login: '选择文件后的上传、收件结果和后续本人操作须登录；静态公开说明无需登录。',
    links: [{ to: '/auth', label: '前往登录' }, { to: '/use/agent', label: '代办登记入口' }],
  },
  {
    route: '/use/agent', mode: 'full', metaSource: 'page-meta',
    preconditions: [
      '准备素材原件；可在本页实时表单直接收件，也可先从交素材页上传。',
      '登记四要件中的文件、权利人、完成时间与来源谱系须如实填写；只给链接而不交文件会被退回。',
      '草稿只在浏览器本地，未由本人显式确认前不落库、不出登记号。',
    ],
    steps: ['收件：上传素材并核对返回信息。', '只问缺项：补齐登记所需字段。', '出草稿：先检查人读稿与机读稿。', '本人确认：在登录态下显式勾选并点击确认。', '出号：确认后才可提交登记并取得实时返回的登记号。'],
    boundaries: [
      '机器人只问缺项、出草稿，不代签、不代判、不对外承诺。',
      '登记出号面标注 SIMULATED；不声称已获版权或已受法律保护。',
      '无脚本静态页不接收文件或登记信息，不生成草稿、确认状态或登记号。',
    ],
    who: '需要在本人确认下完成登记流程的已登录用户；匿名访客可阅读流程和边界。',
    next: '启用脚本并登录后在本页收件，或先进入交素材页；草稿检查无误后才由本人确认。',
    login: '上传、查询收件、本人确认和登记提交须登录；静态流程说明无需登录。',
    links: [{ to: '/auth', label: '前往登录' }, { to: '/use/upload', label: '交素材页' }],
  },
  {
    route: '/delegation', mode: 'full', metaSource: 'existing-head',
    preconditions: [
      '匿名来访仅见公开说明与登录引导；本人条件卡、授权关系和历史记录不在公网匿名展示。',
      '查看和维护本人条件卡、建立或撤销代理关系、发起条件判读，均须先登录。',
    ],
    steps: ['登录后按“我有、我界、我愿”三栏维护本人条件卡。', '建立代理关系后，选择本人条件卡并填写判读事项。', '查看基于在册条文的判读结果；需要停止代办时使用一键撤销。'],
    boundaries: [
      '智能体默认只代读你的条件卡并查在册条文、给出一句判读；责任主体是你，代理不等于担责。',
      '未经授权、无执行令牌不得代办；授权与执行令牌齐备时方可扩展代办。',
      '判读只引在册条文原文；无对应条文时如实回答；判读结果仅供参考，最终判断与责任由本人承担。',
      '无脚本静态页不读取条件卡、不发起判读、不建立或撤销授权。',
    ],
    who: '希望了解智能体条件判读入口的访客可匿名阅读；本人条件卡与代理操作仅供已登录用户。',
    next: '先阅读公开边界，再登录并返回本页维护条件卡、建立代理关系或发起判读。',
    login: '条件卡、代理状态、判读、撤销及本人历史记录全部须登录；静态页只载公开说明。',
    links: [{ to: '/auth', label: '前往登录' }, { to: '/start', label: '新手指引' }],
  },
]

export const USAP0_P04_ROUTES = USAP0_P04_PAGES.map((page) => page.route)

const esc = (value) => String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const escAttr = (value) => esc(value).replace(/"/g, '&quot;')

function renderLinks(links = []) {
  if (!links.length) return ''
  return `<p>可用入口：${links.map((link) => `<a href="${escAttr(link.to)}">${esc(link.label)}</a>`).join(' ｜ ')}</p>`
}

export function renderGuidance(page) {
  return [
    '<section class="usap0-p04-guidance" data-usap0-p04="001">',
    '<h2>谁可用、下一步与登录边界</h2>',
    `<p data-usap0-p04-answer="who"><strong>谁可用：</strong>${esc(page.who)}</p>`,
    `<p data-usap0-p04-answer="next"><strong>下一步：</strong>${esc(page.next)}</p>`,
    renderLinks(page.links),
    `<p data-usap0-p04-answer="login"><strong>哪些须登录：</strong>${esc(page.login)}</p>`,
    '</section>',
  ].filter(Boolean).join('\n')
}

export function renderFullStatic(page, title, purpose) {
  const parts = [
    '<div id="usap0-p04-static-page" data-usap0-p04-page="001">',
    '<article>',
    `<h1>${esc(title)}</h1>`,
    `<p class="shell52-purpose" data-usap0-p04-answer="purpose"><strong>用途：</strong>${esc(purpose)}</p>`,
    '<section><h2>前置条件与公开说明</h2>',
    `<ul>${page.preconditions.map((item) => `<li>${esc(item)}</li>`).join('')}</ul></section>`,
    `<section><h2>办理顺序</h2><ol>${page.steps.map((item) => `<li>${esc(item)}</li>`).join('')}</ol></section>`,
    `<section><h2>公开边界</h2><ul>${page.boundaries.map((item) => `<li>${esc(item)}</li>`).join('')}</ul></section>`,
    renderGuidance(page),
    '<footer><p>本页为构建期静态公开说明；无脚本时不接收输入、不提交业务、不展示本人数据。运行时表单、处理结果和登录后记录以实时页为准。</p></footer>',
    '</article>',
    '</div>',
  ]
  return parts.join('\n')
}
