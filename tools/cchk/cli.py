# -*- coding: utf-8 -*-
"""CCHK 命令行（PR-2：check／index／lint 三子命令）。

用法：
  python tools/cchk/cli.py lint --pack protocols/cchk/compliance-core
  python tools/cchk/cli.py index --pack protocols/cchk/compliance-core [--out index.json]
  python tools/cchk/cli.py check --pack protocols/cchk/compliance-core --case case.yaml --out r.json
  python tools/cchk/cli.py check ... --nca nca-archives/cchk   # 候选期内内部试跑读数

index 为工具生成（⛔手写 index）：由 pack.yaml 所载规则集现算，确定性输出。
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


def _index_markdown(index: dict) -> str:
    """人读页（工具生成，⛔手写）：表格行数═规则条目数（S-7 人读机读同源）。"""

    def esc(s) -> str:
        return str(s).replace("|", "\\|")

    lines = [
        "# CCHK 规则索引（人读页）",
        "",
        "<!-- 工具生成：python tools/cchk/cli.py index --pack protocols/cchk/compliance-core --md <本文件>；"
        "⛔手写。与机读 index 同源自 pack.yaml 现算（确定性），表格数据行数═规则条目数（S-7） -->",
        "",
        f"- 规则包：`{index['pack']}` v{index['rule_pack_version']}（{index['pack_status']}）",
        f"- 裁定件号：{index['adjudication']}",
        f"- 规则数：**{index['rule_count']}**（本表数据行数同源一致）",
        "",
        "| 规则号 | 题名 | 法源 | 条文 | 版本 | 核验档 | 失败级 | 归属 | 要素类 | 法源层 | 适用环 |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in index["rules"]:
        lines.append(
            "| {id} | {title} | {law} | {article} | {law_version} | {vl} | {on_fail} | {owner} | {ec} | {ll} | {rings} |".format(
                id=esc(r["id"]), title=esc(r["title"]), law=esc(r["law"]),
                article=esc(r["article"]), law_version=esc(r["law_version"]),
                vl=esc(r["verification_level"]), on_fail=esc(r["on_fail"]),
                owner=esc(r["owner"]), ec=esc(r["element_class"]), ll=esc(r["law_layer"]),
                rings=esc("、".join(r["applies_to"])),
            )
        )
    lines.append("")
    return "\n".join(lines)


def _cmd_index(pack: Path, out: Path | None, md: Path | None = None) -> int:
    """工具生成规则索引：现算、确定性（按规则号排序，无时钟无随机）。"""
    meta, rules = load_pack(pack / "pack.yaml")
    rows = []
    for r in sorted(rules, key=lambda x: x.id):
        rows.append({
            "id": r.id,
            "title": r.title,
            "law": r.law,
            "article": r.article,
            "law_version": r.law_version,
            "verification_level": r.verification_level.value,
            "on_fail": r.on_fail.value,
            "owner": r.owner.value,
            "element_class": r.element_class.value,
            "law_layer": r.law_layer.value,
            "applies_to": list(r.applies_to),
            "fixtures": sorted(r.fixtures.keys()),
            "source": {"doc": r.source.doc, "registry": r.source.registry, "clause": r.source.clause},
        })
    index = {
        "pack": meta.get("pack"),
        "rule_pack_version": meta.get("version"),
        "pack_status": meta.get("status"),
        "adjudication": meta.get("adjudication"),
        "rule_count": len(rows),
        "rules": rows,
    }
    text = json.dumps(index, ensure_ascii=False, indent=2)
    print(text)
    if out:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"saved: {out}", file=sys.stderr)
    if md:
        md = Path(md)
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(_index_markdown(index), encoding="utf-8")
        print(f"saved: {md}", file=sys.stderr)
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

    p_index = sub.add_parser("index")
    p_index.add_argument("--pack", type=Path, required=True)
    p_index.add_argument("--out", type=Path, default=None)
    p_index.add_argument("--md", type=Path, default=None,
                         help="人读页（Markdown）输出路径：表格行数═规则条目数（S-7）")

    p_check = sub.add_parser("check")
    p_check.add_argument("--pack", type=Path, required=True)
    p_check.add_argument("--case", type=Path, required=True)
    p_check.add_argument("--out", type=Path, default=None)
    p_check.add_argument("--nca", type=Path, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "lint":
        return _cmd_lint(args.pack)
    if args.cmd == "index":
        return _cmd_index(args.pack, args.out, args.md)
    if args.cmd == "check":
        return _cmd_check(args.pack, args.case, args.out, args.nca)
    return 2


if __name__ == "__main__":
    sys.exit(main())
