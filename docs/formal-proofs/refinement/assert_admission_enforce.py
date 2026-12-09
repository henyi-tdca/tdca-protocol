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
# BATCH-001 §C（2026-12-09）：oracle 入仓（路径②）——本文件不再内嵌 oracle 文本，
# 运行时读同目录 oracle_admission_enforce.lean（第三方复现：直接 lake env lean 该件即可得预言）。
ORACLE_PATH = pathlib.Path(__file__).with_name("oracle_admission_enforce.lean")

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
        of.write_text(ORACLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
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
