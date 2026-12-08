# TDCA Formal Proof Engineering（Lean 4）

> **本文件为对外/入库版（public edition）**——已按披露口径脱敏：**零内部编号、零角色名、零内部件名、零凭据、零外部资源提及**。
> 内部完整记录版另行保存在研究侧，**不入库**。
> ⚠️ 表述纪律：本工程内**未完成机器验证**的命题，一律表述为「**已给出形式化陈述与证明尝试，机验待完成**」；⛔ 不得表述为「已形式化证明」。
> ⛔ **形式化边界注（照令写死，逐字一致）**：本仓形式化成果为**制度设计自洽性检验**：以 `Lean` 模型检验制度规则在抽象层之自洽与不变量；与 `core-go` 实现之间**无精化证明**，故不构成「软件实现已被形式化验证」之证据。对外引用须同时给出本句。

---

## 一、定位

本目录是 TDCA 形式化证明工程（Lean 4 + Mathlib）的源码与机验记录载体，覆盖：

- **抽象层**类型骨架与定理陈述（部分函数/重算比对模型）；
- **复合与保持性**（复合映射的定义域刻画、复合右逆、守卫保持）；
- **误差累积**（一致有界假设下的累积界）；
- **归纳步骨架**（层叠复合的右逆传递）；
- **场景形成机制的形式化子集**（可机验子集与业务层的两栏切分）。

**范围外（明示不做）**：本工程**不**声称任何制度层结论；不追求真逆（多对一映射的真逆不存在）；外部接口类命题不承诺时间表。

---

## 二、工程结构

```
lean-tdca/
├── lean-toolchain              # 工具链声明（跟随 Mathlib 钉定版本）
├── lakefile.lean               # Lake 包定义 + Mathlib 依赖
├── lake-manifest.json          # 依赖锁定清单（机验环境钉定值）
├── TDCA.lean                   # 库根模块（聚合子模块）
├── TDCA/
│   ├── Basic.lean              # 类型骨架：部分映射 / 校验谓词 / 构造性逆
│   ├── MetaInverse.lean        # 完备性 / 可靠性 / 反射广义逆（含红队定理）
│   ├── Compose.lean            # 复合：定义域刻画 / 复合右逆（兼容条件版与规范代表元版）/ 守卫保持
│   ├── EpsAdd.lean             # ε-可加性结构（建模假设与数学引理在类型层分离）
│   ├── Induction.lean          # 归纳步骨架（层叠复合）
│   ├── SceneEmergence.lean     # 场景形成机制可机验子集（两栏切分）
│   ├── Admission.lean          # N-3 制度准入状态机（七态）＋ N-2 信任根分级↔场景密级（零依赖）
│   ├── FailureRadius.lean      # N-1 失效半径有界性（信任链分支结构，零依赖）
│   ├── VersionAlignment.lean   # N-4 版本对齐 fail-closed（零依赖）
│   ├── DualAnchor.lean         # N-5 双锚一致性（格式锚＋效用锚，零依赖）
│   ├── NegativeSpace.lean      # N-6 负空间（底线）迁移不变量（零依赖）
│   └── FastSlow.lean           # N-7 快慢接口存在性（零依赖）
└── README.md                   # 本文件
```

## 三、命题对应

| 命题 | 内容 | 载体 | 状态 |
|---|---|---|---|
| **M-0** | 基例可审计性（校验完备） | `MetaInverse.M0_verify_complete` | ✅ 外部机验通过（抽象层） |
| **M-1** | 可靠性（校验通过 ⟹ 输出正确） | `MetaInverse.M1_verify_sound` | ✅ 外部机验通过（抽象层） |
| **M-2** | 反射广义逆存在（两条正则性公理） | `MetaInverse.M2_reflexive_inverse` + 红队定理 | ✅ 外部机验通过（抽象层） |
| **M-3** | 化合保持性子件：L2 / L3a / L3b / L4 / L5 | `Compose.*` / `EpsAdd.eps_accumulation` | ✅ 子件外部机验通过（**逐条附前提**）；⚠️ **主体仍在验证中** |
| **M-4** | 分形归纳主定理（归纳步骨架） | `Induction.M4_induction_step`（兼容条件版）等 4 条 | ⏳ **陈述已类型检查通过；证明未闭合**（`sorry` 保留）——**【已过期·见本行】**：主工程 `sorry` **0** 处（2026-09-14 实测）；M-4 已由 **`P7FiveAll`** 收口件闭合（义务 L7-a／L7-b／L7-c／L8 全闭合，证明器机验通过） |
| **M-8** | 场景形成机制形式化子集 | `SceneEmergence.*`（6 条定理） | ⏳ **证明尝试已给出，机验待完成** |
| **N-1** | 失效半径有界性（分支隔离／不全局重置／向下传导·向上隔离／既有记录不失效） | `FailureRadius.isolation` / `no_global_reset` / `downward_reaches` / `prior_records_survive` 等 | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job |
| **N-2** | 信任根分级 ↔ 场景密级（fail-closed 接入判定；放行集对密级向下封闭） | `Admission.requiredLevel_mono` / `admit_iff` / `admit_reject_high_low` / `admit_downward_closed` | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job |
| **N-3** | 制度准入状态机（七态：迁移刻画／非熔断态出边完备／熔断终态／降级·暂停出边受限） | `Admission.AdmTrans_iff_AdmSucc` / `AdmTrans_complete` / `fused_terminal` / `degraded_out_only` / `suspended_out_only` | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job |
| **N-4** | 版本对齐 fail-closed（失配 ⟹ 拒；不确定 ⟹ 拒；发布门＝版本门 ∧ 工件门同一根） | `VersionAlignment.deny_on_mismatch` / `deny_none_left` / `release_requires_both` 等 | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job |
| **N-5** | 双锚一致性（格式锚＋效用锚：分配效力 ⟺ 双锚齐备；可连不可分；双锚独立） | `DualAnchor.alloc_requires_both` / `connect_but_not_alloc` / `connect_not_sufficient` 等 | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job；⚠️ 接口层 SIMULATED，判 conditional |
| **N-6** | 负空间（底线）迁移不变量（底线只增不减／出处有落／签批留痕／再修订保持） | `NegativeSpace.baseline_mono` / `relocate_lands` / `migrate_signed` / `invariant_chain` | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job |
| **N-7** | 快慢接口存在性（异常上报与人类介入口子非空；缺口子 ⟹ 可被劫持；合法性分工非性能分工） | `FastSlow.report_channel_exists` / `human_channel_exists` / `gap_implies_hijack` 等 | ✅ 本机已机验（Lean 4.34.0-rc2，sorry=0）；CI 机验通道见 lean-verify.yml lean-tdca job；⚠️ 接口层 SIMULATED，判 conditional |

> **N 系统一限定（逐条适用）**：**(a)** 机验口径为**本机机验**（Lean 4.34.0-rc2，sorry=0），⛔ 不得表述为「CI 已机验」——CI 机验通道（lean-verify.yml `lean-tdca` job）落地中，以首跑结果为准；**(b)** 六件均为**零依赖件**（不 import Mathlib），模型假设与适用范围见各件头（A1–An／B1–Bn）；**(c)** 结论仅及抽象骨架层，制度层/工程层动态不在范围；**(d)** N-4／N-5／N-7 之接口层结论以显式假设承载、判 **conditional**（SIMULATED 现状下不可核），⛔ 不得以结构层证明冒充接口实况；**(e)** ⛔ 不标「绝对安全」。

**统一限定（逐条适用）**：**(a)** 全部结论**仅及抽象层**；**(b)** 每条**附前提**（兼容条件 / 构造性存在假设 / 建模假设「逐步误差一致有界」）；**(c)** ⛔ 不得概括为「M-3 / M-4 已证明」。

⚠️ **M-3 前置（建模假设）**：其中的累积界结论**依赖一个不可证的建模假设**（每步误差与深度无关的一致上界）。该假设**不是数学定理**；其经验支持**尚未取得**（需真实序列检验；前置条件未满足）。⛔ 不得将其表述为定理。

## 四、两栏切分（场景形成机制）

| 栏 | 内容 |
|---|---|
| **可机验（进证明器）** | 集合/定义层、值域与单调性、**见证方向**的涌现判据、合取导出、方向性判据 |
| **留业务 / 制度层（不进证明器）** | 阈值取值、意义锚定的本体论地位、效用来源语义、机制语义定性、**否定方向的不可判定性**、反馈系统的收敛性 —— ⛔ **不得以形式化名义使用** |

**⭐ 半判定性诚实边界**：该场景的候选集合**不可枚举/无界** ⟹ 「**不存在**候选」**不可有限步证否** → 本工程**只形式化「见证方向」**；相关充分性结论一律表述为「**（存在见证时）⟹ 结论**」，**引用时不得省略此限定**。

## 五、机验口径（双硬门禁）

1. `lake env lean <file>` **零 error**（逐文件）；
2. **`sorry` 计数**如实报告（**现存 0 处**——原载「5 处：复合件 1 + 归纳件 4」**【已过期·见本行】**，已于 2026-09-14 经 `P7FiveAll` 收口件全部闭合）——已清零后仍须如实标注机验范围（本机机验·CI 复跑）方得标已证；
3. 机验环境与依赖版本**一律以工程内 `lake-manifest.json` 实测钉定值为准**；
4. 全部文件 **LF（无 CR）**、**UTF-8 无 BOM**。

## 六、当前机验记录（外部机验）

| 轮次 | 范围 | 结果 |
|---|---|---|
| 1 | 类型骨架 + 完备性/可靠性/反射广义逆 + 红队 | ✅ 通过（零 error、`sorry` 0） |
| 2 | 新增 ε-可加性结构 + 复合件（首轮暴露陈述层类型缺陷，已修正） | ⚠️ 部分（修正后单件通过） |
| 3 | 修正复跑 | ⚠️ 复合件证明体仍报错（已补正） |
| 4 | **全量构建** | ✅ **通过**（`Build completed successfully (910 jobs)`，六个目标全部构建成功，逐文件 `lake env lean` 6/6 exit 0）；⚠️ `sorry` 5 处保留（**已过期·见本行**：2026-09-14 起主工程 sorry=0） |
| 5 | **M-8 场景形成机制 Lean 化 + 全件构建**（新增场景件，目标数 6 → 7） | ✅ **通过**（`Build completed successfully (911 jobs)`，**七个目标全部构建成功**；逐文件 `lake env lean` **7/7 exit 0**；M-8 组 **7/7 机验通过**）；⚠️ `sorry` **5 处**保留（**已过期·见本行**：2026-09-14 起主工程 sorry=0） |
| 6 | **脱敏版全件复跑**（注释层脱敏后回归） | ✅ **通过**（`exit 0 / error 0 / 911 jobs`；逐文件 **7/7 exit 0**；`sorry` **5 处**与上轮**逐条一致**，**已过期·见本行**：2026-09-14 起主工程 sorry=0）；⭐ 全部文件**实际重编译**（非缓存回放）⟹ **注释层脱敏不改变编译结果** |
| 7 | **补件后终版全件复跑** | ✅ **通过**（`exit 0 / error 0 / 911 jobs`；逐文件 **7/7 exit 0**）；⚠️ `sorry` **5 处**保留（**已过期·见本行**：2026-09-14 起主工程 sorry=0）—— **结论与第 6 轮一致** |

> 上述记录**不含**内部编号；内部完整记录（含存证链）另行保存。

## 七、EOL 与格式规范

- 全部文件使用 **LF**（`\n`）——曾因**行尾混用（MIXED-EOL）**导致修订返工，列为硬要求；
- 编码 **UTF-8（无 BOM）**；文件末尾单个换行。

## 八、贡献与验证入口

- 任何新增声称**必须**同时提供**机器可读验证件**（证明脚本或可执行断言器）——「**可验证才可审**」；
- 评审前**必附**机器验证结果；工具链不可用时应标为**模拟/挂账**，**不得**以「必选项」为名放宽门槛；
- 未完成条目**必须**显式写 `sorry` 或标注「证明尝试（未机验）」，并登记义务清单。

---

*TDCA Formal Proof Engineering · 对外/入库版（脱敏）｜ 版本: **V1.1** ｜ 日期: 2026-09-14（+08）｜ ⚠️ 本文件不含内部编号与角色名；本目录（`lean-tdca/`）为独立子工程，版本线独立于仓库内既有 Lean 子工程*
