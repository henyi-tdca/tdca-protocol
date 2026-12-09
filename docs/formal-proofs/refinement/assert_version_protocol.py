# -*- coding: utf-8 -*-
"""BATCH-001 §B：VersionAlignment(N-4) ↔ enforce 协议版本分支 双向对照断言器（二期·工程实证级·⛔ 非精化证明）。

原理：照一期形制——
- Lean 预言：内嵌 oracle import TDCA.VersionAlignment，`#eval` 逐项给出 allow/deny
  （定理项以编译通过为机验，⛔ 静默调期望值）；
- Go 实跑：内嵌 harness 经 temp module `replace` 引 core-go，逐场景调 EntryGate.Apply，
  协议版本分支为首个判定（enforce.go Verify 第一支）；
- 比对：八对照项逐项 green/red；缺项、跑不通、两边不一致皆 red（fail-closed）；只报不调。

用法（CI 机）：
  python3 assert_version_protocol.py --lean-tdca <仓>/core-go/docs/formal-proofs/lean-tdca \
                                     --core-go <仓>/core-go
环境：lake（elan 在 PATH）＋ go ≥1.23。退出码 0=全 green，1=有 red。
"""
import argparse, pathlib, re, subprocess, sys, tempfile

ORACLE = r'''import TDCA.VersionAlignment
open TDCA.VersionAlignment

-- 对照 1：版本一致 ⟹ 门开（versionGate some=some 且相等）
#eval if versionGate (some 1) (some 1) == true then "MATCH-ALLOW=allow" else "MATCH-ALLOW=MISMATCH"
-- 对照 2：版本失配 ⟹ 拒（deny_on_mismatch 方向之可算实例）
#eval if versionGate (some 1) (some 2) == false then "MISMATCH-DENY=deny" else "MISMATCH-DENY=MISMATCH"
-- 对照 3：缺信息（none 任一翼）⟹ 拒（fail-closed 两翼合检）
#eval if versionGate none (some 1) == false && versionGate (some 1) none == false then "NONE-DENY=deny" else "NONE-DENY=MISMATCH"
-- 对照 4：发布门＝合取：两翼俱真 ⟹ 放（releaseGate true true）
#eval if releaseGate true true == true then "RELEASE-AND-ALLOW=allow" else "RELEASE-AND-ALLOW=MISMATCH"
-- 对照 5：发布门：工件翼假 ⟹ 拒（releaseGate true false）
#eval if releaseGate true false == false then "RELEASE-ART-DENY=deny" else "RELEASE-ART-DENY=MISMATCH"
-- 对照 6：发布门：版本翼假 ⟹ 拒（releaseGate false true）
#eval if releaseGate false true == false then "RELEASE-VER-DENY=deny" else "RELEASE-VER-DENY=MISMATCH"
-- 对照 7：失配判据可算（decide 形态内核可算实证），且判失配 ⟹ 门拒（与 Go REJECT|protocol 同向）
#eval if mismatch? 1 2 == true && versionGate (some 1) (some 2) == false then "MISMATCH-COMPUTABLE=deny" else "MISMATCH-COMPUTABLE=MISMATCH"
-- 对照 8：失配下门不可开（定理 deny_on_mismatch 直接实例化，编译即机验）
example : versionGate (some 1) (some 2) = false := deny_on_mismatch 1 2 (by decide)
#eval "NO-FAIL-OPEN=deny"
'''

GO_MOD = '''module tdca-version-assert

go 1.23

require github.com/henyi-tdca/tdca-core-go v0.0.0

replace github.com/henyi-tdca/tdca-core-go => {core_go}
'''

GO_MAIN = r'''package main

import (
	"encoding/json"
	"fmt"
	"strings"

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
	return r.Status + "|" + strings.SplitN(r.Reason, " ", 2)[0]
}

func main() {
	g := enforce.NewEntryGate()
	cases := []struct {
		id  string
		raw []byte
	}{
		// 对照 1：支持版本全合法卡 ⟹ PASS
		{"MATCH-ALLOW", card("NM-001", "3.1.2", "scene-phy-notification", "NM-Operator", 1, 1)},
		// 对照 2：版本失配（3.1.3）余全合法 ⟹ REJECT(protocol)
		{"MISMATCH-DENY", card("NM-001", "3.1.3", "scene-phy-notification", "NM-Operator", 1, 1)},
		// 对照 3：版本缺省（空串＝缺信息）余全合法 ⟹ REJECT(protocol)
		{"NONE-DENY", card("NM-001", "", "scene-phy-notification", "NM-Operator", 1, 1)},
		// 对照 4：全合法 ⟹ PASS（与 1 同卡异号，独立计项）
		{"RELEASE-AND-ALLOW", card("NM-002", "3.1.2", "scene-collab", "NM-Gov", 1, 1)},
		// 对照 5：版本过、场景不在表（工件翼假）⟹ REJECT(scene)
		{"RELEASE-ART-DENY", card("NM-001", "3.1.2", "scene-blackhole", "NM-Operator", 1, 1)},
		// 对照 6：版本失配且余全合法（版本翼假）⟹ REJECT(protocol)
		{"RELEASE-VER-DENY", card("NM-001", "9.9.9", "scene-phy-notification", "NM-Operator", 1, 1)},
		// 对照 7：失配判定可算（普通串比较即判）⟹ REJECT(protocol)
		{"MISMATCH-COMPUTABLE", card("NM-001", "3.1.4", "scene-phy-notification", "NM-Operator", 1, 1)},
		// 对照 8：失配＋场景亦非法：判序首支即拒（reason=protocol，场景分支未达）
		{"NO-FAIL-OPEN", card("NM-001", "9.9.9", "scene-blackhole", "NM-Operator", 1, 1)},
	}
	for _, c := range cases {
		fmt.Printf("%s=%s\n", c.id, verdict(g, c.raw))
	}
}
'''

EXPECTED = ["MATCH-ALLOW", "MISMATCH-DENY", "NONE-DENY", "RELEASE-AND-ALLOW",
            "RELEASE-ART-DENY", "RELEASE-VER-DENY", "MISMATCH-COMPUTABLE", "NO-FAIL-OPEN"]

GO2VERDICT = {"PASS": "allow", "REJECT": "deny", "BLOCK": "deny"}

# 判序实证：NO-FAIL-OPEN 之 Go 实跑须 reason=protocol（版本支为首支，见 MAP 件 §二判序行）
REASON_EXPECT = {"NO-FAIL-OPEN": "protocol"}


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def parse(lines):
    out = {}
    for ln in lines:
        m = re.search(r'"?([A-Z][A-Z-]+)=(allow|deny|MISMATCH|PASS|REJECT|BLOCK)(\|[A-Za-z0-9_.-]+)?"?', ln)
        if m:
            out[m.group(1)] = (m.group(2), (m.group(3) or "").lstrip("|"))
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
        of = pathlib.Path(td) / "VersionOracle.lean"
        of.write_text(ORACLE, encoding="utf-8")
        r = run(["lake", "env", "lean", str(of)], lean)
        if r.returncode != 0:
            reds.append(("LEAN-ORACLE", "run", f"exit {r.returncode}: {r.stderr[-200:]}"))
        else:
            lean_pred = {k: v[0] for k, v in parse(r.stdout.splitlines()).items()}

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
    print(f"{'对照项':<22}{'Lean 预言':<10}{'Go 实跑':<14}{'判'}")
    for it in EXPECTED:
        lp = lean_pred.get(it)
        gs = go_act.get(it)
        gverdict = GO2VERDICT.get(gs[0] if gs else "")
        reason = gs[1] if gs else ""
        if lp is None:
            reds.append((it, "lean", "预言缺项")); mark = "RED"
        elif gs is None or gverdict is None:
            reds.append((it, "go", f"实跑缺项/未知状态 {gs}")); mark = "RED"
        elif lp != gverdict:
            reds.append((it, "mismatch", f"lean={lp} go={gverdict}")); mark = "RED"
        elif it in REASON_EXPECT and reason != REASON_EXPECT[it]:
            reds.append((it, "reason", f"期望 {REASON_EXPECT[it]} 实 {reason}")); mark = "RED"
        else:
            mark = "green"
        gshow = f"{gverdict or '—'}|{reason}" if gs else "—"
        print(f"{it:<22}{lp or '—':<10}{gshow:<14}{mark}")
    n_red = len([x for x in reds if x[0] in EXPECTED])
    print(f"二期读数：对照 {len(EXPECTED)} 项，green {len(EXPECTED) - n_red}，red {n_red}")
    if reds:
        print("RED 明细（只报不调）：")
        for it, kind, msg in reds:
            print(f"  - {it} [{kind}] {msg}")
        sys.exit(1)
    print("ALL GREEN")
    sys.exit(0)


if __name__ == "__main__":
    main()
