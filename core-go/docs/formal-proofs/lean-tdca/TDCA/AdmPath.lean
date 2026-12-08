/-
  TDCA 形式化证明课题 · 准入路径 · ADMPATH-001（N-3 路径级定理）
  ============================================================================
  本件承裁定 TDCA-RULING-L1SI246-ADMPATH-001（2026-12-09）：准立新件 AdmPath.lean，
  将单步 AdmTrans（Admission.lean · N-3）提升为路径级定理，⛔ 不动 Admission.lean 一字。

  建模方式：AdmPath = AdmTrans 的自反传递闭包（Type 承载，逐步迁移证据为一等对象）。
  证法：按路径结构归纳（⛔ 免于新建可达关系）。

  模型假设（显式，不得省略）：
   P1 路径步即 AdmTrans 构造子——未列出的迁移不入路径（承接 A3 封闭性）；
   P2 编译通过证据沿路径可提取（判据④路径级载体：pathCompilePass）；
   P3 「结构唯一」加强版依赖各源态出边唯一——unregistered／registered／certified
     在 AdmTrans 中各只有一条出边构造子，入口段形唯一（active 有自环，见件内注）。

  依赖纪律：本件零上游依赖（不 import Mathlib），仅 import TDCA.Admission；
  既有定理零改动；本件为叶件（无他件依赖本件，仅 TDCA.lean 汇总入口登记）。
  ⛔ 不标「绝对安全」；对外表述限「本机机验」。
-/

import TDCA.Admission

namespace TDCA.AdmPath

open TDCA.Admission

/-- 准入路径：单步迁移 AdmTrans 的自反传递闭包（假设 P1：封闭列出，未列出者不入路径）。
    Type 承载：路径为带逐步证据的一等对象 -/
inductive AdmPath : AdmState → AdmState → Type
  | nil (s : AdmState) : AdmPath s s
  | cons {s t u : AdmState} (step : AdmTrans s t) (rest : AdmPath t u) : AdmPath s u

/-- 路径附载的编译通过证据提取（假设 P2／判据④路径级载体）：
    沿途首个 certify 步之 CompilePass 随路径可提取；无 certify 步则为 none。
    与 Admission.transCompilePass 同口径：只认迁移附载，不造证据 -/
def pathCompilePass : ∀ {s u : AdmState}, AdmPath s u → Option CompilePass
  | _, _, .nil _ => none
  | _, _, .cons (.certify ok _) _ => some ok
  | _, _, .cons _ rest => pathCompilePass rest

/-- 最低陈述（判据④路径级不变式）：凡从非 certified 态出发、以 certified 收尾的路径，
    沿途必含编译通过步，且提取到的证据 pass = true——「已认证但未编译」的旁路在
    路径级同样不存在（Admission.certified_requires_compile 之路径提升；按路径结构归纳）。
    注：零长路径（起点即 certified）不在范围内——空路径不带任何迁移证据，
    certified 之成立由状态前提承担，与单步定理之「凡入 certified 之迁移」同口径。 -/
theorem path_into_certified_requires_compile {s u : AdmState} (p : AdmPath s u) :
    s ≠ .certified → u = .certified →
    ∃ ok : CompilePass, pathCompilePass p = some ok ∧ ok.pass = true := by
  induction p with
  | nil s' => intro hs hu; exact absurd hu hs
  | cons step rest ih =>
    intro hs hu
    cases step with
    | certify ok hg => exact ⟨ok, rfl, hg⟩
    | reg => exact ih (by decide) hu
    | activate => exact ih (by decide) hu
    | degrade => exact ih (by decide) hu
    | restore => exact ih (by decide) hu
    | suspend => exact ih (by decide) hu
    | resume => exact ih (by decide) hu
    | fuseAct => exact ih (by decide) hu
    | fuseDeg => exact ih (by decide) hu
    | fuseSus => exact ih (by decide) hu

/-- 加强版「结构唯一」（裁定 ADMPATH-001 附报面，可证形态）：
    unregistered → active 的**入口段**被唯一确定——任何此类路径必形如
    reg ∷ certify(ok) ∷ activate ∷ q（q 为 active 上的任意续行）。
    因 unregistered／registered／certified 出边各唯一（假设 P3），入口段形唯一。

    如实登记（建模核查）：字面「q 必为 nil」在含环模型中为**假**——
    active 有自环（如 suspend ∷ resume），反例：
    reg ∷ certify(ok) ∷ activate ∷ suspend ∷ resume ∷ nil 亦达 active。
    故附报可证的唯一前缀分解形态；若须「首达即停」字面唯一，请智库侧
    追加无重复态／最短路径前提后另裁。 -/
theorem path_unregistered_active_unique_prefix (p : AdmPath .unregistered .active) :
    ∃ (ok : CompilePass) (hg : ok.pass = true) (q : AdmPath .active .active),
      p = .cons .reg (.cons (.certify ok hg) (.cons .activate q)) := by
  cases p with
  | cons step rest =>
    cases step
    case reg =>
      cases rest with
      | cons step2 rest2 =>
        cases step2
        case certify ok hg =>
          cases rest2 with
          | cons step3 rest3 =>
            cases step3
            case activate => exact ⟨ok, hg, rest3, rfl⟩

end TDCA.AdmPath
