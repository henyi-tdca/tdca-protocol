# -*- coding: utf-8 -*-
"""SINGSRC-001（L1-SI-239）制度族两面清单单源对账断言。

NOTICEFAM-001（L1SI242，GSEQ-9943）改口径：源层分类——REG_DOCS 105 ＝
REGULATION_DOCS（class:regulation·100·CCHKPACK-PUBLISH-001 后）＋ NOTICE_DOCS（class:notice·5）；
两族各自两面件数差为 0（异即红＝构建失败，fail-closed，⛔仅日志告警）：

断言（异即红＝构建失败，fail-closed，⛔仅日志告警）：
  1. 三面同集（按族）：库面白名单键 ＝ 公开面件名 ＝ 源层分类派生集合；
     两族不交、并集＝REG_DOCS（105＝100＋5·另编非撤除·CCHKPACK-PUBLISH-001 后）
  2. 两族各自两面件数差为 0（含 .md/.yaml 分档差亦为 0）
  3. 源内零重复、固化 sha256_16 形态合法且两面哈希出自同一源
  4. 公开面件序＝源分类派生序（单源派生未静默重排）
"""
import os

import library_ops
import public_docs_ops
from reg_docs_manifest import REG_DOCS, REGULATION_DOCS, NOTICE_DOCS


def test_reg_corpus_single_source_three_faces_same_set():
    lib = set(library_ops._REG_WHITELIST)
    pub = set(public_docs_ops._PUBLIC_DOCS["regulation"])
    man = {f for f, _ in REGULATION_DOCS}
    assert lib == pub == man, (
        f"制度族三面集合分叉：库面独有 {sorted(lib - man)}，公开面独有 {sorted(pub - man)}，"
        f"源独有 {sorted(man - lib | man - pub)}")
    # NOTICEFAM-001：notice 族三面同集
    lib_n = set(library_ops._NOTICE_WHITELIST)
    pub_n = set(public_docs_ops._PUBLIC_DOCS["notice"])
    man_n = {f for f, _ in NOTICE_DOCS}
    assert lib_n == pub_n == man_n, (
        f"notice 族三面集合分叉：库面独有 {sorted(lib_n - man_n)}，"
        f"公开面独有 {sorted(pub_n - man_n)}，源独有 {sorted(man_n - lib_n | man_n - pub_n)}")
    # 两族不交、并集＝REG_DOCS（另编非撤除：91＝86＋5）
    all_src = {f for f, _ in REG_DOCS}
    assert man.isdisjoint(man_n), f"两族交非空：{sorted(man & man_n)}"
    assert man | man_n == all_src, "两族并集≠REG_DOCS（分类须穷举源，⛔ 造件/丢件）"
    assert len(REG_DOCS) == len(REGULATION_DOCS) + len(NOTICE_DOCS) == 105


def test_reg_corpus_two_faces_count_diff_zero():
    for fam, wl, pub_key in (
        ("regulation", library_ops._REG_WHITELIST, "regulation"),
        ("notice", library_ops._NOTICE_WHITELIST, "notice"),
    ):
        n_lib = len(wl)
        n_pub = len(public_docs_ops._PUBLIC_DOCS[pub_key])
        assert n_lib == n_pub, (
            f"{fam} 两面件数差非 0：库 {n_lib}／公开 {n_pub}")
        for ext in (".md", ".yaml"):
            a = sum(1 for k in wl if k.endswith(ext))
            b = sum(1 for n in public_docs_ops._PUBLIC_DOCS[pub_key] if n.endswith(ext))
            assert a == b, f"{fam} {ext} 分档差非 0：库 {a}／公开 {b}"
    assert len(REGULATION_DOCS) == 100 and len(NOTICE_DOCS) == 5


def test_reg_corpus_sha_belongs_to_source():
    src = dict(REG_DOCS)
    assert len(src) == len(REG_DOCS), "源内件名重复（import 闸应已拦，双保险）"
    for fname, sha in REG_DOCS:
        assert len(sha) == 16 and all(c in "0123456789ABCDEF" for c in sha), fname
        wl = (library_ops._REG_WHITELIST if fname in library_ops._REG_WHITELIST
              else library_ops._NOTICE_WHITELIST)
        assert wl[fname] == sha, f"{fname} 库面哈希非源值"


def test_reg_corpus_public_order_follows_source():
    assert list(public_docs_ops._PUBLIC_DOCS["regulation"]) == \
        [f for f, _ in REGULATION_DOCS], "制度族公开面件序非源分类派生序（须由唯一源派生，⛔静默重排）"
    assert list(public_docs_ops._PUBLIC_DOCS["notice"]) == \
        [f for f, _ in NOTICE_DOCS], "notice 族公开面件序非源分类派生序（须由唯一源派生，⛔静默重排）"


def test_reg_corpus_manifest_files_exist_on_station():
    """存在性锚：源件名逐件在站机实目录中存在（反例实证用）。

    两面都由源机械派生，单删源项三面同删仍相等——三面互锚拦不住「源少了一项」。
    故锚到独立事实：站机 /root/tdca/docs/regulations/（容器 /docs/regulations）实目录
    （notice 五件另编非撤除、仍在同目录，本锚覆盖全 91 件）。
    目录可由环境变量 TDCA_REG_DIR 指定；不存在则本测跳过（三面互锚四条仍恒生效）。
    """
    reg_dir = os.environ.get("TDCA_REG_DIR", "/docs/regulations")
    if not os.path.isdir(reg_dir):
        import pytest
        pytest.skip(f"站机实目录不可达：{reg_dir}（三面互锚四条仍生效）")
    missing = [f for f, _ in REG_DOCS if not os.path.isfile(os.path.join(reg_dir, f))]
    assert not missing, f"源件名在站机实目录缺失（源与实存分叉）：{missing}"
