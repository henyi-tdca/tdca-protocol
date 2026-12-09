import TDCA.Admission
open TDCA.Admission

-- 对照 1：注册合法（reg）
#eval if AdmSucc .unregistered .registered == true then "REG-OK=allow" else "REG-OK=MISMATCH"
-- 对照 2：未登记不可直达激活（判据②拒证同向）
#eval if AdmSucc .unregistered .active == false then "DIRECT-DENY=deny" else "DIRECT-DENY=MISMATCH"
-- 对照 3：认证证据 true 合法（构造子实例编译即机验）
example : AdmTrans .registered .certified := AdmTrans.certify ⟨true⟩ rfl
#eval "CERT-OK=allow"
-- 对照 4：认证证据 false 不得激活（certify 构造子要求 pass = true）
theorem no_false_certify (ok : CompilePass) (hf : ok.pass = false)
    (h : AdmTrans .registered .certified) : transCompilePass h ≠ some ok := by
  cases h with
  | certify ok2 hg =>
    intro hc
    injection hc with hok
    rw [hok] at hg
    simp [hg] at hf
#eval "CERT-FALSE-DENY=deny"
-- 对照 5：激活合法（activate）
#eval if AdmSucc .certified .active == true then "ACT-OK=allow" else "ACT-OK=MISMATCH"
-- 对照 6：挂起后恢复合法
#eval if AdmSucc .active .suspended == true && AdmSucc .suspended .active == true then "SUSPEND-RESUME-OK=allow" else "SUSPEND-RESUME-OK=MISMATCH"
-- 对照 7：降级后恢复合法
#eval if AdmSucc .active .degraded == true && AdmSucc .degraded .active == true then "DEGRADE-RESTORE-OK=allow" else "DEGRADE-RESTORE-OK=MISMATCH"
-- 对照 8：越权 suspended→certified 拒绝
#eval if AdmSucc .suspended .certified == false then "UNAUTH-DENY=deny" else "UNAUTH-DENY=MISMATCH"
-- 对照 9：熔断为终态（fused_terminal 方向实例，编译即机验）
example : ¬ Nonempty (AdmTrans .fused .active) := fun ⟨h⟩ => by cases h
#eval "FUSED-DENY=deny"
-- 对照 10：跳过认证 registered→active 拒绝
#eval if AdmSucc .registered .active == false then "SKIP-CERT-DENY=deny" else "SKIP-CERT-DENY=MISMATCH"
-- 对照 11：unregistered→certified 拒绝
#eval if AdmSucc .unregistered .certified == false then "UNREG-CERT-DENY=deny" else "UNREG-CERT-DENY=MISMATCH"
-- 对照 12：越权 degraded→suspended 拒绝
#eval if AdmSucc .degraded .suspended == false then "CROSS-DENY=deny" else "CROSS-DENY=MISMATCH"
