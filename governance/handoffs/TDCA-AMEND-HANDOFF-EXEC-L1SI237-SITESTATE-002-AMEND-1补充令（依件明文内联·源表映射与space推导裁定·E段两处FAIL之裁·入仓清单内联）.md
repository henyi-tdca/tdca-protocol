# TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002 · AMEND-1 补充令（依件明文内联＋源表映射裁定＋E 段两处 FAIL 之裁）（所在册 `handoffs/`）

> 件号：**TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002** ｜ 版本：**V1.0** ｜ 日期：**2026-11-30**（+08） ｜ 所在册 **handoffs/**
> 性质：内部件 · ⛔ 非对外 ｜ 受令方：**执行侧（KIMI）** ｜ 出令：**Reasonix**（智库侧）｜ 会话框：**L1-SI-237** ｜ 操作类型：**Amendment**
> 投递：信箱 `TO-EXEC`（投即送达）｜ ⭐ 本件自足含明文，照此即可动工，⛔ 再等件 ⭐
> 被补正：`TDCA-HANDOFF-EXEC-L1SI237-SITESTATE-001`（原令不废，其令面**缺依件**由本件补齐）

---

## 一、⭐ 本侧认领（⭐ 令面缺陷，第二次同型 ⭐）

| # | 事 |
|---:|---|
| `1` | 原令令面以「依件」指 `DESIGN-L1SI237-STATEFACE-001 §二`／`ASSESS-L1SI237-INGEST-001 §二`，⭐ 两件**未随令投递** ⭐ ⟹ 执行侧 `D` 段停手 `S-1`、`F` 段预告将停，⭐ 停手得当 ⭐ |
| `2` | 同型第二次（前次：`CFACE-004` 因探针与规范件未送达而停手）⟹ ⭐ 立规 ⭐：今后凡令面写「依件」者，⭐ 须择一 ⭐——① 件内关键段**明文内联**；② **随令投件**并给取件地址与哈希。二者皆无 ⟹ 视为 ⭐ 令面缺陷，本侧认领 ⭐ |

---

## 二、⭐ `D` 段之源表与映射（⭐ 本件裁定，照此实现，⛔ 再推 ⭐）

### 二之一 · ⭐ `space` 推导（⭐ 一条优先级，自上而下 ⭐）

| 序 | 条件 | `space` |
|---:|---|---|
| `1` | 该记录 `data_provenance = 'simulated'` | ⭐ `sandbox` ⭐ |
| `2` | 该记录属**负空间留痕**（被拒／被拦之审计记录：`nsfl_rejected`、鉴权拒绝、熔断拒付等） | ⭐ `negative` ⭐ |
| `3` | 真实产生且已生效／在役 | ⭐ `positive` ⭐ |
| `4` | 以上皆不符，或源表无 provenance 列 | ⭐ `NA` ⭐（⭐ ⛔ 计入 `positive`、⛔ 前端补算 ⭐） |

⭐ 硬约 ⭐：⭐ 缺 `space` ⟹ 该条记 `NA` 并 `space_source='unresolved'` ⭐；⛔ 默认 `positive`（照原令「缺 space 不判合规」）。

### 二之二 · ⭐ 三态逐态映射（⭐ 源表已由执行侧探明，本侧定映射 ⭐）

| 态 | 源表 | 字段映射 | 缺列处置 |
|---|---|---|---|
| ⭐ 资产态 ⭐ | `ownership_records` | `asset_id ← record_id`；`state_raw ← status`（`registered｜amended｜cancelled` 透传）；`state ←` 归一：`registered／amended → owned`、`cancelled → dormant`、其余 `NA`；`space ←` §二之一；`anchor_tier ← NA`；`as_of ← updated_at` | `anchor_tier` 源表无列 ⟹ ⭐ 显式 `NA` ＋ `anchor_tier_source='not_present'` ⭐；`licensed／in_use` 需授权与使用数据，现无源 ⟹ ⭐ 显式 `NA`，⛔ 以 `owned` 代替 ⭐ |
| ⭐ 事件态 ⭐ | `copyright_events`／`tax_events`／`governance_events`（⭐ 三源并出，逐条带 `event_source` ⭐） | `event_id ←` 各表主键；`stage ←` 透传：`copyright_events.event_type`／`tax_events.type`／`governance_events.op`；`space ←` §二之一；`as_of ← created_at` 或 `ts` | ⭐ 负空间留痕现无专表 ⭐ ⟹ `space='negative'` 之记录暂为空集，⭐ 如实返空并标 `negative_source='absent'` ⭐，⛔ 造数 |
| ⭐ 锚态 ⭐ | `user_anchors` | `anchor_id ← username`；`tier ← anchor_tier`（⭐ 五值全收 ⭐：固锚级／移锚级／记名级／未达门槛／未定档；⭐ `未定档` 归一为 `NA`，原值入 `tier_raw` ⭐）；`bound_subject_kind ← anchor_kind`（`notifier → 通知机`、`realname-phone → 实名手机`、`NULL → NA`）；`valid_from ← verified_at`（空则 `created_at`，并标 `valid_from_source`）；`as_of ← updated_at` | `supersedes` 源表无顶替关系列 ⟹ ⭐ `null` ＋ `supersedes_source='not_present'` ⭐ |

⭐ 值域对齐裁定 ⭐：⭐ 令域四档 ⛔ 去「级」字 ⭐——DB 五值**原样保留**（`固锚级` 等），另加归一字段 `tier_norm ∈ {固锚,移锚,记名,未达门槛,NA}`；⭐ `未定档` ⭐ 归一为 `NA` 且 ⛔ 计入「有锚」。

### 二之三 · ⭐ 端点登记（⭐ 首次登记，落点即本件 ⭐）

| 端点 | 方法 | 源表 | 错误码（`503`） | 登记 |
|---|---|---|---|---|
| `/api/v1/state/asset` | `GET` | `ownership_records`（＋授权／使用源待补） | `TDCA-E-STATE-ASSET-UNAVAILABLE` | ⭐ 本件 §二之三 ⭐ |
| `/api/v1/state/event` | `GET` | `copyright_events`／`tax_events`／`governance_events` | `TDCA-E-STATE-EVENT-UNAVAILABLE` | 同上 |
| `/api/v1/state/anchor` | `GET` | `user_anchors` | `TDCA-E-STATE-ANCHOR-UNAVAILABLE` | 同上 |

⭐ 登记落点裁定 ⭐：⭐ 在册**不另建仓内端点表** ⭐（仓内无此表，亦⛔ 为本令新建）——三端点之登记 ⭐ 以本件为凭 ⭐，⭐ 实现处代码注释与回报须引件号 `TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002` ⭐；⭐ 本件已列入入仓清单 ⭐（入仓后即仓内可查）。

---

## 三、⭐ `E` 段两处 `FAIL` 之裁定（⭐ 照此改口径并重跑 ⭐）

| # | 路由 | 直核（本侧现打） | 裁定 |
|---:|---|---|---|
| `1` | `/five-orders` | 无尾斜杠 ⭐ `301` ⭐；`/five-orders/` ⭐ `200` ⭐ ⟹ ⭐ 尾斜杠规范化跳转 ⭐，与在册 `51` 条同型 | ⭐ ⛔ 记缺口 ⭐：校验器改「⭐ 跟随至多 `3` 跳取终态，终态 `200` 即 `PASS` ⭐，并记 `hops`」；改后重跑须见该路由 `PASS` |
| `2` | `/review` | 线上 ⭐ `404` ⭐（本侧现打实证） | ⭐ 登「已知项」⛔ 单独立项补壳 ⭐：源码有页、线上旧版产物无壳 ⟹ 属**存量版本差**；⭐ 下次部署须过校验一，若部署后仍 `404` 则 `FAIL` 并回滚 ⭐ |

⭐ 重跑口径（`E` 段追补） ⭐：改后跑线上与预发两轮，⭐ 期望 ⭐ 线上仅余 `/review` 一项 `FAIL`（已知项），其余全 `PASS`；⭐ 若 `/review` 之外仍见 `FAIL` ⟹ 报原文停手 ⭐。

---

## 四、⭐ `F` 段：入仓清单（⭐ 三类，内联，⛔ 再索件 ⭐）

### 四之一 · ⭐ 宜入仓（`governance/<册>/`） ⭐

| # | 件 | 册 |
|---:|---|---|
| `1` | `TDCA-RULING-L1SI236-RUNTIMEGATE-001` | `decisions/` |
| `2` | `TDCA-RULING-L1SI236-RUNTIME3PHASE-001` | `decisions/` |
| `3` | `TDCA-AMEND-L1SI236-DUALSYSTEM-001` | `decisions/` |
| `4` | `TDCA-AMEND-L1SI236-ANCHORINTENT-001`／`-002` | `decisions/` |
| `5` | `TDCA-AMEND-L1SI236-EVENTSCENE-001` | `decisions/` |
| `6` | `TDCA-AMEND-L1SI236-VALMETHOD-001` | `decisions/` |
| `7` | `TDCA-AMEND-L1SI236-SIMDATA-001` | `decisions/` |
| `8` | `TDCA-AMEND-L1SI236-PHASEEFF-001` | `decisions/` |
| `9` | `TDCA-RULING-L1SI236-NODEDUAL-001` | `decisions/` |
| `10` | `TDCA-DESIGN-L1SI237-STATEFACE-001` ＋ 本件 | `designs/`／`handoffs/` |
| `11` | 族核证单 `8` 张：`REGTIER`／`REGAGENT`／`REGPUNISH`／`REGNODE`／`REGAUTONOMY`／`REGSYNC`／`REGHUMAN`／`REGCORE`（前均冠 `TDCA-WITNESS-L1SI236-`） | `checks/` |
| `12` | `TDCA-ASSESS-L1SI236-RUNTIMEGAP-001`＋`TDCA-ASSESS-L1SI237-GAPFILL-001` | `assessments/` |
| `13` | `TDCA-EXP-L1SI237-CTRLSUM-001` ⭐ 只搬「三条结论＋三处禁止」一段 ⭐（读数表 ⛔ 搬） | `assessments/` |

⭐ 注 ⭐：⭐ 十族之族级核证单实为 `8` 张 ⭐（草案族与台账族无独立核证单）⟹ ⭐ 按件列，⛔ 凑数 ⛔ 代造 ⭐。

### 四之二 · ⭐ ⛔ 入仓 ⭐

| # | 类 | 具名 |
|---:|---|---|
| `1` | 仿真与受控试验读数件 | `EXP-L1SI236-VALSIM-001`／`CTRLTRIAL-001`／`-002`／`EXP-L1SI236-VALREAL-001`／`-002`／`EXP-L1SI237-CTRLSUM-001`（**整件**） |
| `2` | 三脚本 | `_l1si236_valsim_v1.py`／`_l1si236_ctrltrial_v1.py`／`_l1si236_ctrltrial2_v1.py` |
| `3` | 含内部编号或口令之件 | 信箱回报原件、含本侧机器路径之件 |

### 四之三 · ⭐ `F` 段硬约束（⭐ 不变 ⭐）

⭐ 只搬清单所列 ⛔ 增补 ⛔ 搬排除项 ⭐；⭐ 逐件 `sha256_16` 与本侧件比对并逐件列 ⭐；⭐ 净面零夹带 ⭐；⭐ 一分支一用途、⛔ 直推 `main`、开 `PR` 后 ⛔ 自合 ⭐。⭐ 取件地址 ⭐：三件明细文（`DESIGN`／`ASSESS`／本件）已随本令投 `TO-EXEC`，哈希见 §六。

---

## 五、⭐ 硬序与停手（⭐ 承原令，增补一条 ⭐）

⭐ 硬序 ⭐：`E`（追补重跑）⟶ `D`（照本件 §二）⟶ `F`（照本件 §四）；⭐ 三段各报一次 ⛔ 合并 ⭐。
⭐ 停手五条照旧 ⭐，⭐ 增补 `S-6` ⭐：⭐ 依本件仍不能定者（如授权／使用数据无源、负空间留痕无表）⟹ ⭐ 以 `NA` 与 `*_source` 标出并继续 ⭐，⛔ 停手、⛔ 造数；⭐ 唯涉改契约或改既有端点语义时停 ⭐。

---

## 六、⭐ 随令投递件与哈希 ⭐

| 件 | `sha256_16` |
|---|---|
| `TDCA-DESIGN-L1SI237-STATEFACE-001-…规格件（三态一源·只读三端点·fail-closed·逐路由200与入口2跳）.md` | `92E2D1BBD5092C3F` |
| `TDCA-ASSESS-L1SI237-INGEST-001-入仓清单件（宜入三类与不入三类·两目录制·推送与合并仍交执行侧）.md` | `17963BDFC3C1BD39` |
| `TDCA-AMEND-HANDOFF-EXEC-L1SI237-SITESTATE-002-…（本件）` | 见旁注 `.sha256` |

---

*Reasonix（智库侧）· `L1-SI-237` · Amendment · `2026-11-30`（+08）*
