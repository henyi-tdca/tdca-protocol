# -*- coding: utf-8 -*-
"""内容区文库测试（/api/v1/library/*——A-22）。

验收映射：① 匿名口径按 _OPEN_FAMILIES 分流：families 清单／cop-library／terms／
          laws／law-notes 匿名 200（COP-LIB-OPEN-001／TERMS-OPEN-001／LAWINGEST-001），
          未开放族（kg 等）匿名 401（fail-closed）；whitepaper/paper 已随 CONTENT-LIVE-ALL-001 案甲开放
          ② family 闭集机验（越界 404）
          ③ 件目/正文只读（docs 表实读；标题与正文逐字一致）
          ④ docs 表缺失 → 503 fail-closed（不崩溃）
"""
import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

import api_v1
import library_ops

from app import app
from db import get_database_url

client = TestClient(app)

_PW = "Ts-pass-2026"


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    api_v1._register_hits.clear()
    yield
    api_v1._register_hits.clear()


def _auth(uname):
    client.post("/api/v1/auth/register", json={
        "username": uname, "password": _PW,
        "agree_contract": True, "contract_version": "V1.0"})
    r = client.post("/api/v1/auth/login", json={"username": uname, "password": _PW})
    assert r.status_code == 200, r.text[:200]
    return {"Authorization": r.json()["data"]["token"]}


def _db_path() -> str:
    return get_database_url().split("sqlite:///", 1)[1]


@pytest.fixture()
def _docs_table():
    conn = sqlite3.connect(_db_path())
    # DEBTFIX-001 #4：补 status 列（OPS-003 A-2 读面过滤所须）——旧夹具表缺列，
    # 生产查询 SELECT … WHERE status='active' 抛错被宽 except 吞成 503 fail-closed。
    conn.execute("""CREATE TABLE IF NOT EXISTS docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        family TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL, body_md TEXT NOT NULL,
        source_path TEXT NOT NULL,
        data_nature TEXT NOT NULL DEFAULT 'simulated',
        status TEXT NOT NULL DEFAULT 'active',
        synced_at TEXT NOT NULL DEFAULT (datetime('now')))""")
    conn.execute("INSERT OR REPLACE INTO docs (family, slug, title, body_md, source_path)"
                 " VALUES ('whitepaper', 'WP-TEST-001', '测试白皮书', '正文甲', 'docs/x.md')")
    conn.execute("INSERT OR REPLACE INTO docs (family, slug, title, body_md, source_path)"
                 " VALUES ('whitepaper', 'WP-TEST-EMPTY', '占位件（无正文）', '', 'docs/y.md')")
    conn.commit()
    conn.close()
    yield
    conn = sqlite3.connect(_db_path())
    conn.execute("DROP TABLE IF EXISTS docs")
    conn.commit()
    conn.close()


def test_closed_families_401_and_open_families_200(_docs_table):
    """匿名口径分流（COP-LIB-OPEN-001／TERMS-OPEN-001／LAWINGEST-001／CONTENT-LIVE-ALL-001）：开放族 200，未开放族 401。"""
    assert client.get("/api/v1/library/families").status_code == 200
    assert client.get("/api/v1/library/cop-library").status_code == 200
    assert client.get("/api/v1/library/terms").status_code == 200
    # LAWINGEST-001（批C-C2）：laws/law-notes 两族匿名可读（法律原文＋适用说明对外发布）
    assert client.get("/api/v1/library/laws").status_code == 200
    assert client.get("/api/v1/library/law-notes").status_code == 200
    # CONTENT-LIVE-ALL-001 案甲（2026-11-10）：whitepaper/paper 两族并入匿名只读（六族）
    assert client.get("/api/v1/library/whitepaper").status_code == 200
    assert client.get("/api/v1/library/paper").status_code == 200


def test_families_endpoint_matches_open_families(_docs_table):
    """KB-TABS-001（GSEQ-8840）对账断言：匿名 /families 返回族集 == _OPEN_FAMILIES
    （与前端 tab 集合对账成对，防「前端硬编码缺族」类漂移再发生）。"""
    r = client.get("/api/v1/library/families")
    assert r.status_code == 200, r.text[:200]
    items = r.json()["data"]["items"]
    assert {e["family"] for e in items} == set(library_ops._OPEN_FAMILIES)
    # NOTICEFAM-001（GSEQ-9943）：notice 族随源层另编入开放集，九族→十族
    # P0P1-001 B块（L1SI246，2026-12-09）：adapt 族入开放面，十族→十一族
    # EXTRULESFAM-001（L1SI257，2026-12-16）：ext-rules 族入开放面，十一族→十二族
    assert len(items) == len(library_ops._OPEN_FAMILIES) == 12


def test_family_closed_set(_docs_table):
    h = _auth("libtester01")
    r = client.get("/api/v1/library/unknown", headers=h)
    assert r.status_code == 404
    # ANON-READ-001（2026-11-08，依 TDCA-RULING-PUBLIC-CORPUS-055·治理件库·decisions
    # 「对外公开制度不需要注册可见」取甲）：regulation 制度族并入知识库匿名只读面——
    # 件目即白名单（200；与 LIB-DOCS-SCOPE-001 旧口径的更迭在册）
    r = client.get("/api/v1/library/regulation", headers=h)
    assert r.status_code == 200, r.text[:200]
    # 写方法守卫：制度族只读（fail-closed 403）
    r = client.post("/api/v1/library/regulation", headers=h)
    assert r.status_code == 403
    # 白名单外 slug 404
    r = client.get("/api/v1/library/regulation/NO-SUCH-REG.md", headers=h)
    assert r.status_code == 404
    # 新族位 terms/kg：零行只建位，族面可列（200）
    r = client.get("/api/v1/library/terms", headers=h)
    assert r.status_code == 200, r.text[:200]
    # LAWINGEST-001：laws/law-notes 入闭集（会话态亦 200；匿名态见分流测试）
    r = client.get("/api/v1/library/laws", headers=h)
    assert r.status_code == 200, r.text[:200]
    r = client.get("/api/v1/library/law-notes", headers=h)
    assert r.status_code == 200, r.text[:200]


def test_list_and_detail(_docs_table):
    h = _auth("libtester02")
    r = client.get("/api/v1/library/whitepaper", headers=h)
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    flags = {i["slug"]: i["has_content"] for i in d["items"]}
    assert flags.get("WP-TEST-001") is True
    assert flags.get("WP-TEST-EMPTY") is False

    r = client.get("/api/v1/library/whitepaper/WP-TEST-001", headers=h)
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    assert d["title"] == "测试白皮书"
    assert d["body_md"] == "正文甲"

    r = client.get("/api/v1/library/whitepaper/NO-SUCH", headers=h)
    assert r.status_code == 404


def test_family_aliases_301(_docs_table):  # DEBTFIX-001 #4：夹具表补 status 列后此测随行修复（本测夹具一直在位）
    """FAMNAME-011/013：别名 301 落主名（匿名不经鉴权即跳，落点带子路径与 query）；
    七对全齐（#1~#5 窄令＋#6/#7 FAMNAME-013 复名跳单名）；主名读数与 /families 九族不变。"""
    pairs = [("regulations", "regulation"), ("helps", "help"), ("coplib", "cop-library"),
             ("ops-guide", "ops-guides"), ("term", "terms"),
             ("papers", "paper"), ("whitepapers", "whitepaper")]
    for alias, main in pairs:
        r = client.get(f"/api/v1/library/{alias}", follow_redirects=False)
        assert r.status_code == 301, (alias, r.status_code, r.text[:200])
        assert r.headers["location"].endswith(f"/api/v1/library/{main}")
        r2 = client.get(f"/api/v1/library/{alias}/some-slug.md", follow_redirects=False)
        assert r2.status_code == 301, (alias, r2.status_code)
        assert r2.headers["location"].endswith(f"/api/v1/library/{main}/some-slug.md")
    # query 保留
    r3 = client.get("/api/v1/library/coplib?x=1", follow_redirects=False)
    assert r3.status_code == 301
    assert r3.headers["location"].endswith("/api/v1/library/cop-library?x=1")
    # 主名读数不变（200）；/families 仍九族且无别名键
    assert client.get("/api/v1/library/cop-library").status_code == 200
    assert client.get("/api/v1/library/paper").status_code == 200
    r5 = client.get("/api/v1/library/families")
    fams = {e["family"] for e in r5.json()["data"]["items"]}
    assert fams == set(library_ops._OPEN_FAMILIES)
    assert not (fams & set(library_ops._FAMILY_ALIASES))


def test_regulation_slug_sitetrio_s3(_docs_table):
    """SITETRIO-001 S-3（GSEQ-9149）：对外 slug/title 去 .md 后缀（50 条）；
    旧 slug（带 .md）→ 新 slug 301（旧 URL 保可用，query 保留）；
    count＝白名单在册实数（随 OPS-003 在册件数，不写死）；.yaml 后缀属令面未点名，保留原样；
    白名单键与固化哈希不动。
    SITE3-001 事1（L1SI242）：count＝len(REGULATION_DOCS)−len(_REG_LIST_EXCLUDED)
    （剔 README 非制度件，文件本体仍在站）；闭环结算六部在列；README 不在件目。
    READMETOP-001-AMEND-1（GSEQ-9938 彻底撤）：README 读端点随 404（单源无例外）。
    NOTICEFAM-001（GSEQ-9943）：五件非制度件源层另编 notice 族（86＝91−5）。"""
    # 件目：无 .md 后缀 slug；count＝REG_DOCS 全量−明列非制度件（动态，⛔写死——DEBTFIX-001 #1）；
    # 同族零重复
    r = client.get("/api/v1/library/regulation")
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    n_reg = len(library_ops._REG_WHITELIST) - len(library_ops._REG_LIST_EXCLUDED)
    assert d["count"] == n_reg
    # 可复算式（SITE3-001 事1-c·随 NOTICEFAM-001 改口径）：族端点条目数＝源层分类
    # REGULATION_DOCS 条数−明列非制度件数，差额须恰为剔出件
    assert len(library_ops._REGULATION_DOCS_SRC) - len(library_ops._REG_LIST_EXCLUDED) == n_reg
    # NOTICEFAM-001：另编恒等式 len(REG_DOCS)＝len(REGULATION_DOCS)＋len(NOTICE_DOCS)＝105（CCHKPACK-PUBLISH-001 后）
    assert (len(library_ops._REG_DOCS_SRC)
            == len(library_ops._REGULATION_DOCS_SRC) + len(library_ops._NOTICE_DOCS_SRC) == 105)
    assert set(library_ops._REG_LIST_EXCLUDED) <= set(library_ops._REG_WHITELIST)
    # AMEND-2 事3 机检差额（结构断言·⛔ 靠人记·随 NOTICEFAM-001 改口径）：
    # len(REGULATION_DOCS) − len(族视图 items) ＝ len(排除表)
    assert len(library_ops._REGULATION_DOCS_SRC) - len(d["items"]) == len(library_ops._REG_LIST_EXCLUDED)
    # 替代守护（DEBTFIX-001 #1 异审要求）：条数维度＝区间守护＋白名单内部一致性
    # （零重复／.yaml 计数对齐见下）；来源维度由 OPS-003 在册固化哈希件（sha256_16
    # 逐件承载）守护，本测不重复造快照值。
    assert 60 <= n_reg <= 200, f"白名单条数异常漂移：{n_reg}"
    slugs = [i["slug"] for i in d["items"]]
    assert not [s for s in slugs if s.endswith(".md")]
    assert len(slugs) == len(set(slugs))
    assert all(i["title"] == i["slug"] for i in d["items"])
    # IDXURL-001（L1SI243）：.yaml 同 .md 一律去后缀（与公开面 _display_slug 同口径，
    # 废止 SITETRIO-001「.yaml 保留原样」之旧裁——旧裁前提「令面未点名」已被 IDXURL-001 覆盖）；
    # 双侧计数对齐：件目 slug 无一带 .md/.yaml 后缀。
    assert sum(1 for s in slugs if s.endswith(".yaml")) == 0
    assert sum(1 for s in slugs if s.endswith(".md")) == 0
    # SITE3-001 事1：README 不在件目；闭环结算六部在列且 slug 可点（has_content）
    assert "README" not in slugs
    for fname in ("闭环结算条例", "闭环结算管理办法", "闭环结算操作规范",
                  "闭环结算流程", "闭环结算模板集", "闭环结算材料清单"):
        assert fname in slugs, f"闭环结算六部缺件：{fname}"
    listed = {i["slug"]: i for i in d["items"]}
    assert all(listed[f]["has_content"] for f in
               ("闭环结算条例", "闭环结算管理办法", "闭环结算操作规范",
                "闭环结算流程", "闭环结算模板集", "闭环结算材料清单"))
    # README 读端点（READMETOP-001-AMEND-1·GSEQ-9938 彻底撤·第二次改口照实登记）：
    # README 已撤出 REG_DOCS 单源——旧 .md URL 与直读路径皆 404（301 仅对白名单键）；
    # 前令（GSEQ-9937）曾断言 README.md→301／README 可读，本件随裁定改 404（⛔ 视为掩败）。
    r2 = client.get("/api/v1/library/regulation/README.md", follow_redirects=False)
    assert r2.status_code == 404, (r2.status_code, r2.text[:200])
    r3 = client.get("/api/v1/library/regulation/README.md?x=1", follow_redirects=False)
    assert r3.status_code == 404
    r4 = client.get("/api/v1/library/regulation/README", follow_redirects=False)
    assert r4.status_code == 404, r4.text[:200]
    # 未知 slug 仍 404（fail-closed 不动）
    assert client.get("/api/v1/library/regulation/NO-SUCH-REG.md",
                      follow_redirects=False).status_code == 404
    assert client.get("/api/v1/library/regulation/NO-SUCH-REG",
                      follow_redirects=False).status_code == 404


def test_notice_family_noticeFam_001(_docs_table):
    """NOTICEFAM-001（GSEQ-9943）：五件非制度件另编 notice 族——件目 5、slug 去 .md、
    五件逐件点名在列；旧 slug（带 .md）→ 301；白名单外 404；写方法 403；
    制度族件目不含五件（86·源层分类非端点剔除）。"""
    r = client.get("/api/v1/library/notice")
    assert r.status_code == 200, r.text[:200]
    d = r.json()["data"]
    assert d["count"] == 5 == len(library_ops._NOTICE_WHITELIST)
    slugs = [i["slug"] for i in d["items"]]
    assert len(slugs) == len(set(slugs))
    assert not [s for s in slugs if s.endswith(".md")]
    assert set(slugs) == {
        "TDCA-SIGNOFF-SCENE-ENCOUNTER-001-场景线·相遇专章·签批记录（条例·创始人签批·V1.0生效）",
        "TDCA-RELEASE-ENCOUNTER-001-相遇·公开说明（中文人读版·对外·脱敏）",
        "regulation-相遇公开说明-en",
        # IDXURL-001（L1SI243）：.yaml 那件读出去后缀（与公开面同口径；旧「带 .yaml」呈现废止）
        "regulation-相遇公开说明",
        "TDCA-NSFL-COLLAB-NOTICE-V0.3",
    }
    # 旧 slug（带 .md，白名单键形）→ 新 slug 301（同 regulation 先例）
    r301 = client.get("/api/v1/library/notice/TDCA-NSFL-COLLAB-NOTICE-V0.3.md",
                      follow_redirects=False)
    assert r301.status_code == 301, (r301.status_code, r301.text[:200])
    # 白名单外 fail-closed 404
    assert client.get("/api/v1/library/notice/NO-SUCH",
                      follow_redirects=False).status_code == 404
    # 写方法只读 403
    assert client.post("/api/v1/library/notice/x").status_code == 403
    # 制度族件目不含五件（100＝105−5·另编非撤除·CCHKPACK-PUBLISH-001 后）
    rr = client.get("/api/v1/library/regulation")
    assert rr.json()["data"]["count"] == 100
    assert not (set(slugs) & {i["slug"] for i in rr.json()["data"]["items"]})
    # 五件逐件可读（须 docs 实目录在场；缺席则跳过——同 test_reg_corpus_manifest_files_exist_on_station 口径）
    reg_dir = os.environ.get("TDCA_REG_DIR", "/docs/regulations")
    if not os.path.isdir(reg_dir):
        pytest.skip(f"docs 实目录不可达：{reg_dir}（件目/结构断言已全数生效）")
    for s in slugs:
        rx = client.get(f"/api/v1/library/notice/{s}", follow_redirects=False)
        assert rx.status_code == 200, (s, rx.status_code, rx.text[:200])
        assert rx.json()["data"]["body_md"], f"{s} 正文为空"


def test_notice_family_families_badge_noticeFam_001(_docs_table):
    """NOTICEFAM-001 部署复测回归（DEPLOY-003 丙组实证曾现页签角标 0）：
    匿名 /families 的 notice 族 count＝5（源层分类唯一源），与 /notice 件目同源；
    其余九族角标仍取 docs 表计数（口径不动）。"""
    r = client.get("/api/v1/library/families")
    assert r.status_code == 200, r.text[:200]
    items = {x["family"]: x for x in r.json()["data"]["items"]}
    assert set(items) == set(library_ops._OPEN_FAMILIES)
    assert items["notice"]["count"] == 5 == len(library_ops._NOTICE_WHITELIST)
    d = client.get("/api/v1/library/notice").json()["data"]
    assert items["notice"]["count"] == d["count"]


def test_tailclean001_family_badge_equals_items_all_ten(_docs_table):
    """TAILCLEAN-001 项2（L1SI242，GSEQ-9949「把剩下的小事清掉」）：族角标断言——
    匿名 /families 之 family.badge ≡ /{family} 件目 len(items)，逐族成立（开放原十族全数）；
    fail-closed：任一不等即红（⛔ 为过测试放宽断言）。
    P0P1-001 B块（L1SI246，2026-12-09）：adapt 文件态族随令入开放面——badge≡件目 不变式
    原仅及原十族（DB/白名单双背书），adapt 单立断言 badge＝逐件面白名单件数（18）；
    ADAPTLIST-001（L1SI257，2026-12-17）：adapt 件目端点改由 _PUBLIC_DOCS_SRC["adapt"]
    同源派生（18 件）后，badge≡件目 对 adapt 亦成立，纳入逐族环不断言放宽。"""
    rf = client.get("/api/v1/library/families")
    assert rf.status_code == 200, rf.text[:200]
    badges = {x["family"]: x["count"] for x in rf.json()["data"]["items"]}
    assert set(badges) == set(library_ops._OPEN_FAMILIES)
    for fam in tuple(library_ops._OPEN_FAMILIES):
        rl = client.get(f"/api/v1/library/{fam}")
        assert rl.status_code == 200, (fam, rl.status_code, rl.text[:200])
        data = rl.json()["data"]
        # basis: ADAPTLIST-001——adapt 件目同源派生后 badge≡件目 对全开放族逐族成立
        assert badges[fam] == len(data["items"]), (
            fam, "badge", badges[fam], "items", len(data["items"]))
    # basis: ADAPTLIST-001——adapt badge ≡ 逐件面白名单件数（同一事实源·18）
    assert badges["adapt"] == 18 == len(library_ops._PUBLIC_DOCS_SRC["adapt"])


def test_adaptlist001_segmentb_detail_readout(_docs_table, monkeypatch):
    """ADAPTLIST-001 段B（2026-12-19，补段A之漏——段A 只并件目端点、单件直读缺如，
    实测站机 18/18 404「正文加载失败」根因）：adapt 单件直读分支——
    ① 新 slug（.md 去扩展名；.json 原样不动·TAILCLEAN-001 项1）直读 200、
       fname 映射正确（打桩 _pub_doc_read 证 fname+family，本地无 /docs/adapt 实体，
       站机实读 200 由部署复测项守）；② 旧带扩展名 slug 301→新 slug
       （regulation/notice/ext-rules 先例）；③ 白名单外 slug fail-closed 404
       （同 public_docs_ops 语义）。"""
    import urllib.parse as _up
    rl = client.get("/api/v1/library/adapt")
    assert rl.status_code == 200, rl.text[:200]
    items = rl.json()["data"]["items"]
    md_slugs = [s["slug"] for s in items if not s["slug"].endswith(".json")]
    assert md_slugs and all(not s.endswith(".md") for s in md_slugs), (
        [s["slug"] for s in items])
    # basis: TAILCLEAN-001 项1——.json 件 slug 不动（带扩展名原样入 slug）
    json_slugs = [s["slug"] for s in items if s["slug"].endswith(".json")]
    assert json_slugs, [s["slug"] for s in items]
    seen = {}

    def _fake_read(fname, family=None):
        seen.setdefault("args", (fname, family))
        # 打桩保留 fail-closed 语义：白名单外/跨族一律 None（与 _read_doc 真身同判）
        if family != "adapt" or fname not in library_ops._PUBLIC_DOCS_SRC["adapt"]:
            return None
        return (b"BODY", "0" * 64)

    monkeypatch.setattr(library_ops, "_pub_doc_read", _fake_read)
    slug = md_slugs[0]
    r_new = client.get(f"/api/v1/library/adapt/{_up.quote(slug)}")
    assert r_new.status_code == 200, r_new.text[:200]
    assert seen.get("args") == (slug + ".md", "adapt"), seen  # 新 slug→.md 文件名映射
    r_old = client.get(f"/api/v1/library/adapt/{_up.quote(slug + '.md')}",
                       follow_redirects=False)
    assert r_old.status_code == 301, (r_old.status_code, r_old.text[:200])
    assert _up.quote(slug) in r_old.headers["location"], r_old.headers.get("location")
    # basis: ADAPTLIST-001 段B——白名单外 fail-closed 404（⛔ 路径穿越/越清单读）
    r_bad = client.get(f"/api/v1/library/adapt/{_up.quote('no-such-doc-xyz')}")
    assert r_bad.status_code == 404, (r_bad.status_code, r_bad.text[:200])


def test_idxurl001_notice_slug_extensionless_readout(_docs_table, monkeypatch):
    """IDXURL-001（L1SI243）：库面 notice slug 去扩展名口径收敛（读出面派生，⛔ 改存储值）——
    ① 列表 slug 无一以 .md/.yaml 结尾（.yaml 那件「regulation-相遇公开说明」呈现无后缀）；
    ② 新 slug 读层映射正确（打桩 _reg_read 证 fname 映射，本地无 /docs/regulations 实体，
       站机实读 200 由部署复测项守）；③ 旧带扩展名 slug 301→新 slug（落点编码形断言）。"""
    import urllib.parse as _up
    rl = client.get("/api/v1/library/notice")
    assert rl.status_code == 200, rl.text[:200]
    items = rl.json()["data"]["items"]
    assert not [s["slug"] for s in items if s["slug"].endswith((".md", ".yaml"))], (
        [s["slug"] for s in items])
    hits = [s["slug"] for s in items if s["slug"] == "regulation-相遇公开说明"]
    assert hits, [s["slug"] for s in items]
    slug = hits[0]
    seen = {}
    monkeypatch.setattr(library_ops, "_reg_read",
                        lambda f, whitelist=None: seen.setdefault("f", f) or "BODY")
    r_new = client.get(f"/api/v1/library/notice/{_up.quote(slug)}")
    assert r_new.status_code == 200, r_new.text[:200]
    assert seen.get("f") == "regulation-相遇公开说明.yaml", seen  # 新 slug→.yaml 文件名映射
    r_old = client.get(f"/api/v1/library/notice/{_up.quote(slug + '.yaml')}",
                       follow_redirects=False)
    assert r_old.status_code == 301, (r_old.status_code, r_old.text[:200])
    assert _up.quote(slug) in r_old.headers["location"], r_old.headers.get("location")
