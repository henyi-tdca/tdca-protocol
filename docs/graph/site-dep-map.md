# TDCA 站面依赖图（site-dep-map）

> 件号：GLOBALVIEW-002 骨架落盘（DEPV4-001 B 段）｜版本：V1.0｜日期：2026-12-13（+08）
> 范围：只涉 演示／演练／实验室／商学院／注册／线索池／公开面 相关子图（⛔ 非全站）
> 口径：以仓内源码、`public/openapi.json`、线上 `robots.txt`/`sitemap.xml` 声明为限（S-1：未登录、未取线上运行态）
> 边类只用三类：引用／口径传递／数据链；传导性三态：已证实／待验证／不传导（不传导须给理由）

## 一、节点清单

### ① 路由（页面节点，一页一节点）

| 路由 | 页面组件 | 面 | 孤立判定 |
|---|---|---|---|
| `/demo` | `DemoPage`（src/pages/Demo.tsx） | 演示 | 非孤立：sitemap 收录；`/lab` 有回链语义（demo→lab 出边，入边无页内引用但 sitemap/robots 对外引用，不判孤立） |
| `/lab` | `LabPage`（src/pages/Lab.tsx） | 实验室／演练 | 非孤立：`/demo` 页尾「模拟演练区」链接直入 |
| `/market-sim` | `MarketSimPage` | 演练（市场模拟） | 非孤立：sitemap 收录（入边未逐项核，经站点导航可达） |
| `/sandbox` | `SandboxPage` | 演练（沙盒申请） | 同上 |
| `/academy` | `AcademyPage` | 商学院 | 非孤立：sitemap 收录 |
| `/academy/outline` | `AcademyOutlinePage` | 商学院 | 非孤立：`/academy` 页内互链 |
| `/register` | `RegisterPage`（src/pages/Register.tsx） | 注册 | 非孤立：TopNav 可达 |
| `/registrations` | `RegistrationsPage` | 注册（公开登记只读） | 非孤立：TopNav 可达 |
| `/auth` | `AuthLogin`（AuthPage） | 注册／登录 | 非孤立：`/register` 页内「去登录」链接直入 |
| `/studio` | `StudioPage`（RequireAuth 登录墙） | 注册后邻接（作业面，含 gate 查询） | 非孤立：`/register` 成功即跳 `/me` 域，工作室在册 |
| `/public-face` | `PublicFacePage` | 公开面 | 非孤立：sitemap 收录 |
| `/announcements` | `AnnouncementsPage` | 公开面（公告栏） | 非孤立：sitemap 收录 |
| `/verify` | `VerifyPage` | 公开面 | 非孤立：`/public-face` 可看栏逐条引用 |
| `/status` | `StatusPage` | 公开面 | 非孤立：TopNav 引用（组件级入边已证实） |
| `/help` | `HelpPage` | 公开面 | 非孤立：TopNav 引用（组件级入边已证实） |
| 线索池 | —— | 线索池 | **仓内无对应路由、无对应数据表**（全仓 grep「线索池」零命中；gateway/models.py 54 表无 lead/clue 类）→ 如实报：本仓扫不到线索池面，未另裁 |

sitemap 实测 69 路（`https://tdca.com.cn/sitemap.xml`，2026-12-13 核）；openapi 现 21 条。范围内未扫路由（如 `/me` 系、`/channel` 系、`/docs` 系）见末节「未扫面」。

### ② 端点节点

已登记（openapi.json 21 条，范围内相关）：
`/api/v1/knowledge/terms`、`/api/v1/announcements/list`、`/api/v1/audit/nca/{nca_id}`、`/api/v1/audit/nca/{nca_id}/recalc`、`/api/v1/audit/ledger-public`、`/api/v1/audit/chain-public`、`/api/v1/health`、`/api/v1/sandbox/sea-status`、`/api/v1/three-state/sandbox`、`/api/v1/three-state/negative-space`、`/api/v1/assets/five-orders`、`/api/v1/library/*`、`/api/public/docs/*`、`/api/site/error-reports(count)`

未登记但前端在用（范围内，另列）：
| 端点 | 前端调用方 | 读写 |
|---|---|---|
| `POST /api/v1/auth/register` | RegisterPage | 写（users 表＋NCA 落链） |
| `POST /api/v1/auth/login` | AuthLogin | 写（sessions） |
| `/api/public/registrations`、`/{id}`、`/{id}/evidence` | RegistrationsPage | 只读 |
| `GET /api/v1/agent-channel/gate/{regNo}` | StudioPage | 只读（fail-closed） |
| `/api/v1/market-sim/chains`、`POST /api/v1/market-sim/chain` | MarketSimPage | 读＋写 |
| `/api/v1/regulations/index` | MarketSimPage | 只读 |
| `/api/v1/me/dashboard` | SandboxPage | 登录读 |
| `POST /api/v1/sandbox/apply` | SandboxPage | 写 |

### ③ 页面组件节点（范围内引用到的共享件）

`PageShell`（全页面壳）、`SimulatedBadge`（demo/lab/academy 模拟标注）、`TermGuard`（academy 术语护栏）、`StudioCreateWizard`（B-2 新建三步向导，挂 StudioPage）、`AnchorSelectSection`（IdentityMark，注册锚选）、`LifecycleDashboard`（4 子件）、`TopologyEngine`、`register-contract` lib（缔约协议文本）、`useApi`/`useApiGet`/`client` lib（取数与水印校验）

### ④ 数据表／存储面节点（gateway `db/models.py`，范围内相关；全量 54 表）

| 表 | 含业务数据 | 关联 |
|---|---|---|
| `users` | 是 | 注册 |
| `sessions` | 是 | 登录态（2h；前端 sessionStorage 关窗即焚） |
| `user_identities` | 是 | 注册身份 |
| `user_anchors` | 是 | 注册锚定 |
| `terms_registry` | 是 | 学院 G-1 术语基线 |
| `announcements` | 是 | 公告栏 |
| `nca_chain` | 是 | 注册存证／公开审计面 |
| `market_sim_runs` | 是 | market-sim 演练 |
| `sandbox_applications`/`sandbox_states` | 是 | 沙盒演练 |
| `ownership_records`（OR-G7-%） | 是 | /api/public/registrations 数据源 |
| `site_agent_registry`＋`site_agent_*`（8 表） | 是 | 协作协议面（agent-channel 登记／凭证／令牌／保证金／保单／理赔／准入／授权／分级） |
| 演示／实验室页 | 否 | Demo/Lab 纯页内 useState，⛔ localStorage、⛔ 接口、⛔ 后端写入（源码水印逐字） |

### ⑤ 对外声明节点

`public/openapi.json`（21 条只读声明）、线上 `robots.txt`（ROBOTS-005 口径，逐条放只读面）、`sitemap.xml`（69 路）、公告流（kimi-ops `announcements/list`，最近 AN-8536570ad9／AN-3cc1326857）、`/help`、`/public-face` 三栏清单

### ⑥ 协作协议面节点

`/channel` 路由组（portal/agents/registry/market/tools/my/register 七路）、agent-channel API 族（登记与 gate）、机机面 agent_card（RegisterPage 制度锚点：人机面／机机面凭证不互换）、注册写端频控（每 IP 每小时 5 次，429；前端文案声明，后端同守——后端常量未在本次范围内逐字核，传导性待验证）

### ⑦ 人员组织面节点

范围内页面所见：**未指定**（无值守人／签批人／受理人字段）。HUF 签批面在 `/governance`，不在本范围 → 未扫。

## 二、边清单（A → B ｜边类｜一句因｜传导性）

### 路由 → 端点（引用）

- `/academy → GET /api/v1/knowledge/terms`｜引用｜页内 useApiGet 唯一取数｜已证实
- `/announcements → /api/v1/announcements/list`｜引用｜公告栏取数｜已证实
- `/registrations → /api/public/registrations(+详情+证据包)`｜引用｜列表/详情/证据三包｜已证实
- `/registrations → /api/v1/library/families`｜引用｜族下拉唯一数据源（CANON-SLASH-001 T-2）｜已证实
- `/register → POST /api/v1/auth/register`｜引用｜提交即缔约注册｜已证实
- `/auth → POST /api/v1/auth/login`｜引用｜签发 TDCA-SES｜已证实
- `/sandbox → /api/v1/sandbox/sea-status`｜引用｜沙盒可行域快照｜已证实
- `/sandbox → /api/v1/me/dashboard + POST /api/v1/sandbox/apply`｜引用｜我的申请＋提交申请｜已证实
- `/market-sim → /api/v1/regulations/index + /api/v1/market-sim/*`｜引用｜指数取数＋演练跑链｜已证实
- `/studio → GET /api/v1/agent-channel/gate/{regNo}`｜引用｜登记号实况查询（fail-closed）｜已证实
- `/demo → （无端点）`｜——｜纯前端演示，零接口（源码水印）｜不传导（无后端边可传）
- `/lab → （无端点）`｜——｜纯页内状态，零接口零存储（源码水印）｜不传导（同上）
- `/public-face、/verify、/status、/help、/academy/outline → （无端点直调）`｜——｜公开面页为静态清单／互链页｜不传导（声明性内容，改文案不动数据）

### 端点 → 数据表（数据链）

- `POST /api/v1/auth/register → users + user_identities + user_anchors + nca_chain`｜数据链｜注册即缔约落存证（PageShell dataSource 声明）｜已证实（声明级）
- `POST /api/v1/auth/login → sessions`｜数据链｜会话签发｜已证实（声明级）
- `GET /api/v1/knowledge/terms → terms_registry`｜数据链｜G-1 基线注册表｜待验证（表归属按 models 名推断，未跑库）
- `/api/v1/announcements/list → announcements`｜数据链｜同名对应｜待验证（同上）
- `/api/public/registrations → ownership_records(OR-G7-%)`｜数据链｜SQL FROM 句直读｜已证实（源码级）
- `/api/v1/market-sim/* → market_sim_runs`｜数据链｜同名对应｜待验证（同上）
- `/api/v1/sandbox/apply → sandbox_applications`｜数据链｜同名对应｜待验证（同上）
- `/api/v1/agent-channel/gate/* → site_agent_registry(+site_agent_*)`｜数据链｜登记册查询｜待验证（同上）

### 页面 → 组件（引用）

- `/demo → SimulatedBadge`｜引用｜四块模拟逐块标注｜已证实
- `/lab → SimulatedBadge`｜引用｜五卡面＋S2 锚标注｜已证实
- `/academy → SimulatedBadge + TermGuard`｜引用｜基线标注＋术语护栏｜已证实
- `/register → AnchorSelectSection + register-contract`｜引用｜锚选＋协议逐字展示｜已证实
- `/register → /auth（页内「去登录」）`｜引用｜路由互链｜已证实
- `/register 成功 → /#/me`｜引用｜注册即登录跳私域（跨出本范围，记跨层出边）｜已证实
- `/demo → /lab（「模拟演练区（剧本演练段）」）`｜引用｜一句一链引至演练｜已证实
- `/studio → StudioCreateWizard + LifecycleDashboard + TopologyEngine`｜引用｜B-2 向导＋看板复用｜已证实

### 站面 → 制度件（口径传递，跨层边；DEPV4-001 B 段挂件号）

- `DemoPage → TDCA-HANDOFF-EXEC-L1SI175-B25-001（所在册 handoffs/）`｜口径传递｜源码制度水印「约束矩阵」逐字引用该件（册内已检得同名件）｜已证实
- `PublicFacePage → TDCA-HANDOFF-EXEC-L1SI206-MIGRATE-B3-001（所在册 handoffs/）`｜口径传递｜水印「约束矩阵」逐字引用（册内已检得同名件）｜已证实
- `RegisterPage B-1 示范件块 → TDCA-AMEND-L1SI252-UXWRITE-010（handoffs/）`｜口径传递｜示范件逐字呈现，照令不预填（册内已检得）｜已证实
- `LabPage/DemoPage（UXWRITE-010 本批改写） → TDCA-AMEND-L1SI252-UXWRITE-010（handoffs/）`｜口径传递｜禁词改写／保留标注／中点话术依据该令（册内已检得）｜已证实
- `public/openapi.json + 线上 robots.txt → TDCA-HANDOFF-EXEC-L1SI252-CHAINPUB-002（handoffs/）`｜口径传递｜chain-public 端点登记与 robots 逐条放行依据该令（册内已检得）｜已证实
- `线上 robots.txt → TDCA-HANDOFF-EXEC-L1SI251-ROBOTS-005（handoffs/）`｜口径传递｜robots 注记逐字引用该令（册内已检得）｜已证实
- `RegisterPage → TDCA-HANDOFF-KIMI-M4-REGISTER-001`｜口径传递｜水印「约束矩阵 §二.2 + ID92 + fail-closed」引用｜待验证（册位未检得：TO-EXEC 册 grep 无此件号，未另裁）
- `AcademyPage/StudioPage → FRAMEWORK-001（§四/§七/§8B.2）`｜口径传递｜水印引用框架件｜待验证（FRAMEWORK-001 为泛化引用，册位未确证）

### 对外声明 → 端点/路由（引用）

- `openapi.json → 21 条已登记端点`｜引用｜声明即契约（写入端点不在范围声明）｜已证实
- `robots.txt → 范围内 /api/v1/knowledge/terms、/api/v1/audit/*、/api/v1/sandbox/sea-status 等`｜引用｜ROBOTS-005 逐条放行只读面｜已证实
- `sitemap.xml → 范围内 14 路由`｜引用｜69 路收录｜已证实

## 三、本框（L1-SI-252）四条改动四列回填

| # | 动了什么 | 关联面逐项 | 等级 | 为何不改其余 |
|---|---|---|---|---|
| 1 | 禁词 19 处改写（/demo 4＋/lab 15）：`Demo.tsx`、`Lab.tsx` | 同批测试 `uxwrite010.test.tsx`（5 断言随之新增/修订）；构建产物 HTML 文案随 build 再生成（dist 不入仓） | 局部 | 全仓禁词机扫 src 0、live 0；其余页无命中可改 |
| 2 | 五卡面＋S2 模拟锚加「二期预留演示」角标：`Lab.tsx`（testid `lab-cards-phase2-badge`、`lab-s2-phase2-badge`） | 同批测试断言 2 条；角标为纯版式节点，无数据面 | 局部 | 令面范围仅 Lab 五卡面与 S2 锚；/demo 四块无此要求 |
| 3 | 「单号可回查」改零留存口径：`Demo.tsx`、`Lab.tsx` 单号句＋话术 6 处 | 同批测试断言；演练页「单号」不再指向存证回查语义 | 局部 | 机扫逗号话术 live 0、src 仅否定断言 1 处（uxwrite010.test.tsx:73，不动）；其余页无此话术 |
| 4 | 演练话术统一中点版：`Demo.tsx`、`Lab.tsx` | 同批测试断言；对外口径一致化（演示值≠真实） | 局部 | 中点版已在役两页统一；其余演练面（/market-sim、/sandbox）话术未在本次令面 |

> 四条均不动数据链（演示/演练页零接口零存储），传导止于页面文案与测试断言。

## 四、未扫面与原因（如实）

1. `/me` 私域系、`/channel` 通道系、`/docs` 文库系、`/ops` 运维系等路由与端点：不在本令「演示/演练/实验室/商学院/注册/线索池/公开面」范围（⛔ 全站一次做完）。
2. 端点 → 数据表归属中标注「待验证」者：未连库实测，仅按 models.py 表名对应推断（S-1 界限内）。
3. 线上运行态（真实 429 常量、运行中公告内容、端点实际响应字段）：以源码与 openapi/robots 声明为限。
4. 线索池面：仓内（站点＋gateway）零命中，未另裁。
5. 人员组织面（值守/签批/受理人）：范围页内所见均「未指定」；HUF 签批在 `/governance` 未扫。
6. 演算/审计公开面（ledger-public、nca-verify 等字段白名单细目）：STOCK-DIFF-002 已单令扫毕（回报 -959），本图不重复。
