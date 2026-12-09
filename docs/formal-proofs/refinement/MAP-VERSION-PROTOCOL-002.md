# MAP-VERSION-PROTOCOL-002 · `VersionAlignment`（N-4）↔ `enforce` 协议版本分支 映射表（精化二期）

> 件号：**MAP-VERSION-PROTOCOL-002** ｜ 版本：**V1.0** ｜ 日期：**2026-12-09**（+08）｜ 期别：精化二期（`TDCA-HANDOFF-EXEC-L1SI246-BATCH-001` §`B`）
> 性质：**工程实证级 · ⛔ 非精化证明** ｜ 依据：`BATCH-001` §`B`（先核再动·照一期形制）
> **件首边界注（照令写死）**：本件为**工程实证级**映射文档——逐项登记 Lean 形式化件（`lean-tdca/TDCA/VersionAlignment.lean`）与 `core-go/pkg/enforce` 协议版本分支之间的对应与缺口；**⛔ 不构成数学精化证明**。对外引用须同时给出本句。

---

## 〇、总判定（先说结论）

`core-go/pkg/enforce` **有**版本门之部分承载：`EntryGate.SupportedProtocol` 常量（现值 `"3.1.2"`）＋ `Verify` **首个判定支**「`card.ProtocolVer ≠ g.SupportedProtocol` 即 `REJECT`」（`enforce.go` Verify 第一支，先于 scene／role／calls／nsfl 四支）。方向与 N-4 之 `versionGate` **语义同向**（失配即拒、缺信息即拒），故本二期照一期形制交映射表＋双向对照断言器（**8 对照项**，`assert_version_protocol.py`）。但 `releaseGate` 之「发布门」整体在 Go 侧**无对应**——`core-go` 无发布流程概念，「工件断言门」仅可类比到 Verify 之余下四支判序；差异如实登记，不削足适履。

## 一、版本门 ↔ 协议版本支

| `versionGate`（`VersionAlignment.lean`） | `enforce` 侧承载 | 映射性质 | 说明 |
|---|---|---|---|
| `versionGate (some i) (some c) = decide (i = c)` | `ProtocolVer == SupportedProtocol` 字符串判等（`enforce.go` Verify 首支） | 近似 | 载体异：Lean 用 ℕ 可判等，Go 用 semver 字符串；判等语义同向 |
| 失配 ⟹ 拒（`deny_on_mismatch`，结构层 proved） | 失配支 `REJECT`＋reason `protocol …`（首支即返，后续支不可达） | 近似（语义同向；判序差异见 §三） |
| 缺信息 ⟹ 拒（`_, _ => false`，A3 fail-closed） | `ProtocolVer` 空串 ≠ `"3.1.2"` ⟹ `REJECT` | 近似 | 空串≈none 之工程类比；Go 无 Option 类型层之显式 none 语义 |
| `mismatch? i c = decide (i ≠ c)`（可算判据） | Go 串比较即普通可算判定（无证明层，纯运行时） | 近似 | Lean 侧内核可算＋定理可证；Go 侧仅运行时行为 |

## 二、发布门 ↔ 判序合取（`releaseGate = versionGate ∧ artifactGate`）

| `releaseGate`（Lean） | `enforce` 侧承载 | 映射性质 |
|---|---|---|
| `releaseGate vOk aOk = vOk && aOk`（单一合取门） | Verify 五支判序**全过** ⟹ `Status=PASS`（任一支不过即拒） | 近似（合取语义同向：全真方放） |
| 版本翼假 ⟹ 拒（`releaseGate false _ = false`） | 首支失配即 `REJECT`，余支不用判 | 近似 |
| 工件翼假 ⟹ 拒（`releaseGate _ false = false`） | scene／role／calls／nsfl 任一支不过即 `REJECT` | 近似 |
| 「发布」流程本体（制度版本 instVer 与检查器版本 chkVer 之发布配对） | **缺口**——`core-go` 无发布流程，仅有请求时准入判定；instVer／chkVer 双版本概念无承载 | 缺口 |

## 三、判序差异（如实登记，不改任何侧）

| 差异 | Lean 侧 | Go 侧 |
|---|---|---|
| 合取方向 | `&&` 对称，无判序概念 | 判序固定：protocol 恒为首支（`NO-FAIL-OPEN` 对照项实证：版本＋场景俱劣之卡，reason=`protocol`，场景支未达） |
| 值域 | `Option Nat`，无 `none` 即拒显式化 | 空串落同一失配支（无类型层区分「缺」与「错」） |
| 证明层 | 结构层定理 proved＋`RealGateSpec` 接线层判 conditional | 无对应；运行时行为而已 |

## 四、映射小结

| 映射性质 | 条数 |
|---|---:|
| 同构 | 0（本期的对应全部经「载体差异」或「判序差异」，不敢称同构） |
| 近似 | 8 |
| 缺口 | 1（发布流程本体／双版本概念） |

**结论（工程实证级口径）**：`enforce` 协议版本支与 `VersionAlignment.versionGate` 在「失配即拒、缺信息即拒、合取全真方放」三方向语义同向，可作双向对照断言（8 项全 green 见回报）；「发布门」作为流程概念在 `core-go` **无承载**，登记为二期缺口，⛔ 以本表声称精化完成。

## 五、首跑红修正双载记录（GAP2-R-001 附条 5，2026-12-09）

| 项 | 载 |
|---|---|
| 首跑 | CI 机实跑首跑 **7/8**：`MISMATCH-COMPUTABLE` 红（`lean=allow go=deny`） |
| 定因 | 断言器**自身标签口径**——Lean 侧对照 7 原 Emit `allow`（「判据可算即真」之元事实标签），Go 侧同场景 `REJECT\|protocol`＝`deny`；两侧命题本同向（失配⟹拒），标签不一致致红。⛔ **非** Lean／Go 语义背离，⛔ 非静默调期望（逐步核对 `versionGate`／`releaseGate`／`deny_on_mismatch` 签名后定因，提交说明与回报 -887 双载） |
| 期望值（前） | `MISMATCH-COMPUTABLE=allow`（仅判 `mismatch? 1 2 == true`） |
| 期望值（后） | `MISMATCH-COMPUTABLE=deny`（改合取：`mismatch? 1 2 == true` ∧ `versionGate (some 1) (some 2) == false`——判据可算实证保留，verdict 与 Go 对齐） |
| 修正提交 | `6aee2e39`（fix/assert）；修正后复跑 **8/8 ALL GREEN（rc=0）**，沙盒机独立环境复跑同绿 |
| 教训入册 | 对照项标签必须两侧表达**同一命题**；「可算／元事实」类对照须合取到门判决再 Emit verdict |

---

*执行侧（KIMI）· L1-SI-246 · 精化二期映射表 · 2026-12-09（+08）*
