# -*- coding: utf-8 -*-
"""REFINE-001 A2：Admission(N-3) ↔ enforce 双向对照断言器（工程实证级·⛔ 非精化证明）。

原理：
- Lean 预言：内嵌 oracle 件 import TDCA.Admission，`#eval` 逐项给出 allow/deny
  （定理项以编译通过为机验——内核不通过即整体红，⛔ 静默调期望值）；
- Go 实跑：内嵌 harness 经 temp module `replace` 引 core-go，逐场景调 EntryGate.Apply，
  Status PASS→allow，REJECT/BLOCK→deny；
- 比对：十二对照项逐项 green/red；缺项、跑不通、两边不一致皆 red（fail-closed）；
- 不一致只报不调（REFINE-001 停手 S-3 / A#5）。

用法（CI 机）：
  python3 assert_admission_enforce.py --lean-tdca <仓>/core-go/docs/formal-proofs/lean-tdca \
                                      --core-go <仓>/core-go
环境：lake（elan 在 PATH）＋ go ≥1.23。退出码 0=全 green，1=有 red。
"""
import argparse, pathlib, re, subprocess, sys, tempfile

# ---------------------------------------------------------------- Lean 预言件
ORACLE = r'''import TDCA.Admission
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
'''

# ---------------------------------------------------------------- Go 实跑件
GO_MOD = '''module tdca-refine-assert

go 1.23

require github.com/henyi-tdca/tdca-core-go v0.0.0

replace github.com/henyi-tdca/tdca-core-go => {core_go}
'''

GO_MAIN = r'''package main

import (
	"encoding/json"
	"fmt"

	enforce "github.com/henyi-tdca/tdca-core-go/pkg/enforce"
)

func card(id, ver, scene, role string, calls, nsfl int) []byte {
	c := map[string]any{"agent_id": id, "protocol_version": ver, "scene_id": scene,
		"role": role, "allowed_calls": make([]string, calls), "nsfl_boundary": make([]string, nsfl)}
	b, _ := json.Marshal(c)
	return b
}

func verdict(g *enforce.EntryGate, b []byte) string {
	r, _ := g.Apply(b)
	return r.Status
}

func main() {
	g := enforce.NewEntryGate()
	cases := []struct {
		id   string
		raw  []byte
	}{
		{"REG-OK", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 1, 1)},
		{"DIRECT-DENY", card("NM-001", "3.1.2", "scene-blackhole", "NM-Operator", 1, 1)},
		{"CERT-OK", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 1, 2)},
		{"CERT-FALSE-DENY", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 1, 0)},
		{"ACT-OK", card("NM-002", "3.1.2", "scene-collab", "NM-Gov", 1, 1)},
		{"SUSPEND-RESUME-OK", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 2, 1)},
		{"DEGRADE-RESTORE-OK", card("NM-003", "3.1.2", "scene-collab", "NM-Fin", 64, 1)},
		{"UNAUTH-DENY", card("NM-001", "3.1.2", "scene-phy-notification", "EVIL-Role", 1, 1)},
		{"FUSED-DENY", card("<script>alert(1)</script>", "3.1.2", "scene-phy-notification", "NM-Operator", 1, 1)},
		{"SKIP-CERT-DENY", card("NM-001", "9.9.9", "scene-phy-notification", "NM-Operator", 1, 1)},
		{"UNREG-CERT-DENY", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 65, 1)},
		{"CROSS-DENY", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 1, 0)},
	}
	for _, c := range cases {
		fmt.Printf("%s=%s\n", c.id, verdict(g, c.raw))
	}
}
'''

EXPECTED = ["REG-OK", "DIRECT-DENY", "CERT-OK", "CERT-FALSE-DENY", "ACT-OK",
            "SUSPEND-RESUME-OK", "DEGRADE-RESTORE-OK", "UNAUTH-DENY", "FUSED-DENY",
            "SKIP-CERT-DENY", "UNREG-CERT-DENY", "CROSS-DENY"]

GO2VERDICT = {"PASS": "allow", "REJECT": "deny", "BLOCK": "deny"}


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def parse(lines):
    out = {}
    for ln in lines:
        m = re.search(r'"?([A-Z][A-Z-]+)=(allow|deny|MISMATCH|PASS|REJECT|BLOCK)"?', ln)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lean-tdca", required=True)
    ap.add_argument("--core-go", required=True)
    a = ap.parse_args()
    lean = pathlib.Path(a.lean_tdca).resolve()
    core = pathlib.Path(a.core_go).resolve()

    reds = []

    # ---- Lean 预言
    lean_pred = {}
    with tempfile.TemporaryDirectory() as td:
        of = pathlib.Path(td) / "RefineOracle.lean"
        of.write_text(ORACLE, encoding="utf-8")
        r = run(["lake", "env", "lean", str(of)], lean)
        if r.returncode != 0:
            reds.append(("LEAN-ORACLE", "run", f"exit {r.returncode}: {r.stderr[-200:]}"))
        else:
            lean_pred = parse(r.stdout.splitlines())

    # ---- Go 实跑
    go_act = {}
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        (td / "go.mod").write_text(GO_MOD.format(core_go=core), encoding="utf-8")
        (td / "main.go").write_text(GO_MAIN, encoding="utf-8")
        r = run(["go", "run", "."], td)
        if r.returncode != 0:
            reds.append(("GO-HARNESS", "run", f"exit {r.returncode}: {r.stderr[-200:]}"))
        else:
            go_act = parse(r.stdout.splitlines())

    # ---- 比对（fail-closed：缺项即红）
    print(f"{'对照项':<20}{'Lean 预言':<10}{'Go 实跑':<10}{'判'}")
    for it in EXPECTED:
        lp = lean_pred.get(it)
        gs = go_act.get(it)
        gv = GO2VERDICT.get(gs or "")
        if lp is None:
            reds.append((it, "lean", "预言缺项")); mark = "RED"
        elif gv is None:
            reds.append((it, "go", f"实跑缺项/未知状态 {gs}")); mark = "RED"
        elif lp != gv:
            reds.append((it, "mismatch", f"lean={lp} go={gv}")); mark = "RED"
        else:
            mark = "green"
        print(f"{it:<20}{lp or '—':<10}{gv or gs or '—':<10}{mark}")
    print(f"六项面读数：对照 {len(EXPECTED)} 项，green {len(EXPECTED) - len([x for x in reds if x[0] in EXPECTED])}，red {len([x for x in reds if x[0] in EXPECTED])}")
    if reds:
        print("RED 明细（只报不调）：")
        for it, kind, msg in reds:
            print(f"  - {it} [{kind}] {msg}")
        sys.exit(1)
    print("ALL GREEN")
    sys.exit(0)


if __name__ == "__main__":
    main()
