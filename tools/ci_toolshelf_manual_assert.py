# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
"""TOOLSHELF-B5：手册机读断言 MA-1~MA-9 可跑校验器。

用法：python tools/ci_toolshelf_manual_assert.py [--root <repo根>]
退出码：0=全 PASS；1=有 FAIL（逐条打印）。

MA-8 为「可执行」判据：python/cli 型 entrypoints 逐条 dry-run 须退出码 0；
doc 型验包内件在。dry-run 于临时目录解包进行，不触真实信箱/数据。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

INTERNAL_MARKS = ("L1-SI", "Reasonix", "GSEQ", "NCA-")


def _load_yaml(path: Path):
    import yaml

    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _extract(zf: Path, dest: Path) -> Path:
    with zipfile.ZipFile(zf) as z:
        z.extractall(dest)
    tops = [p for p in dest.iterdir() if p.is_dir()]
    return tops[0] if len(tops) == 1 else dest


class Runner:
    """MA-8 dry-run 执行器：按包预置 dry-run 命令（解包临时目录内跑）。"""

    NEED = {  # 包id -> 需要的 zip 基名
        "A-2": ["tdca-microtax-A2-v1.0", "tdca-nsfl-compiler-A3-v1.1"],
        "A-3": ["tdca-nsfl-compiler-A3-v1.1"],
        "A-4": ["tdca-cert-tool-A4-v1.0"],
        "A-5": ["tdca-call-rules-A5-v1.0"],
        "A-1": ["tdca-govtools-A1-v1.0"],
        "A-6": ["tdca-legal-agent-A6-v1.0", "tdca-nsfl-compiler-A3-v1.1"],
        "MB-SPEC": ["tdca-mailbox-spec-v1.0"],
        "MB-REFIMPL": ["tdca-mailbox-refimpl-v1.0"],
        "MB-BUNDLE": ["tdca-mailbox-bundle-v1.0"],
    }

    def __init__(self, downloads: Path):
        self.downloads = downloads
        self.tmp = Path(tempfile.mkdtemp(prefix="tshelf-ma8-"))
        self.dirs: dict[str, Path] = {}

    def pkg_dir(self, zip_base: str) -> Path:
        if zip_base not in self.dirs:
            self.dirs[zip_base] = _extract(
                self.downloads / f"{zip_base}.zip", self.tmp / zip_base)
        return self.dirs[zip_base]

    def dry_runs(self, pkg: dict) -> list[tuple[str, list[str], Path, str]]:
        """返回 [(描述, argv, cwd, extra_env_path)]。"""
        pid = pkg["id"]
        out = []
        pyexe = sys.executable
        if pid == "A-2":
            mt = self.pkg_dir("tdca-microtax-A2-v1.0")
            ns = self.pkg_dir("tdca-nsfl-compiler-A3-v1.1")
            env = f"{mt}{os_pathsep()}{ns}"
            out.append(("python:MicroTaxCalculator.compute_taxes",
                        [pyexe, "-c",
                         "from microtax.models import MicroDelivery;"
                         "from microtax.tax_calculator import MicroTaxCalculator;"
                         "r = MicroTaxCalculator().compute_taxes(MicroDelivery("
                         "delivery_id='ma8', scene='micro-delivery', value=1000.0));"
                         "print('MA8-A2-OK', r.total)"],
                        mt, env))
            out.append(("cli:python -m microtax --help",
                        [pyexe, "-m", "microtax", "--help"], mt, env))
        elif pid == "A-3":
            ns = self.pkg_dir("tdca-nsfl-compiler-A3-v1.1")
            out.append(("cli:python -m nsfl_compiler --help",
                        [pyexe, "-m", "nsfl_compiler", "--help"], ns, str(ns)))
        elif pid == "A-4":
            d = self.pkg_dir("tdca-cert-tool-A4-v1.0")
            out.append(("cli:python cert_l1.py --help",
                        [pyexe, "cert_l1.py", "--help"], d, ""))
        elif pid == "A-5":
            d = self.pkg_dir("tdca-call-rules-A5-v1.0")
            out.append(("cli:engine/call_rules_engine.py --help",
                        [pyexe, "engine/call_rules_engine.py", "--help"], d, ""))
        elif pid == "A-1":
            d = self.pkg_dir("tdca-govtools-A1-v1.0")
            for script in ("_nca_chain_verify_v1.py",
                           "_mailbox_ledger_v1.py", "_ops_daily_v1.py"):
                out.append((f"cli:python {script} --help",
                            [pyexe, script, "--help"], d, ""))
        elif pid == "A-6":
            la = self.pkg_dir("tdca-legal-agent-A6-v1.0")
            ns = self.pkg_dir("tdca-nsfl-compiler-A3-v1.1")
            out.append(("python:import legal_agent.interface",
                        [pyexe, "-c", "import legal_agent.interface; print('MA8-A6-OK')"],
                        la, f"{la}{os_pathsep()}{ns}"))
        elif pid == "MB-SPEC":
            d = self.pkg_dir("tdca-mailbox-spec-v1.0")
            out.append(("doc:README.md 在包内", [], d, ""))
        elif pid == "MB-REFIMPL":
            d = self.pkg_dir("tdca-mailbox-refimpl-v1.0")
            box = self.tmp / "ma8-box"
            (box / "_MAILBOX" / "TO-EXEC").mkdir(parents=True, exist_ok=True)
            for b in ("FROM-EXEC", "TO-WB", "FROM-WB", "DONE"):
                (box / "_MAILBOX" / b).mkdir(exist_ok=True)
            out.append(("cli:_mailbox_ledger_v1.py --check --mailbox-root <空箱>",
                        [pyexe, "_mailbox_ledger_v1.py", "--check",
                         "--mailbox-root", str(box)], d, ""))
            out.append(("cli:_mailbox_drop_v1.py 投放空箱",
                        [pyexe, "_mailbox_drop_v1.py", "--file", "README.md",
                         "--to", "TO-EXEC", "--mailbox-root", str(box / "_MAILBOX")], d, ""))
        elif pid == "MB-BUNDLE":
            d = self.pkg_dir("tdca-mailbox-bundle-v1.0")
            root = self.tmp / "ma8-init"
            root.mkdir(exist_ok=True)
            out.append(("cli:_mailbox_init_v1.py --mailbox-root <临时>",
                        [pyexe, "_mailbox_init_v1.py", "--mailbox-root", str(root)], d, ""))
        return out


def os_pathsep() -> str:
    import os
    return os.pathsep


def run_ma8(runner: Runner, pkg: dict) -> list[str]:
    fails = []
    env_base = None
    import os
    for desc, argv, cwd, env_extra in runner.dry_runs(pkg):
        if not argv:  # doc 型：验件在
            target = cwd / "README.md"
            if not target.is_file():
                fails.append(f"{pkg['id']} {desc}: README.md 不在包内")
            continue
        env = dict(os.environ)
        if env_extra:
            env["PYTHONPATH"] = env_extra + os.pathsep + env.get("PYTHONPATH", "")
        p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=120)
        if p.returncode != 0:
            tail = (p.stderr or p.stdout).decode("utf-8", "replace")[-160:]
            fails.append(f"{pkg['id']} {desc}: exit={p.returncode} ({tail})")
    return fails


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    args = ap.parse_args()
    root = Path(args.root)
    downloads = root / "true-source/tdca-site/public/downloads"
    yaml_path = downloads / "tdca-man-tools-v1.0.yaml"
    md_path = downloads / "tdca-man-tools-v1.0.md"
    doc = _load_yaml(yaml_path)
    md = md_path.read_text(encoding="utf-8")
    packages = doc["packages"]
    results: dict[str, bool] = {}
    detail: dict[str, str] = {}

    def check(ma_id: str, ok: bool, note: str = ""):
        results[ma_id] = ok
        detail[ma_id] = note

    exp = {a["id"]: a["expect"] for a in doc["machine_assertions"]}
    check("MA-1", len(packages) == exp["MA-1"], f"packages={len(packages)} expect={exp['MA-1']}")
    check("MA-2", len(doc["boundaries"]) == exp["MA-2"],
          f"boundaries={len(doc['boundaries'])} expect={exp['MA-2']}")
    miss = [p["name"] for p in packages
            if "deps" not in p or "sha256_16" not in p or not p.get("sha256_16")]
    check("MA-3", not miss, f"缺deps/sha256_16: {miss or '无'}")
    md_names = set(re.findall(r"`(tdca-[a-z0-9-]+)`", md))
    yaml_names = {p["name"] for p in packages}
    check("MA-4", md_names == yaml_names,
          f"md-only={sorted(md_names - yaml_names)} yaml-only={sorted(yaml_names - md_names)}")
    hits = [m for m in INTERNAL_MARKS if m in md]
    check("MA-5", not hits and exp["MA-5"] == 0, f"命中: {hits or '无'}")
    miss = [p["name"] for p in packages if not p.get("capabilities")]
    check("MA-6", not miss, f"空capabilities: {miss or '无'}")
    miss = [p["name"] for p in packages
            if not p.get("when_to_use") or not p.get("when_not_to_use")]
    check("MA-7", not miss, f"空when_to_use/not: {miss or '无'}")
    runner = Runner(downloads)
    fails8: list[str] = []
    for pkg in packages:
        eps = pkg.get("entrypoints") or []
        if not eps:
            fails8.append(f"{pkg['id']}: entrypoints 为空")
            continue
        fails8.extend(run_ma8(runner, pkg))
    check("MA-8", not fails8, f"FAIL {len(fails8)} 条" if fails8 else "全 entrypoints dry-run 退出 0")
    bad = []
    bmap = {b["id"]: b["rule"] for b in doc["boundaries"]}
    for pkg in packages:
        for s in pkg.get("safety", []):
            if s not in bmap:
                bad.append(f"{pkg['id']}→{s}")
    check("MA-9", not bad, f"悬空safety引用: {bad or '无'}")

    ok_all = True
    for ma_id in sorted(results):
        mark = "PASS" if results[ma_id] else "FAIL"
        if not results[ma_id]:
            ok_all = False
        print(f"{ma_id} {mark}  {detail[ma_id]}")
    if fails8:
        for f_ in fails8:
            print(f"  MA-8 明细: {f_}")
    print("TOOLSHELF-MA:", "ALL-PASS" if ok_all else "HAS-FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
