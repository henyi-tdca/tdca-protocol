# MAP-ADMISSION-ENFORCE-001 · `Admission`（N-3/N-2）↔ `enforce` 映射表（精化一期）

> 件号：**MAP-ADMISSION-ENFORCE-001** ｜ 版本：**V1.0** ｜ 日期：**2026-12-09**（+08）｜ 期别：精化一期（`-878` §`F` 路线图一期）
> 性质：**工程实证级 · ⛔ 非精化证明** ｜ 依据：`TDCA-HANDOFF-EXEC-L1SI246-REFINE-001` §`A`；`-878` §`F` `map_program` 骨架
> **件首边界注（照令写死）**：本件为**工程实证级**映射文档——逐项登记 Lean 形式化件（`lean-tdca/TDCA/Admission.lean`·`AdmPath.lean`）与 `core-go/pkg/enforce` 实现之间的对应与缺口；**⛔ 不构成数学精化证明**，不构成「软件实现已被形式化验证」之证据。对外引用须同时给出本句。
> **oracle 复现（BATCH-001 §C·路径②入仓）**：Lean 预言件已入仓为同目录 `oracle_admission_enforce.lean`（与断言器内嵌原义逐字一致）；第三方独立复现＝对该件直跑 `lake env lean oracle_admission_enforce.lean` 取 `#eval` 预言，期望值来源＝件内各 `#eval` 之 then 支字面量，生成法＝`assert_admission_enforce.py` 运行时读该件临时落盘执行（源与命令见该脚本头注）。

---

## 〇、总判定（先说缺口）

`core-go/pkg/enforce` **不是** N-3 七态状态机的实现——它是**无状态一次性门禁**（`EntryGate.Verify`：协议→场景→角色→调用数→NSFL 五分支判定，`enforce.go:87-141`）。无 `AdmState` 常量集、无转换函数、无状态存储。故本映射的性质以「近似／缺口」为主，「同构」仅出现在判定语义层（fail-closed 拒绝方向）。**缺口如实登记，不削足适履**（REFINE-001 停手 `S-3`）。

## 一、状态 ↔ 常量（`AdmState` 七态）

| `AdmState`（`Admission.lean`） | `enforce` 侧承载 | 映射性质 | 说明 |
|---|---|---|---|
| `unregistered` 未注册 | scene／role **不在** `SceneAllowList`/`RoleAllowList`（`enforce.go:59-60`） | 近似 | 每次请求自带声明，无登记态——「未注册」表现为声明不在表 |
| `registered` 已注册 | scene 在表 ∧ role 在表（判过 `:101`/`:110` 两分支） | 近似 | 一次性判定，无持久「已注册」态 |
| `certified` 已认证 | `NSFLBoundary` 非空（判过 `:128` 分支） | 近似 | 「证据在场」类比编译通过；⛔ 无哈希编译记录（见 §三） |
| `active` 活跃 | `Verify` 全分支通过 ⟹ `Status=PASS`（`:136-140`） | 近似 | 无持续活跃态，仅当次放行 |
| `degraded` 降级 | **缺口** | 缺口 | 无降级态 |
| `suspended` 暂停 | **缺口** | 缺口 | 无暂停态 |
| `fused` 熔断 | **缺口**（无 latch）；近似方向＝`Apply` 返回 error 供调用方熔断（`enforce.go:143-152`） | 缺口 | 熔断动作在调用方，不在门禁内 |

## 二、迁移 ↔ 转换函数＋审计事件（`AdmTrans` 十迁移）

| `AdmTrans` | `enforce` 侧承载 | 映射性质 |
|---|---|---|
| `reg`／`certify`／`activate`／`degrade`／`restore`／`suspend`／`resume`／`fuseAct`／`fuseDeg`／`fuseSus` | **缺口**——无转换函数、无状态迁移 | 缺口 |
| 迁移合法性判定（`AdmTrans_iff_AdmSucc` 封闭刻画） | `Verify` 分支判定序（protocol→scene→role→calls→nsfl，`:92-140`）；未过即 `REJECT`/`BLOCK` | 近似（判定语义同向：未列出者拒） |
| 审计事件 | `EnforceResult{Status,Reason,Checks}`＋error wrap（`ErrRejected` 等，`:22-24`） | 近似（当次结果对象，未上链） |

## 三、证据 ↔ 编译记录（`CompilePass`）

| Lean 侧 | `enforce` 侧承载 | 映射性质 |
|---|---|---|
| `CompilePass.pass : Bool`（`A2`：certified 必经编译） | `NSFLBoundary` 非空检查（fail-closed：空＝`BLOCK`，`:128-134`） | 近似 |
| `certified_requires_compile`（入 certified 必附 `pass=true` 证据） | 无证据项即拒（同 fail-closed 方向） | 近似（语义同向） |
| `transCompilePass`／`pathCompilePass`（证据随迁移／路径可提取） | **缺口**——无证据附载、无提取函数 | 缺口 |
| 编译记录哈希上链（NCA 方向） | **缺口**——`EnforceResult` 不落链 | 缺口（`pkg/nca` 有链机制，未接） |

## 四、不变量 ↔ 承载方式

| 不变量（Lean） | `enforce` 承载 | 映射性质 |
|---|---|---|
| `AdmTrans_iff_AdmSucc`（合法 ⟺ 判定真） | 五分支判定即合法面全集 | 近似 |
| `not_trans_unregistered_active`（未登记不可直达激活） | scene/role 不在表即拒（判序先 scene/role） | 近似（语义同向，见对照项 `DIRECT-DENY`） |
| `certified_requires_compile`（认证证据 false 不得激活） | NSFL 空即 `BLOCK`；注入特征即 `ErrInjectDetected`（`:76-80`） | 近似 |
| `degraded_out_only`／`suspended_out_only`（出边受限） | **缺口**（无状态即无出边概念） | 缺口 |
| `fused_terminal`（熔断终态） | **缺口**（见 §一） | 缺口 |
| `AdmPath` 路径级不变式（`path_into_certified_requires_compile`·入口段唯一） | **缺口**（无状态故无路径） | 缺口 |
| N-2：`admit` fail-closed（不达标即拒） | 各分支 `REJECT`/`BLOCK`，无「告警后放行」 | **同构**（判定语义） |
| N-2：`RootTier` 四级 × `requiredLevel` 单调 | `RoleAllowList` 二元（在表／不在表）；四级梯级与单调映射未实现 | 近似（粒度退化） |

## 五、Go 侧独有形式化锚（反向登记）

`axiom6.go` 三件套——`Verify`（f）／`AuditVerify`（f⁻·完备＋可靠）／`RightInverse`（g·右逆）——系公理 6 实例化（`TDCA-CORE-GO-AXIOM6-001`），Lean 侧 `Admission.lean` **无对应命题**：方向为 Go→Lean 缺口，二期／另案评估是否建 `AuditVerify` 对应形式化件。本件不擅立。

## 六、映射小结

| 映射性质 | 条数 |
|---|---:|
| 同构 | 1 |
| 近似 | 10 |
| 缺口 | 8（含七态中 2 态、十迁移全体、证据附载与上链、熔断 latch、路径级） |

**结论（工程实证级口径）**：`enforce` 与 `Admission` 在「fail-closed 拒绝方向」上语义同向，可作双向对照断言（见 `assert_admission_enforce.py` 十二对照项）；状态机本体、证据链、路径级不变量在 `core-go` **无承载**——上表缺口即二期以后之施工面，⛔ 以本表声称精化完成。

---

*执行侧（KIMI）· L1-SI-246 · 精化一期映射表 · 2026-12-09（+08）*
