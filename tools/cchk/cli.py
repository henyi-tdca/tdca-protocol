# -*- coding: utf-8 -*-
"""CCHK 命令行（PR-2：check／lint；index 随 PR-3 规则索引落地）。

用法：
  python tools/cchk/cli.py lint --pack protocols/cchk/compliance-core
  python tools/cchk/cli.py check --pack protocols/cchk/compliance-core --case case.yaml --out r.json
  python tools/cchk/cli.py check ... --nca nca-archives/cchk   # 候选期内内部试跑读数
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

if __package__ in (None, ""):  # 支持 python tools/cchk/cli.py 直跑（甲件验收命令形态）
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.cchk.evaluator import evaluate_case
    from tools.cchk.loader import LoadError, load_pack
    from tools.cchk.report import build_report, save_report, write_nca
else:
    from .evaluator import evaluate_case
    from .loader import LoadError, load_pack
    from .report import build_report, save_report, write_nca


def _cmd_lint(pack: Path) -> int:
    try:
        meta, rules = load_pack(pack / "pack.yaml")
    except LoadError as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 1
    print(f"{len(rules)} rules loaded, 0 rejected (pack={meta.get('pack')} v{meta.get('version')})")
    return 0


def _cmd_check(pack: Path, case: Path, out: Path | None, nca: Path | None) -> int:
    meta, rules = load_pack(pack / "pack.yaml")
    inputs = yaml.safe_load(case.read_text(encoding="utf-8")) or {}
    levels = inputs.get("规则包", None)  # 包级检查：输入保留，levels 另传
    evaluations = evaluate_case(rules, inputs, levels=levels)
    report = build_report(meta, meta.get("digest"), evaluations)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    if out:
        save_report(report, out)
        print(f"saved: {out}", file=sys.stderr)
    if nca:
        path = write_nca(report, nca)
        print(f"nca: {path}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cchk")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_lint = sub.add_parser("lint")
    p_lint.add_argument("--pack", type=Path, required=True)

    p_check = sub.add_parser("check")
    p_check.add_argument("--pack", type=Path, required=True)
    p_check.add_argument("--case", type=Path, required=True)
    p_check.add_argument("--out", type=Path, default=None)
    p_check.add_argument("--nca", type=Path, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "lint":
        return _cmd_lint(args.pack)
    if args.cmd == "check":
        return _cmd_check(args.pack, args.case, args.out, args.nca)
    return 2


if __name__ == "__main__":
    sys.exit(main())
