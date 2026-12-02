# -*- coding: utf-8 -*-
"""SINGSRC-001（L1-SI-239）制度族两面清单单源对账断言。

断言（异即红＝构建失败，fail-closed，⛔仅日志告警）：
  1. 三面同集：库面白名单键 ＝ 公开面 regulation 件名 ＝ 唯一源件名集合
  2. 两面件数差为 0（含 .md/.yaml 分档差亦为 0）
  3. 源内零重复、固化 sha256_16 形态合法且两面哈希出自同一源
  4. 公开面件序＝源序（单源派生未静默重排）
"""
import os

import library_ops
import public_docs_ops
from reg_docs_manifest import REG_DOCS


def test_reg_corpus_single_source_three_faces_same_set():
    lib = set(library_ops._REG_WHITELIST)
    pub = set(public_docs_ops._PUBLIC_DOCS["regulation"])
    man = {f for f, _ in REG_DOCS}
    assert lib == pub == man, (
        f"三面集合分叉：库面独有 {sorted(lib - man)}，公开面独有 {sorted(pub - man)}，"
        f"源独有 {sorted(man - lib | man - pub)}")


def test_reg_corpus_two_faces_count_diff_zero():
    n_lib = len(library_ops._REG_WHITELIST)
    n_pub = len(public_docs_ops._PUBLIC_DOCS["regulation"])
    n_src = len(REG_DOCS)
    assert n_lib == n_pub == n_src, (
        f"两面件数差非 0：库 {n_lib}／公开 {n_pub}／源 {n_src}")
    for ext in (".md", ".yaml"):
        a = sum(1 for k in library_ops._REG_WHITELIST if k.endswith(ext))
        b = sum(1 for n in public_docs_ops._PUBLIC_DOCS["regulation"] if n.endswith(ext))
        assert a == b, f"{ext} 分档差非 0：库 {a}／公开 {b}"


def test_reg_corpus_sha_belongs_to_source():
    src = dict(REG_DOCS)
    assert len(src) == len(REG_DOCS), "源内件名重复（import 闸应已拦，双保险）"
    for fname, sha in REG_DOCS:
        assert len(sha) == 16 and all(c in "0123456789ABCDEF" for c in sha), fname
        assert library_ops._REG_WHITELIST[fname] == sha, f"{fname} 库面哈希非源值"


def test_reg_corpus_public_order_follows_source():
    assert list(public_docs_ops._PUBLIC_DOCS["regulation"]) == [f for f, _ in REG_DOCS], \
        "公开面件序非源序（须由唯一源派生，⛔静默重排）"


def test_reg_corpus_manifest_files_exist_on_station():
    """存在性锚：源件名逐件在站机实目录中存在（反例实证用）。

    两面都由源机械派生，单删源项三面同删仍相等——三面互锚拦不住「源少了一项」。
    故锚到独立事实：站机 /root/tdca/docs/regulations/（容器 /docs/regulations）实目录。
    目录可由环境变量 TDCA_REG_DIR 指定；不存在则本测跳过（三面互锚四条仍恒生效）。
    """
    reg_dir = os.environ.get("TDCA_REG_DIR", "/docs/regulations")
    if not os.path.isdir(reg_dir):
        import pytest
        pytest.skip(f"站机实目录不可达：{reg_dir}（三面互锚四条仍生效）")
    missing = [f for f, _ in REG_DOCS if not os.path.isfile(os.path.join(reg_dir, f))]
    assert not missing, f"源件名在站机实目录缺失（源与实存分叉）：{missing}"
