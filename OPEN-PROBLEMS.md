# TDCA Open Problems · 形式化开放问题（社区研究入口）

> 源：TDCA-FORMAL-OPEN-PROBLEMS-001（GSEQ-0393）｜ 基线：TDCA-MATH-WP-REV-001 V1.0-FROZEN / TDCA-FUNCTION-WP-002 V2.0-FROZEN
> 11 项：★ 入门 3 ｜ ★★ 中等 5 ｜ ★★★ 挑战 3 —— 欢迎外部专家参与，贡献走 [CONTRIBUTING](CONTRIBUTING.md)（分润 15% + NCA 确权）
> 注（2026-12-11）：实有 14 条（P-10 已终结·终态 proved），原记『11 项』系早期快照，⛔ 回改原句。
> 数据性质：全部研究对象当前为制度演示态（SIMULATED, ID92）；不标"绝对安全"——每项证明须附模型假设与适用范围。

---

## ★ 入门（路径明确，贡献门槛低）

### P-1 公理 6 机验脚本移植（Lean 4 / Isabelle / Coq）
- **问题**：公理 6（反函数可计算性）已实例化证明（f=Verify / f⁻=AuditVerify / g=RightInverse，四约束）并有 Go 可执行机验（`core-go/pkg/enforce/axiom6_verify.go`，9 断言全 PASS）——但为断言级，非证明器验证。
- **目标**：移植为 Lean 4（或 Isabelle/Coq）机器可验证证明，从"可执行验证"升级为"证明器验证"。
- **现状引用**：[AXIOM6-PROOF](core-go/docs/formal-proofs/AXIOM6-PROOF.md)（证明全文）+ axiom6.go / axiom6_verify.go（实现）。
- **参与入口**：提交证明脚本 PR → 机器验证 → DCD 门禁评审。
- *Port the Axiom-6 four-constraint proof into Lean 4 / Isabelle / Coq — from executable assertions to proof-checker verification.*
- **证伪条件**：若任一证明器下四约束出**反例**，或须**新增第五条约束**方可证 ⟹ 「可移植性」不成立
- **到期日**：`2027-06-30`


### P-2 全仓"声称-证明"对照清单增补
- **问题**：外部核查指出"声称超前于证据"。已建 [CLAIMS-MATRIX](core-go/docs/formal-proofs/CLAIMS-MATRIX.md)（Tier A/B/C 对照），待社区逐项核验与增补。
- **目标**：全仓公理/命题/定理声称逐项绑定证明文件或标 [proof: pending]。
- **参与入口**：对任意一行声称给出证明、反例或更精确表述，PR 增补矩阵。
- *Audit and extend the claims-vs-proof matrix: bind every claim to a proof file or mark it pending.*
- **证伪条件**：若某声称经核既无可证亦无反例（**不可判定**）⟹ 该行应**改述**而非挂 `pending`
- **到期日**：`2027-03-31`


### P-10 推论 2 初等证明路径机器化（★ 入门）

- **问题**：Lean 候选已给出初等单调性证明策略（WP-MATERIALISM-001 §5.2.1 尾注），
  剩余第 2 步实数不等式链（`by_contra` + `mul_lt_mul` 系引理装配）的机器化。
- **目标**：`sorry` 清零 → `corollary2_effort_comparative_statics` 升 Tier A；
  **失败亦为合法终态**——输出精确反例，或改述为 conditional 命题并更新适用范围
  （三态原则：proved / refuted / conditional）。
- **依赖**：仅 `Mathlib.Data.Real.Basic`，无分析库依赖。
- **参与入口**：提交 Lean 证明 PR → CI（`lake env lean`）零错误 → DCD 门禁评审。
- **现状引用**：`core-go/docs/formal-proofs/lean/TDCA/ExPostTrust.lean`（V1.2 候选件，`sorry` 已清零）；CLAIMS-MATRIX A-3 / A-4 / C-7。

*Machine-formalize the elementary monotonicity proof of Corollary 2 — the `sorry` has been cleared
(V1.2, machine-verified in CI); residual follow-ups ([2][3] in the file's tail note) live on as C-7.*

- **进展（2026-09-13，已收口）**：`sorry` 已清零（V1.2；CI 双硬门禁：`lake env lean` 零 error + `sorry` 计数 = 0），
  定理已升 Tier A（CLAIMS-MATRIX A-3 / A-4）。本题记为**已终结**（终态 = proved）；尾注 checklist [2][3] 转入 C-7 继续开放。
- **证伪条件**：若 `CI` 复跑出现 `error` 或 `sorry` 计数 `>0` ⟹ 「已终结」**撤销**、退回开放
- **到期日**：`2027-12-31（复核）`


## ★★ 中等（需形式化功底）

### P-3 公理 6 推广到 NCA 哈希链与 NSFL 熔断器
- **问题**：公理 6 目前仅实例化于 enforce（准入门禁）。
- **目标**：证明 nca.Chain（不可变哈希链）与 nsfl.FuseEngine（分级熔断）同样满足四约束——定义其 f/f⁻/g + 机验。
- **疑难点**：nca 的 f⁻ 验证器需处理 prev_hash 链依赖；nsfl 的 FUSED 不可逆性与右逆 g 存在性有张力（需论证 Im(f) 裁剪）。
- **现状引用**：TDCA-MATH-WP-REV-001 §6 开放问题 #2。
- *Generalize Axiom 6 to the NCA hash chain and the NSFL fuse engine — define f/f⁻/g and verify.*
- **证伪条件**：若证得 `NSFL` 之 `FUSED` 不可逆性与右逆 `g` **不可兼容**（`Im(f)` 裁剪不可行）⟹ 本推广不成立、改 `conditional`
- **到期日**：`2027-06-30`


### P-4 f⁻ 复杂度真实定标（C_max 基准库）
- **问题**：C_max = O(16·c(x)) = O(n) 为 SIMULATED 候选（T-118），无真实审计基准数据。
- **目标**：建立审计基准库（真实制度函数 f⁻ 复杂度样本）→ 定标 C_max + 判别规则 ρ = P(T(f⁻) ≤ T(Verify)) ≥ 0.95。
- **现状引用**：TDCA-FUNCTION-WP-002-CAL-001（定标框架）。
- *Build a real audit benchmark dataset and calibrate C_max with the ρ ≥ 0.95 decision rule.*
- **证伪条件**：若基准库下 `ρ < 0.95`，或 `C_max` 实测**非** `O(n)` ⟹ 候选定标被推翻
- **到期日**：`2027-03-31`


### P-5 命题 3.10 认知距离不对称性证明
- **问题**：命题 3.10（d_cognitive(a,b) ≠ d_cognitive(b,a)）为权威锚引用，工具链实现引用但无独立证明。
- **目标**：在定义 3.36/3.37 上补形式化证明——不对称的充要条件 + 边界情形。
- **现状引用**：`tools/tdca_cognitive_distance.py`（实现）。
- *Prove the asymmetry of cognitive distance (Prop. 3.10) on Definitions 3.36/3.37.*
- **证伪条件**：若存在 `a,b` 使 `d(a,b) = d(b,a)` ⟹ 命题 `3.10` 不成立（须补定义域限定）
- **到期日**：`2027-06-30`


### P-6 熔断不可逾越可判定性
- **问题**：定理 E.4（f 不可审计 ⇒ 熔断）为框架级证明。
- **目标**：将熔断条件（C_i(x)>0 ∨ Δ_U≤0 ∨ f⁻ 失败）形式化为可判定谓词 + 复杂度论证。
- **现状引用**：TDCA-MATH-WP-REV-001 §4 + APPX-E §E.4。
- *Formalize the fuse condition as a decidable predicate with complexity bounds.*
- **证伪条件**：若熔断谓词被证**不可判定**或复杂度不可界 ⟹ 降为半判定并限定域
- **到期日**：`2027-06-30`


### P-11 归责节点映射的机器可验子集（★★ 中等）

- **问题**：WP-MATERIALISM-001 V1.2 §2.2.2.5 映射表当前为制度陈述，非数学命题。
- **目标**：抽取可形式化子集（如：扣缴义务层存在性 ⟺ 存证链完整性 + 准入登记完备性的必要条件陈述），进 Lean/Isabelle；不可抽取部分显式声明留在制度层。
- **说明**：防止"映射表"被误读为已形式化——**先声明哪些格子能进证明器**。
- **参与入口**：提交证明 PR → CI 机验 → DCD 门禁评审。
- **现状引用**：WP-MATERIALISM-001 V1.2 §2.2.2.5（映射表）。

*Extract the machine-verifiable subset of the attribution-node mapping — declare which cells can enter the proof checker before attempting any of them.*
- **证伪条件**：若所声明「可形式化」之格子内出现**反例** ⟹ 该格撤回制度层
- **到期日**：`2027-03-31`


### P-12 元函数可显影定理纲领（★★★ 挑战）

- **问题**：制度函数族（部分、确定、可计算映射）在复合与嵌套下，是否存在**可计算的反射广义逆**（显影函数）？其**存在性、可靠性、保持性**可被机器验证到何种程度？
- **目标**：以单一纲领统摄若干既有开放问题（证明器机验移植 / 推广到不可变哈希链与分级熔断 / 规模可持续的充要性 / 制度条款的函数化一致性 / 三个外部锚的验证框架），给出统一的形式化路径并**明确划出可机验子集**。
- **说明**：本纲领属**模型层**（可竞争、可证伪）；`proved` / `refuted` / `conditional` 三态皆为合法终态；纲领内的阈值取值属策略层，不随件公开。
- **参与入口**：提交证明脚本或可执行断言验证器 → 机器验证 → 门禁评审。

*Is there a computable reflexive generalized inverse (a "development" map) for the institution-function family — and how far can existence, soundness and preservation be machine-checked?*
- **证伪条件**：若证「**不存在**可计算反射广义逆」（反例族）或可靠性机验界限低于纲领所许 ⟹ 纲领不成立
- **到期日**：`2027-12-31`


### P-13 场景形成机制的形式化子集（★★ 中等）

- **问题**：场景形成机制（设计主导 / 自组织涌现 / 两者混合）中，**哪些部分能进证明器**？「自组织场景经共识固化跃迁为完备场景」能否被形式化？
- **目标**：**先声明**可形式化子集（集合与定义层、单调性与值域界、跃迁的**见证方向**）与不可形式化部分（阈值取值、意义度量的**可观测代理**性质、存在量词的**半判定性**），再对子集给出可机验表述。
- **说明**：属模型层；不可机验部分**显式声明留在制度与业务层**，不以形式化名义使用。
- **参与入口**：提交证明脚本或断言验证器 → 机器验证 → 门禁评审。

*Which parts of scene-formation dynamics can enter a proof checker — and which must stay declarative?*
- **证伪条件**：若「跃迁见证方向」被证不可判或有反例 ⟹ 该部分退出可机验集
- **到期日**：`2027-09-30`


## ★★★ 挑战（开放研究，期待突破）

### P-7 五可充要性定理完整证明（定理 8.8）
- **问题**：定理 8.8（百亿规模协作可持续 ⟺ 五可成立）为白皮书主张。
- **目标**：完整形式化证明——五可（可观测/可计量/可配置/可审计/可熔断）⟺ 规模可持续，含复杂度/熵边界。
- **现状引用**：TDCA-FUNCTION-WP-002 §8。
- *Full proof of the Five-abilities iff scalability theorem (8.8).*
- **证伪条件**：若构造出「五可成立而规模不可持续」或反之**实例** ⟹ 降为 `conditional`
- **到期日**：`2027-12-31`


### P-8 宪法十六条全函数化形式化
- **问题**：宪法十六条已函数化映射（F_TDCA 约束族 + C_16 硬约束），逐条形式化证明未完成。
- **目标**：逐条 → 形式化约束函数 + 一致性证明（无内部冲突）+ 与公理 1-6 兼容性证明。
- **现状引用**：TDCA-FUNCTION-WP-002 第 1 章 + APPX-E §E.5。
- *Formalize all Sixteen Constitutional Articles as constraint functions with consistency proofs.*
- **证伪条件**：若逐条形式化中出现**两约束不可同时满足** ⟹ 该条须修订
- **到期日**：`2027-09-30`


### P-9 三锚（e-CNY / 税收 MOU / 版权链）真实验证框架
- **问题**：三锚当前为 SIMULATED（ID92），外部基础设施未接入。
- **目标**：设计三锚接入后的形式化验证框架（法偿性锚定 / MOU 税收锚定 / 版权确权链的数学接口 + 验证协议）。
- **现状引用**：TDCA-ENG-CLOSED-001（外部依赖清单）。
- *Design the formal verification framework for the three sovereign anchors once connected.*
- **证伪条件**：若某锚接入后其接口**只能过程性约定**、不可形式化 ⟹ 该锚退出形式化框架
- **到期日**：`2028-06-30（依赖外部接入）`


### P-16 协议基础设施的专利防御体系（治理工程 · 开放）
- **问题**：协议基础设施的关键机制（合规前置准入、负空间熔断、断言锚点、延迟阻断、存证生命周期）面临被第三方抢注专利的风险；如何以零专利申请成本，建立可维护、可验证、可持续的现有技术防御体系。
- **目标**：防御性公开的规范化流程——可实现披露标准（7 项自查）、公开仓 commit 锚定、半年周期复扫与清单增补机制、社区非侵略规则的资格后果模型。
- **现状引用**：[docs/prior-art/](docs/prior-art/)（PA-001~PA-005 首批披露）+ [PATENTS.md](PATENTS.md)（生态非侵略承诺）。
- *Establish a zero-patent-cost, maintainable defensive-publication system for protocol infrastructure: implementable disclosure standards, public-commit anchoring, periodic re-scan, and a community non-aggression rule with qualification consequences.*
- **证伪条件**：若第三方以本仓公开内容**获权**（防御失效）⟹ 立即复核披露标准与时点
- **到期日**：`2027-06-30（半年复扫）`

---


## 提交需知（Submission Requirements）

1. **机器可读验证（强制）**：证明必须附机器可读验证文件（Lean/Isabelle/Coq 脚本或可执行断言验证器），否则不进入评审——"可验证才可审"。
2. **准入自检（强制）**：提交前通过 `tools/enforce_entry.py --check`（R1~R10 + NSFL 熔断）。
3. **分层标注**：按 Tier A/B/C 标注；未定稿标 [proof: pending]，不挂公理名；任何证明附模型假设 + 适用范围（不标"绝对安全"）。
4. **DCD 门禁**：★★/★★★ 级提交触发人类 + 智能体双审 + 公示期；审查资源有限，只有通过机器验证的提交才消耗人工。
5. **分润/署名**：贡献按开源协作宣言（动态分润 15% + NCA 确权）。

*Submissions require machine-checkable verification (Lean/Isabelle/Coq or executable validators), entry self-check via `tools/enforce_entry.py`, Tier labeling, and pass the DCD review gate. Contributions are credited and profit-shared (15%) per the open collaboration declaration.*
