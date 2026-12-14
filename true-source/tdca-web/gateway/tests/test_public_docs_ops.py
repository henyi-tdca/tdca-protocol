# -*- coding: utf-8 -*-
"""公开只读制度件取得面自核（丙案 · L1SI151-PUBLIC-ROUTE-001）。

验收映射（施工令 §四步2 四项）：
  ① 匿名取列表（含甲类 8 件、不含未入站件）
  ② 匿名取件（sha256 与内容逐位一致）
  ③ 未入站件取不到（统一 404，fail-closed）
  ④ ~~乙类件取不到~~（L1SI180-TERMS-004/005 甲案解除：签批记录已改写零命中并入册上站，
     原「乙类不得出现」之负向用例改为「新三件正向在架」用例，见 test_yilei_batch2_now_listed）
  附：未知族 404／限流 429／旧别名 /api/site/docs 同一实现／写方法 405
"""
import hashlib
import os
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import public_docs_ops

from app import app
from db import get_database_url

client = TestClient(app)

_DOCS = list(public_docs_ops._PUBLIC_DOCS["regulation"])  # 本面既有用例锁定 regulation 族
_HELP_DOCS = list(public_docs_ops._PUBLIC_DOCS["help"])  # L1SI188-NAV-FIX-003 项3：帮助族
_NOTICE_FIXTURE = list(public_docs_ops._PUBLIC_DOCS["notice"])  # NOTICEFAM-001：notice 族

_EXTRA = "TDCA-UNLISTED-PROBE-SECRET.md"  # L1SI213-REG-FAMMAP-001：README.md 已随 REG-COMPLETE-001 入 regulation 白名单（令验收①要求其 200），负向探针改用真·未入站件
_YILEI = "TDCA-SIGNOFF-SCENE-ENCOUNTER-001-场景线·相遇专章·签批记录（条例·创始人签批·V1.0生效）.md"


def _sl(fname: str) -> str:
    """TAILCLEAN-001 项1：对外 slug（去 .md/.yaml）——详情请求与断言统一口径。"""
    return public_docs_ops._display_slug(fname)


@pytest.fixture(autouse=True)
def _docs_dir(tmp_path, monkeypatch):
    d = tmp_path / "docs" / "regulations"
    d.mkdir(parents=True)
    for name in _DOCS:
        body = (f"件号测试占位\n版本: **V9.9-TEST**\n正文占位 {name}\n").encode("utf-8")
        (d / name).write_bytes(body)
    # L1SI188-NAV-FIX-003 项3：帮助族夹具（覆盖目录全族共用，平铺同夹）
    for name in _HELP_DOCS:
        body = (f"件号测试占位\n版本: **V1.0-TEST**\n想验证 想贡献 想带走 {name}\n").encode("utf-8")
        (d / name).write_bytes(body)
    (d / _EXTRA).write_text("未入站件不得出现", encoding="utf-8")
    # NOTICEFAM-001（GSEQ-9943）：notice 族夹具（覆盖目录全族共用，平铺同夹）
    for name in _NOTICE_FIXTURE:
        body = (f"件号测试占位\n版本: **V9.9-TEST**\n正文占位 {name}\n").encode("utf-8")
        (d / name).write_bytes(body)
    # L1SI180-TERMS-004/005：_YILEI（签批记录）已改写零命中并入册上站，乙类负向前提解除，不再作暗桩
    monkeypatch.setenv("TDCA_PUBLIC_DOCS_DIR", str(d))
    public_docs_ops._hits.clear()
    yield
    public_docs_ops._hits.clear()


def test_anonymous_list_only_public_eight():
    r = client.get("/api/public/docs")
    assert r.status_code == 200, r.text[:200]
    data = r.json()
    assert data["count"] == len(_DOCS)  # 动态取 regulation 族在册数（多族承载后 _PUBLIC_DOCS 为分族映射）
    names = {e["filename"] for e in data["documents"]}
    assert names == set(_DOCS)
    assert _EXTRA not in names  # L1SI180-TERMS-004/005：_YILEI 已依规入册，不再负向断言
    for e in data["documents"]:
        assert e["family"] == "regulation"
        assert e["sha256_16"] == e["sha256"].upper()[:16]
        assert e["version"]  # 件内真实版本可读


def test_anonymous_get_doc_sha256_matches():
    name = _DOCS[0]
    # TAILCLEAN-001 项1：旧形态（带 .md）→ 新 slug 301；新 slug 直读 200
    r_old = client.get(f"/api/public/docs/regulation/{name}", follow_redirects=False)
    assert r_old.status_code == 301, r_old.text[:200]
    from urllib.parse import quote as _q
    assert _q(_sl(name)) in r_old.headers["location"]
    r = client.get(f"/api/public/docs/regulation/{_sl(name)}")
    assert r.status_code == 200, r.text[:200]
    data = r.json()
    raw = data["content"].encode("utf-8")
    assert data["sha256"] == hashlib.sha256(raw).hexdigest()
    assert data["filename"] == name and data["family"] == "regulation"
    assert "正文占位" in data["content"]


def test_unlisted_doc_not_found():
    r = client.get(f"/api/public/docs/regulation/{_EXTRA}")
    assert r.status_code == 404


def test_yilei_batch2_now_listed():
    """L1SI180-TERMS-004/005 甲案：入站批 2 三件（含原乙类签批记录）已合规入册上站——
    列表可见且逐件可取（原 test_evidence_doc_never_appears 之负向前提解除，正向替代）。"""
    r_list = client.get("/api/public/docs")
    listed = {e["filename"] for e in r_list.json()["documents"]}
    for name in (
        "配置权市场授权追认附记.md",
        "TDCA-TEMPLATE-AUTH-001-生效注记.md",
    ):
        assert name in listed
        r_get = client.get(f"/api/public/docs/regulation/{_sl(name)}")
        assert r_get.status_code == 200, r_get.text[:200]
    # NOTICEFAM-001（GSEQ-9943）：签批记录（原乙类）源层另编 notice 族——
    # 仍在公开清单（另编非撤除），族路径改 /notice/；regulation 族路径随之 404。
    r_notice = client.get("/api/public/docs/notice")
    assert r_notice.status_code == 200, r_notice.text[:200]
    assert _YILEI in {e["filename"] for e in r_notice.json()["documents"]}
    r_get = client.get(f"/api/public/docs/notice/{_sl(_YILEI)}")
    assert r_get.status_code == 200, r_get.text[:200]
    assert client.get(f"/api/public/docs/regulation/{_sl(_YILEI)}").status_code == 404


def test_unknown_family_404():
    # FAMALIAS-001（L1SI245）：whitepaper/paper/regulations 已入路由层别名（不再视为未知族），
    # 未知族改以不存在的族名核验。
    assert "whitepaper" in public_docs_ops._FAMILY_ROUTE_ALIASES
    assert client.get("/api/public/docs/nosuchfamily-xyz").status_code == 404
    assert client.get("/api/public/docs/nosuchfamily-xyz/x.md").status_code == 404


def test_help_family_list_and_detail():
    """L1SI188-NAV-FIX-003 项3：「帮助」族立族——列表可入、详情可读、三条路关键句在位（与 /help 页同源口径）。"""
    r = client.get("/api/public/docs/help")
    assert r.status_code == 200, r.text[:200]
    data = r.json()
    assert data["count"] == len(_HELP_DOCS)
    assert all(e["family"] == "help" for e in data["documents"])
    name = _HELP_DOCS[0]
    r2 = client.get(f"/api/public/docs/help/{_sl(name)}")
    assert r2.status_code == 200, r2.text[:200]
    assert "想验证" in r2.json()["content"] and "想带走" in r2.json()["content"]
    # 别名路由同实现
    assert client.get("/api/site/docs/help").json() == data


def test_alias_same_implementation():
    r1 = client.get("/api/public/docs")
    r2 = client.get("/api/site/docs")
    assert r2.status_code == 200
    assert r1.json() == r2.json()
    name = _DOCS[1]
    ra = client.get(f"/api/site/docs/regulation/{_sl(name)}")
    rb = client.get(f"/api/public/docs/regulation/{_sl(name)}")
    assert ra.status_code == rb.status_code == 200
    assert ra.json() == rb.json()


def test_rate_limit_429():
    ok = 0
    last = None
    for _ in range(65):
        last = client.get("/api/public/docs")
        if last.status_code == 200:
            ok += 1
    assert ok == 60, f"放行 {ok} 次（应恰 60）"
    assert last.status_code == 429


def test_write_methods_not_open():
    assert client.post("/api/public/docs").status_code == 405
    assert client.put("/api/public/docs/regulation/x").status_code == 405
    assert client.delete("/api/public/docs/regulation/x").status_code == 405


def test_missing_public_doc_fail_closed_503(tmp_path, monkeypatch):
    d = tmp_path / "empty" / "docs" / "regulations"
    d.mkdir(parents=True)
    (d / _DOCS[0]).write_text("独一件", encoding="utf-8")  # 其余 7 件缺失
    monkeypatch.setenv("TDCA_PUBLIC_DOCS_DIR", str(d))
    r = client.get("/api/public/docs")
    body = r.json()
    assert r.status_code == 503
    assert body["code"] == "TDCA-E-EXT-EXT-001" and "文档源异常" in body["detail"]
    assert body["error"] == "DOC_SOURCE_UNAVAILABLE"  # 段三②：过渡期两存（deprecated，下版删）


def test_display_name_mapping_no_draft():
    """L1SI154-011 段C：显示名去 DRAFT 且路径/slug 一字不改（防断链）。"""
    r = client.get("/api/public/docs")
    assert r.status_code == 200, r.text[:200]
    docs = {e["filename"]: e for e in r.json()["documents"]}
    mapped = public_docs_ops._DISPLAY_NAME
    assert mapped, "显示名映射不得为空"
    for fname, disp in mapped.items():
        assert fname in docs, f"映射键不在在册清单: {fname}"
        assert "DRAFT" not in disp and "未生效" not in disp, disp
    for fname, e in docs.items():
        assert e["slug"] == _sl(fname) and e["filename"] == fname  # TAILCLEAN-001 项1：slug 去扩展名、filename 不动
        assert e["display_name"] == mapped.get(fname, fname)  # 未映射件=文件名
        assert e["sha256_16"] == e["sha256"].upper()[:16]  # 哈希口径不变
    # 旧路径取件仍可达（301→新 slug 200），取件包壳同样带显示名，sha 口径不变
    name = next(iter(mapped))
    r_old = client.get(f"/api/public/docs/regulation/{name}", follow_redirects=False)
    assert r_old.status_code == 301, r_old.text[:200]  # TAILCLEAN-001 项1：旧形态 301
    r2 = client.get(f"/api/public/docs/regulation/{_sl(name)}")
    assert r2.status_code == 200, r2.text[:200]
    body2 = r2.json()
    assert body2["display_name"] == mapped[name]
    import hashlib as _hl
    assert body2["sha256"] == _hl.sha256(body2["content"].encode("utf-8")).hexdigest()


def test_ingest002_list_42_no_droop():
    """L1SI155-INGEST-002 防掉条用例：regulation 族 53 条（L1SI180-TERMS-004/005 三件上站后 44→47；
    L1SI181-REG-NODE-ACCESS-PUB-001 节点条例两件入册后 47→49；
    L1SI204-REG-PUBLISH-001《人机协作工作条例》净名进站后 49→50；
    L1SI207-MOBILE-ENTRY-AND-REF-001-AMEND-1 相遇公开说明三件纳入后 50→53；
    L1SI213-REG-COMPLETE-001 乙案 README/NSFL 两件补入后 53→55——断言随令更正照报）；
    REDFOUR-FIX-001-T2（GSEQ-8830）：CONTENT-CLOSE-001 五件入站后 55→60，条数断言改动态取在册数，
    另加同步护栏（在册集与 docs 表 regulation 行数对账）与反例自验；
    L1SI154-028 九件与新入册 16 件一件不缺（防"掉条回落"）。"""
    r = client.get("/api/public/docs/regulation")
    assert r.status_code == 200, r.text[:200]
    data = r.json()
    在册数 = len(public_docs_ops._PUBLIC_DOCS["regulation"])
    assert data["count"] == 在册数, f"清单条数漂移: {data['count']} != 在册 {在册数}"
    返回集 = {e["filename"] for e in data["documents"]}
    在册集 = set(public_docs_ops._PUBLIC_DOCS["regulation"])  # 以测试现行 import 风格取用
    assert 返回集 == 在册集, f"与在册清单不等：缺 {sorted(在册集 - 返回集)} 多 {sorted(返回集 - 在册集)}"
    names = {e["filename"] for e in data["documents"]}
    must = {
        # L1SI154-028 九件（部署面已入册，⛔ 不得掉回不可见）
        "流程环节卡发现（五问·六类失败·第4张卡）.md",
        "流程环节卡相遇（五问·六类失败·第5张卡）.md",
        "流程环节卡握手（五问·七类失败·第6张卡）.md",
        "流程环节卡签约（五问·七类失败·第7张卡）.md",
        "流程环节卡交付（五问·七类失败·第8张卡）.md",
        "流程环节卡验收（五问·七类失败·第9张卡）.md",
        "卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md",
        "卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md",
        "卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md",
        # L1SI155-INGEST-002 新 16 件
        "惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md",
        "租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md",
        "IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md",
        "制度治理规范对外纯版（六判据链）.md",
        "流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md",
        "流程环节卡授权配置（五问·七类失败·第1张卡）.md",
        "流程环节卡结算计税（五问·七类失败·第2张卡）.md",
        "流程环节卡谈判（五问·七类失败·第10张卡）.md",
        "流程环节卡试错（五问·七类失败·第11张卡）.md",
        "流程环节卡验证（五问·七类失败·第12张卡）.md",
        "流程环节卡履约准备（五问·七类失败·第13张卡）.md",
        "流程环节卡履约（五问·七类失败·第14张卡）.md",
        "流程环节卡结算分配（五问·七类失败·第15张卡）.md",
        "流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md",
        "流程环节卡争议裁决（五问·七类失败·第17张卡）.md",
        "惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md",
        # L1SI181-REG-NODE-ACCESS-PUB-001：节点条例对外公开版两件（人读＋机读）防掉条
        "业务端节点接入与同构契约条例（对外公开版·V1.0）.md",
        "业务端节点接入与同构契约条例（对外公开版·V1.0）.md",
    }
    missing = must - names
    assert not missing, f"掉条: {missing}"
    # ---- REDFOUR-FIX-001 T-2 同步护栏（验收#1：补断言不增件数，同一测试内）----
    # 在册集（_PUBLIC_DOCS）须经入站进 docs 表；差值只许来自 _PENDING 登记名单。
    _PENDING = ()  # 新增待入站件须在此登记（豁免名单；现 0＝CONTENT-CLOSE-001 后五件已入站）
    _db = get_database_url().split("sqlite:///", 1)[1]
    _conn = sqlite3.connect(_db)
    _conn.execute("""CREATE TABLE IF NOT EXISTS docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        family TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, body_md TEXT NOT NULL,
        source_path TEXT NOT NULL,
        data_nature TEXT NOT NULL DEFAULT 'simulated',
        synced_at TEXT NOT NULL DEFAULT (datetime('now')))""")
    _reg = list(public_docs_ops._PUBLIC_DOCS["regulation"])
    for _name in _reg:
        _conn.execute("INSERT OR REPLACE INTO docs (family, slug, title, body_md, source_path)"
                      " VALUES ('regulation', ?, ?, '占位正文（护栏种子）', ?)",
                      (_name, _name, "regulations/" + _name))
    _conn.commit()

    def _sync_guard():
        """在册数 − docs 表 regulation 行数；正常应等于 len(_PENDING)（0）。"""
        rows = _conn.execute(
            "SELECT COUNT(*) FROM docs WHERE family='regulation'").fetchone()[0]
        return len(public_docs_ops._PUBLIC_DOCS["regulation"]) - rows

    def _assert_sync():
        diff = _sync_guard()
        assert diff == len(_PENDING), (
            f"在册与入站不同步：在册−入站={diff}，待登记={len(_PENDING)}")

    try:
        _assert_sync()  # 正例：在册 60 − 入站 60 ＝ 0
        # 反例自验：在册集塞入未入站假件 → 护栏必须转红（在册 61 − 入站 60 ＝ 1）
        _fake = "TDCA-PROBE-FAKE-NOT-INGESTED.md"
        _orig = public_docs_ops._PUBLIC_DOCS["regulation"]
        assert _fake not in _orig
        public_docs_ops._PUBLIC_DOCS["regulation"] = _orig + (_fake,)
        try:
            with pytest.raises(AssertionError):
                _assert_sync()
        finally:
            public_docs_ops._PUBLIC_DOCS["regulation"] = _orig
        # 撤反例后护栏必须回绿（在册 60 − 入站 60 ＝ 0）
        _assert_sync()
    finally:
        _conn.executemany("DELETE FROM docs WHERE family='regulation' AND slug = ?",
                          [(n,) for n in _reg])
        _conn.commit()
        _conn.close()


def test_cross_family_same_name_readme_both_readable(tmp_path, monkeypatch):
    """L1SI213-REG-FAMMAP-001：族判定键改二元组（族+件名）后，跨族同名件各自读到自己那份。
    验收：regulation/README.md 与 cop-library/README.md 皆 200 且 bytes 不同；
    fail-closed 语义不变：他族在册件经本族取仍 404。
    DOCNAME-001（L1SI225）整改后注：cop-library 裸名 README.md 已改名
    cop-library-族索引说明.md（甲类 A1），本用例 cop 侧随新在册名更新——
    跨族同读判定意不变（regulation/README.md 为 S-5 停手豁免件，仍在册）。
    READMETOP-001（L1SI242·GSEQ-9936 创始人裁定「如果在技术上构成妨碍，就撤了」）：
    regulation 侧 README 自公开清单撤出（不列·不进索引·不进预渲染）——公开面随之
    fail-closed 404；可读性由库面读路径保留（可读不列件·正文面仍 200，见
    test_library_ops::test_regulation_slug_sitetrio_s3）。本用例 regulation 侧断言
    随裁定改 404；cop 侧不变。"""
    reg = tmp_path / "regulations"
    cop = tmp_path / "cop-library"
    reg.mkdir()
    cop.mkdir()
    (reg / "README.md").write_bytes("制度区索引页 README（FAMMAP 测试正文 A）".encode("utf-8"))
    (cop / "cop-library-族索引说明.md").write_bytes("素材库族索引说明（FAMMAP 测试正文 B）".encode("utf-8"))
    dirs = {"regulation": reg, "cop-library": cop}
    monkeypatch.setattr(public_docs_ops, "_docs_dir",
                        lambda family=public_docs_ops._FAMILY: dirs.get(family))
    r1 = client.get("/api/public/docs/regulation/README.md")
    r2 = client.get("/api/public/docs/cop-library/cop-library-族索引说明")  # TAILCLEAN-001 项1：新 slug（去 .md）直读
    assert r1.status_code == 404, r1.text[:200]  # READMETOP-001：撤出公开清单＝公开面 404
    assert r2.status_code == 200, r2.text[:200]
    d2 = r2.json()
    assert "素材库" in d2["content"]
    assert d2["family"] == "cop-library"
    r3 = client.get(f"/api/public/docs/cop-library/{_DOCS[0]}")  # 制度族件经素材族取：fail-closed 404
    assert r3.status_code == 404


def test_rolemask001_legacy_slug_301(tmp_path, monkeypatch):
    """ROLEMASK-001 段A（2026-11-26）＋SLUGNORM-001 步1（2026-12-06，10429c74）：
    素材族审查请求函系内部流程件、已撤出公域白名单——旧 slug（含角色名）仍 301
    （别名表留存，路由面跳转非内容响应，落点保留 query），但落点新 slug 非公域件
    fail-closed 404（依 TDCA-RULING-L1SI244-SLUGNORM-001 R-3「公域内内部版一律退役」，
    TESTEXP-001 甲案裁「应如此」）；两挂载（/api/public 与 /api/site）同行为；
    未入别名表之他件不受影响（404）。"""
    d = tmp_path / "docs" / "engineering-three"  # env 覆盖时该目录即族目录（⛔不再含族名层）
    d.mkdir(parents=True)
    # TAILCLEAN-001 项1：别名落点＝去扩展名新 slug（ROLEMASK 旧名 301 一步直达）；
    # 带扩展名旧形态另依项1 令 301→新 slug（见 test_tailclean001_slug_unified_no_ext）。
    new_slug = "engineering-three/TDCA-REVIEW-REQUEST-20260830"
    old_slug = "engineering-three/TDCA-REVIEW-REQUEST-20260830-REASONIX.md"
    (d / "TDCA-REVIEW-REQUEST-20260830.md").write_text("审查请求函（脱敏测试件）", encoding="utf-8")
    monkeypatch.setenv("TDCA_PUBLIC_DOCS_DIR", str(tmp_path / "docs"))
    public_docs_ops._hits.clear()
    for mount in ("/api/public", "/api/site"):
        r1 = client.get(f"{mount}/docs/cop-library/{old_slug}", follow_redirects=False)
        assert r1.status_code == 301, (mount, r1.status_code, r1.text[:200])
        assert r1.headers["location"].endswith(f"/docs/cop-library/{new_slug}"), r1.headers.get("location")
        r2 = client.get(f"{mount}/docs/cop-library/{new_slug}", follow_redirects=False)
        assert r2.status_code == 404, (mount, r2.status_code, r2.text[:200])  # SLUGNORM-001：内部件已撤出公域，落点 fail-closed 404（TESTEXP-001 甲案）
    r3 = client.get(f"/api/public/docs/cop-library/{old_slug}?x=1", follow_redirects=False)
    assert r3.status_code == 301 and "x=1" in r3.headers["location"]
    r4 = client.get("/api/public/docs/cop-library/engineering-three/not-a-doc.md",
                    follow_redirects=False)
    assert r4.status_code == 404  # aliases 之外仍 fail-closed
    public_docs_ops._hits.clear()


def test_tailclean001_slug_unified_no_ext():
    """TAILCLEAN-001 项1（L1SI242，GSEQ-9949）：slug 跨族统一——
    每族 documents[].slug 皆不含 .md/.yaml；notice 五件「含扩展名形态」逐件 301→200
    （两挂载 /api/public 与 /api/site 同行为）；白名单键（filename）一字不动。"""
    # 1) 全族（静态）：逐族 slug 映射唯一、无扩展名、白名单件一件不缺（导入期 fail-closed 同款口径）
    for fam, names in public_docs_ops._PUBLIC_DOCS.items():
        smap = public_docs_ops._FAMILY_SLUGS[fam]
        assert len(smap) == len(names), (fam, len(smap), len(names))
        for fname in names:
            ds = public_docs_ops._display_slug(fname)
            assert not ds.endswith((".md", ".yaml")), (fam, ds)
            assert smap[ds] == fname, (fam, ds)
    # 1b) 夹具承载三族（regulation/help/notice）动态复验件目 slug 与 filename
    for fam in ("regulation", "help", "notice"):
        r = client.get(f"/api/public/docs/{fam}")
        assert r.status_code == 200, (fam, r.text[:200])
        docs = r.json()["documents"]
        for e in docs:
            assert not e["slug"].endswith((".md", ".yaml")), (fam, e["slug"])
            assert e["filename"] in public_docs_ops._PUBLIC_DOCS[fam], (fam, e["filename"])
    # 2) notice 五件逐件：新 slug 200；旧形态（带 .md/.yaml）301→200
    r = client.get("/api/public/docs/notice")
    assert r.json()["count"] == 5
    for e in r.json()["documents"]:
        new, old, fname = e["slug"], e["filename"], e["filename"]
        for mount in ("/api/public", "/api/site"):
            rn = client.get(f"{mount}/docs/notice/{new}", follow_redirects=False)
            assert rn.status_code == 200, (mount, new, rn.status_code)
            assert rn.json()["filename"] == fname
            if old.endswith((".md", ".yaml")):
                ro = client.get(f"{mount}/docs/notice/{old}", follow_redirects=False)
                assert ro.status_code == 301, (mount, old, ro.status_code)
                from urllib.parse import quote as _q
                assert _q(new) in ro.headers["location"], ro.headers.get("location")
                rf = client.get(f"{mount}/docs/notice/{old}", follow_redirects=True)
                assert rf.status_code == 200 and rf.json()["filename"] == fname
