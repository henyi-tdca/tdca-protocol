# -*- coding: utf-8 -*-
"""NETGEN-001（L1-SI-239·乙案）：闭环结算净名六件派生规则——可复算脚本。

规则（照实写，依据=六对「正本↔站上净名」逐字节 diff 实证，2026-12-02）：
  1. 首行题名：`# X（人读版）` → `# 《X》`
  2. 剥紧随其后的空行 + 件号头块（连续 `> ` 引用行，至首个正文行止）
  3. 剥文末署名行（`*Reasonix（智库侧）· … · YYYY-MM-DD（+08）*`）

输入：docs/regulations/ 六件 V1.0-FROZEN 正本（册位以仓内实列为据）
输出：六件净名（默认 <repo>/deploy/out/cls-netname/，--out 可指他处）
自检：输出件数须为 6，⛔多⛔少（fail-closed）
用法：python deploy/derive_cls_netname.py [--out DIR] [--check DIR]
  --check DIR  将输出与 DIR 中在役净名逐件比对 sha256（逐字节一门）
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

PAIRS = [
    ("TDCA-REG-CLS-001-闭环结算条例（人读版）V1.0-FROZEN.md", "闭环结算条例.md"),
    ("TDCA-MGT-CLS-001-闭环结算管理办法（人读版）V1.0-FROZEN.md", "闭环结算管理办法.md"),
    ("TDCA-SPEC-CLS-OPS-001-闭环结算操作规范（人读版）V1.0-FROZEN.md", "闭环结算操作规范.md"),
    ("TDCA-FLOW-CLS-001-闭环结算流程（人读版）V1.0-FROZEN.md", "闭环结算流程.md"),
    ("TDCA-TPL-CLS-001-闭环结算模板集（人读版）V1.0-FROZEN.md", "闭环结算模板集.md"),
    ("TDCA-LIST-CLS-MAT-001-闭环结算材料清单（人读版）V1.0-FROZEN.md", "闭环结算材料清单.md"),
]

SIGN_RE = re.compile(r"^\*Reasonix（智库侧）·.*·\s*`?\d{4}-\d{2}-\d{2}`?（\+08）\*$")
TITLE_RE = re.compile(r"^#\s+(.+?)（人读版）\s*$")


def derive(src: bytes) -> bytes:
    lines = src.decode("utf-8").split("\n")
    m = TITLE_RE.match(lines[0])
    if not m:
        raise ValueError(f"首行题名不合规格: {lines[0]!r}")
    out = [f"# 《{m.group(1)}》", ""]
    # 2) 剥件号头块：删全部 `> ` 引用行（六件实证其均位于头部块，正文无引用行）
    body = [ln for ln in lines[1:] if not ln.startswith("> ")]
    # 题名后原空行（头块前后各一）压至恰一行（out 已置一空行，故剥尽前导空行）
    while body and body[0].strip() == "":
        body.pop(0)
    # 3) 剥文末署名行（日期可带反引号）；署名前空行保留（在役形态尾有空行）
    while body and body[-1].strip() == "":
        body.pop()
    if body and SIGN_RE.match(body[-1]):
        body.pop()
        body.append("")
    out.extend(body)
    result = "\n".join(out)
    if not result.endswith("\n"):
        result += "\n"
    return result.encode("utf-8")


def sha16(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None, help="输出目录（默认 <repo>/deploy/out/cls-netname/）")
    ap.add_argument("--check", default=None, help="在役净名目录：逐件比对 sha256")
    args = ap.parse_args()

    repo = Path(__file__).resolve().parents[1]
    src_dir = repo / "docs" / "regulations"
    out_dir = Path(args.out) if args.out else repo / "deploy" / "out" / "cls-netname"
    out_dir.mkdir(parents=True, exist_ok=True)

    made = []
    for src_name, dst_name in PAIRS:
        src = src_dir / src_name
        if not src.is_file():
            print(f"FATAL 正本缺失: {src}", file=sys.stderr)
            return 2
        data = derive(src.read_bytes())
        (out_dir / dst_name).write_bytes(data)
        made.append((dst_name, len(data), sha16(data)))

    # 自检：输出件数须 6，⛔多⛔少
    actual = sorted(p.name for p in out_dir.glob("*.md"))
    if len(actual) != 6 or actual != sorted(d for d, _, _ in made):
        print(f"FATAL 自检失败: 输出 {len(actual)} 件（须恰 6）: {actual}", file=sys.stderr)
        return 2
    print(f"自检过: 输出恰 6 件 → {out_dir}")

    for name, size, h in made:
        print(f"  {name}  {size} B  sha256_16={h}")

    if args.check:
        ok = True
        for dst_name, size, h in made:
            live = Path(args.check) / dst_name
            if not live.is_file():
                print(f"  [缺] {dst_name} 在役目录无此件")
                ok = False
                continue
            lh = sha16(live.read_bytes())
            same = "同" if lh == h else "不同"
            if lh != h:
                ok = False
            print(f"  [{same}] {dst_name}  重跑={h}  在役={lh}")
        print("比对结论:", "六件全同（逐字节一致）" if ok else "存在不同（如实见上，⛔以近似交代）")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
