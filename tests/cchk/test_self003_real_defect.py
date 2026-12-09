# -*- coding: utf-8 -*-
"""SELF-003 真实缺陷回归：检查器对仓库现状应报 yellow（跨文档矛盾仍在）。

样例来源（TDCA-ASSESS-L1SI246-CCHKSEM-R-001 直核确认）：
- lean-tdca/README.md M-4 行两说并存／第 84 行「现存 0 处／原载 5 处」；
- CLAIMS-MATRIX.md A 区「本机已机验」与 C-3 行「[proof: pending]」。

若将来三文档矛盾修复，本测试应翻 green——届时须同步改此期望（回归样例即尺）。
"""
from __future__ import annotations

from pathlib import Path

from tools.cchk.evaluator import check_cross_document_consistency
from tools.cchk.schema import CheckState

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS = {
    "lean-tdca/README.md": REPO_ROOT / "core-go" / "docs" / "formal-proofs" / "lean-tdca" / "README.md",
    "CLAIMS-MATRIX.md": REPO_ROOT / "core-go" / "docs" / "formal-proofs" / "CLAIMS-MATRIX.md",
}


def test_self003_real_defect_reports_yellow():
    texts = {name: path.read_text(encoding="utf-8") for name, path in DOCS.items()}
    state, note = check_cross_document_consistency(texts)
    assert state == CheckState.YELLOW
    assert "sorry_count" in note  # 逐键列示：同事实多取值并存


def test_self003_consistent_docs_green():
    ok = "主工程 sorry=0；✅ 本机已机验"
    state, _ = check_cross_document_consistency({"a.md": ok, "b.md": ok})
    assert state == CheckState.GREEN
