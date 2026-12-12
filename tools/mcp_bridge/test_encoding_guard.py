# -*- coding: utf-8 -*-
"""ENG1-001 A件回归：mcp_bridge 编码守卫三态实测（正常／非 UTF-8 代理字符／空输入）。

跑法：python -m pytest tools/mcp_bridge/test_encoding_guard.py -q
或直跑：python tools/mcp_bridge/test_encoding_guard.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from tools.mcp_bridge.trispace import card_fingerprint  # noqa: E402
from tools.mcp_bridge.official_invoke import _salted_source  # noqa: E402
from tools.mcp_bridge.watermark import Watermark  # noqa: E402

SURROGATE = "\ud800"  # lone surrogate：json.dumps 可承载、.encode() 必炸


def _t(name, fn):
    try:
        fn()
        print(f"PASS {name}")
        return True
    except AssertionError as e:
        print(f"FAIL {name}: {e}")
        return False


def main() -> int:
    ok = True

    # ── card_fingerprint（纯函数层）──
    def fp_normal():
        r = card_fingerprint({"name": "测试卡", "n": 1})
        assert isinstance(r, str) and len(r) == 16, r
    ok &= _t("card_fingerprint 正常", fp_normal)

    def fp_surrogate():
        try:
            card_fingerprint({"bad": SURROGATE})
        except ValueError:
            return
        raise AssertionError("未抛 ValueError（裸 encode 崩路面仍在）")
    ok &= _t("card_fingerprint 非UTF-8→ValueError", fp_surrogate)

    def fp_empty():
        r = card_fingerprint({})
        assert isinstance(r, str) and len(r) == 16, r
    ok &= _t("card_fingerprint 空输入", fp_empty)

    # ── _salted_source（纯函数层）──
    def ss_normal():
        r = _salted_source("a" * 16, "req-1")
        assert r.startswith("sha256:") and len(r) == 23, r
    ok &= _t("_salted_source 正常", ss_normal)

    def ss_surrogate():
        try:
            _salted_source("a" * 16, SURROGATE)
        except ValueError:
            return
        raise AssertionError("未抛 ValueError")
    ok &= _t("_salted_source 非UTF-8→ValueError", ss_surrogate)

    def ss_empty():
        r = _salted_source("a" * 16, "")
        assert r.startswith("sha256:"), r
    ok &= _t("_salted_source 空输入", ss_empty)

    # ── Watermark.stamp（存证层：上抛＋零半落证）──
    def wm_normal():
        with tempfile.TemporaryDirectory() as d:
            wm = Watermark(Path(d))
            doc = wm.stamp("tester", "tdca:echo", {"x": 1}, "输出", space_id="SBX")
            assert doc["NCA-ID"].startswith("NCA-MCP-"), doc
            assert len(list(Path(d).glob("NCA-MCP-*.yaml"))) == 1
    ok &= _t("Watermark.stamp 正常（落 1 件）", wm_normal)

    def wm_surrogate():
        with tempfile.TemporaryDirectory() as d:
            wm = Watermark(Path(d))
            try:
                wm.stamp("tester", "tdca:echo", {"bad": SURROGATE}, "输出", space_id="SBX")
            except RuntimeError:
                pass
            else:
                raise AssertionError("未抛 RuntimeError")
            # 关键：拒绝时零落证（链保持一致）
            n = len(list(Path(d).glob("NCA-MCP-*.yaml")))
            assert n == 0, f"拒绝后落了 {n} 件（半落证）"
    ok &= _t("Watermark.stamp 非UTF-8→RuntimeError 且零落证", wm_surrogate)

    def wm_empty():
        with tempfile.TemporaryDirectory() as d:
            wm = Watermark(Path(d))
            doc = wm.stamp("tester", "tdca:echo", {}, "", space_id="SBX")
            assert doc["NCA-ID"].startswith("NCA-MCP-"), doc
    ok &= _t("Watermark.stamp 空输入", wm_empty)

    print("ALL PASS" if ok else "SOME FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
