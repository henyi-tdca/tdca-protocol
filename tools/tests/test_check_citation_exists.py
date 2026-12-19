# -*- coding: utf-8 -*-
"""tools/check_citation_exists.py 名单分支单测（CITE103-002）。

⛔ 本文件源码内不直接书写完整 TDCA 件号字面量（用拼接构造），
以免单测文件自身被真实仓扫描计入未在位净量。
"""
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "tools" / "check_citation_exists.py"


def _ref(mid):
    return "TDCA-RULING-" + mid + "-001"


def _run(root):
    p = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root)],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert p.returncode == 0, p.stderr
    return p.stdout


def test_gov_list_in_place_and_non_list_unchanged(tmp_path):
    gov_dir = tmp_path / "docs" / "ops"
    gov_dir.mkdir(parents=True)
    in_gov = _ref("ZZGOVIN")
    out_gov = _ref("ZZGOVOUT")
    exempt_ref = "TDCA-HANDOFF-" + "ZZEXEMPT" + "-001"
    repo_ref = _ref("ZZINREPO")

    (gov_dir / "citation-governance-list.txt").write_text(
        in_gov + "\n", encoding="utf-8", newline="\n"
    )
    (gov_dir / "citation-external-allowlist.txt").write_text(
        exempt_ref + "\nEXT-HANDOFF\n", encoding="utf-8", newline="\n"
    )
    # 仓内文件名在位的一件＋正文引用四件（名单内、名单外、豁免、文件名在位）
    (tmp_path / (repo_ref + "-x.md")).write_text("占位\n", encoding="utf-8")
    (tmp_path / "refs.md").write_text(
        "\n".join([in_gov, out_gov, exempt_ref, repo_ref]) + "\n", encoding="utf-8"
    )

    out = _run(tmp_path)
    # 名单内件号判在位：计入在位引用（1 文件名在位 + 1 名单 = 2），不进未在位与豁免
    assert "在位引用：2 件号" in out
    assert "未在位引用 1 条（毛量）／豁免 1 条" in out
    missing_sec = out.split("== 未在位引用清单 ==")[1].split("== 豁免命中 ==")[0]
    assert out_gov in missing_sec
    assert in_gov not in missing_sec
    assert exempt_ref not in missing_sec
    exempt_sec = out.split("== 豁免命中 ==")[1]
    assert exempt_ref in exempt_sec
    assert in_gov not in exempt_sec


def test_repo_governance_list_is_148_exact():
    p = REPO_ROOT / "docs" / "ops" / "citation-governance-list.txt"
    raw = p.read_bytes()
    assert b"\r" not in raw
    lines = raw.decode("utf-8").splitlines()
    assert len(lines) == 148
    assert len(set(lines)) == 148
    assert all(l.startswith("TDCA-") and " " not in l for l in lines)
