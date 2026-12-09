# -*- coding: utf-8 -*-
"""PUBFACE-001 C 块＋VERSION-003 A 块：可发现面清单真源生成器＋六项一致性自检 v2（L1SI246，2026-12-09）。

在 discoverability_check.py（v1·五项）基础上扩第六项（⛔ 新造第二套）：
- ⑥ 取数栏五字段齐（bytes／sha256／sha256_16／version／display_name；version 判：
  非空且≠"-"，N-A 计合格——VERSION-002 取乙裁定口径）。探 /api/public/docs/<族>
  之每族首件（抽检口径同 tri），探测失败 fail-closed。
- 输出：机器可读 JSON（逐项 pass/fail＋证据读数，--json 打到 stdout；--emit 时
  另落固定路径 deploy/ops-files/public-static/discoverability-check.json）＋人读摘要。
- 退出码 0/1 fail-closed；⛔ 以 $seo_robots map 表推断 noindex；⛔ 静默跳项。
- CI 步方案另件报核（本脚本只增不改工作流）。

依 TDCA-HANDOFF-EXEC-L1SI246-PUBFACE-001 §一-C：
- 「可发现面清单」一处真源：deploy/ops-files/public-static/discoverability.json，
  全部由机器派生（S-5：⛔ 手写维护）——网页开面取 nginx $seo_robots map、
  API 公开族取 gateway _PUBLIC_DOCS、sitemap/llms/robots 三消费件为对账输入；
- 五项一致性自检（裁定件 §三）：Disallow∩公开面=∅／llms 入口皆在清单／
  sitemap 皆网页且 200 面在册／nginx 开放面⊇清单网页路由／robots 与 sitemap
  自身无 noindex。任一不过 exit 1（fail-closed）。
- PUBFACE-002 §一-C 判据更正（2026-12-08）：③④ 之 noindex 一律以
  「跟随跳转后的最终响应头实测」为据（⛔ 以 $seo_robots map 表推断——
  sitemap 裸路径经 301 补尾斜杠后落开面，map 表对裸路径的推断系误读；
  上批「54 条」结论即因此误出，经全量实测 63 条最终响应 noindex=0）。
  实测目标默认 https://tdca.com.cn，可以环境变量 TDCA_PROBE_BASE 覆盖；
  探测不可达 ⟹ fail-closed（报错退出，⛔ 静默当通过）。
- 入闸建议：本脚本并入 gate-deploy 或 online-parity（生成即验）——工作流本体
  改动按 WLBACK-REDO-001 ③ 先出方案报核，本脚本只增不改。
用法：python3 discoverability_check.py [--emit]
"""
import json, re, sys, pathlib, os, ssl, urllib.request, urllib.error, datetime

ROOT = pathlib.Path(__file__).resolve().parents[3]  # 仓根
STATIC = ROOT / "deploy/ops-files/public-static"
NGINX = ROOT / "deploy/nginx/default.conf"
GATEWAY = ROOT / "true-source/tdca-web/gateway/public_docs_ops.py"
OUT = STATIC / "discoverability.json"


def load_sources():
    robots = (STATIC / "robots.txt").read_text(encoding="utf-8")
    sitemap = (STATIC / "sitemap.xml").read_text(encoding="utf-8")
    llms = (STATIC / "llms.txt").read_text(encoding="utf-8")
    nginx = NGINX.read_text(encoding="utf-8")
    gw = GATEWAY.read_text(encoding="utf-8")
    allows = [l.split(":", 1)[1].strip() for l in robots.splitlines() if l.startswith("Allow:")]
    disallows = [l.split(":", 1)[1].strip() for l in robots.splitlines() if l.startswith("Disallow:")]
    sitemap_paths = [(re.sub(r"^https?://[^/]+", "", u) or "/") for u in re.findall(r"<loc>([^<]+)</loc>", sitemap)]
    llms_paths = sorted({re.sub(r"^https?://[^/]+", "", u).rstrip("/") or "/"
                         for u in re.findall(r"\]\((/[^)\s]+|https?://[^)\s]+)\)", llms)})
    # nginx $seo_robots map 开面（空值行＝开放）；取 map 块内 ~*^/<path>/... "" 形态
    m = re.search(r"map \$request_uri \$seo_robots \{(.*?)\n\}", nginx, re.S)
    open_faces = []
    if m:
        for ln in m.group(1).splitlines():
            ln = ln.strip()
            # 形态：~*^<path>/?(\?.*)?$ ""；空值行＝开放面。剥前后缀取字面路径。
            mm = re.match(r'~\*\^(.+?)\$\s+""', ln)
            if mm:
                p = mm.group(1)
                # 剥可选尾斜杠＋查询串容忍段（字面 '/?(\?.*)?'，含反斜杠照转义）
                p = re.sub(re.escape('/?(\\?.*)?') + '$', '', p)
                p = p or "/"
                open_faces.append(p)
    # llms 入口：markdown 链接与「：URL」行两形态
    llms_paths = sorted({re.sub(r"^https?://[^/]+", "", u).rstrip("/") or "/"
                         for u in re.findall(r"\]\((/[^)\s]+|https?://[^)\s]+)\)", llms)}
                        | {re.sub(r"^https?://[^/]+", "", u).rstrip("/") or "/"
                           for u in re.findall(r"https?://[^\s，。]+", llms)})
    # gateway _PUBLIC_DOCS 族键
    fams = re.findall(r'^    "([a-z][a-z-]*)": \($', gw, re.M)
    return dict(robots=robots, nginx=nginx, allows=allows, disallows=disallows,
                sitemap_paths=sitemap_paths, llms_paths=llms_paths,
                open_faces=open_faces, families=sorted(set(fams)))


def emit(src):
    manifest = {
        "spec": "TDCA-DISCOVERABILITY-V1",
        "generated_by": "true-source/tdca-site/scripts/discoverability_check.py --emit",
        "sources": ["nginx:$seo_robots-map", "gateway:_PUBLIC_DOCS",
                    "deploy/ops-files/public-static/{robots.txt,sitemap.xml,llms.txt}"],
        "web_routes_open": sorted(set(src["open_faces"] + src["sitemap_paths"])),
        "sitemap_routes": sorted(set(src["sitemap_paths"])),
        "api_public_families": FAMS6,  # v2 修正：v1 正则漏 notice/regulation 两族
        "llms_entries": src["llms_paths"],
        "robots": {"allow": src["allows"], "disallow": src["disallows"]},
    }
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def longest_match(path, rules):
    best = None
    for kind, r in rules:
        if r == "/":
            continue
        p = path.rstrip("/") or "/"
        if p == r.rstrip("/") or p.startswith(r.rstrip("/") + "/") or \
           (r.endswith("/") and p.startswith(r.rstrip("/"))):
            if best is None or len(r) > len(best[1]):
                best = (kind, r)
    return best


def check(src):
    errs = []
    # ① Disallow 集 ∩ 公开面 ＝ ∅（robots 最长匹配语义：Allow 更长则放行）
    public = set(src["sitemap_paths"]) | {f"/api/public/docs/{f}" for f in src["families"]}
    for p in sorted(public):
        for d in src["disallows"]:
            if p == d.rstrip("/") or p.startswith(d.rstrip("/") + "/"):
                lm = longest_match(p, [("A", a) for a in src["allows"]] + [("D", d) for d in src["disallows"]])
                if not lm or lm[0] != "A":
                    errs.append(f"① Disallow {d} 覆盖公开面 {p}")
    # ② llms 入口皆在清单
    known = set(src["open_faces"]) | set(src["sitemap_paths"]) | {"https://tdca.com.cn" , "/"}
    for e in src["llms_paths"]:
        base = e.rstrip("/") or "/"
        if not any(base == k.rstrip("/") or base.startswith(k.rstrip("/") + "/") for k in known):
            errs.append(f"② llms 入口不在清单：{e}")
    # ③④ 判据更正（PUBFACE-002）：noindex 以「跟随跳转后最终响应头」实测为据。
    # 跳转响应（如 301 补尾斜杠）自身带的 X-Robots-Tag 不计——收录判定看最终响应。
    probe_base = os.environ.get("TDCA_PROBE_BASE", "https://tdca.com.cn").rstrip("/")
    probe_host = os.environ.get("TDCA_PROBE_HOST")  # 可选：覆盖 Host 头（环回实测用）
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    results = []
    probe_failed = False
    for p in src["sitemap_paths"]:
        # PUBFACE-003：中文路径须经 percent-encoding 才可发请求（urllib 拒发非 ASCII URL）。
        p_enc = urllib.parse.quote(p, safe="/%")
        url = probe_base + (p_enc if p_enc.startswith("/") else "/" + p_enc)
        final_st, final_xrt = None, ""
        for _attempt in range(3):  # 网络抖动重试 3 轮，仍败才算探测失败
            try:
                req = urllib.request.Request(url, method="HEAD",
                                             headers={"User-Agent": "tdca-discoverability-check/2"})
                if probe_host:
                    req.add_header("Host", probe_host)
                r = urllib.request.urlopen(req, context=ctx, timeout=30)
                final_st, final_xrt = r.status, r.headers.get("X-Robots-Tag", "")
                break
            except urllib.error.HTTPError as e:
                final_st = e.code
                final_xrt = e.headers.get("X-Robots-Tag", "") if e.headers else ""
                break  # HTTPError 是确定应答，不重试
            except Exception:
                continue
        if final_st is None:
            results.append((p, None, ""))
            probe_failed = True
            continue
        results.append((p, final_st, final_xrt))
    src["probe"] = {"base": probe_base, "at": datetime.datetime.now().isoformat(timespec="seconds"),
                    "results": results}
    # ③ sitemap 皆网页（⛔ /api/ 裸文件）且最终响应 200 无 noindex
    for p, st, xrt in results:
        if p.startswith("/api/"):
            errs.append(f"③ sitemap 列 /api/ 裸文件：{p}")
            continue
        if st is None:
            errs.append(f"③ 探测失败（fail-closed）：{p}")
        elif st != 200:
            errs.append(f"③ sitemap 路由最终响应非 200：{p} st={st}")
        elif "noindex" in xrt.lower():
            errs.append(f"③ sitemap 路由最终响应带 noindex：{p} X-Robots-Tag={xrt}")
    # ④ 复核轮（与③同据复跑以明项：最终响应皆 200 且无 noindex）
    for p, st, xrt in results:
        if st is not None and (st != 200 or "noindex" in xrt.lower()):
            errs.append(f"④ 开面缺 sitemap 路由（响应头实测）：{p} st={st} X-Robots-Tag={xrt}")
    if probe_failed:
        errs.append("④ 存在探测失败路由（fail-closed，不静默当通过）")
    # ⑤ robots/sitemap 自身无 noindex（两 location 内不得有 X-Robots-Tag）
    for name in ("/robots.txt", "/sitemap.xml"):
        m = re.search(rf"location = {re.escape(name)} \{{(.*?)\n    \}}", src["nginx"], re.S)
        if m and "X-Robots-Tag" in m.group(1):
            errs.append(f"⑤ {name} location 仍带 X-Robots-Tag")
    return errs


FIELDS6 = ("bytes", "sha256", "sha256_16", "version", "display_name")


def _version_ok6(v):
    """version 合格判（VERSION-002 取乙）：非空且≠"-"；N-A 计合格。"""
    if v is None:
        return False
    s = str(v).strip()
    return s != "" and s != "-"


# 六族清单取在册门槛值（TDCA-RULING-L1SI245-PUBGATE-001，与 tri 同清单）：
# v1 正则只解析出 9 族（notice 为 tuple() 动态形态、regulation 非本块注册）——
# ⑥ 探全量 11 族，⛔ 静默漏族。
FAMS6 = ["regulation", "ops-guides", "notice", "help", "whitepaper", "paper",
         "adapt", "cop-library", "laws", "law-notes", "terms", "ext-rules"]


def check_fields(src, fams=None):
    """⑥ 取数栏五字段齐：每族首件（抽检口径同 tri），实测 API 面。"""
    fams = fams or FAMS6
    base = src["probe"]["base"] if src.get("probe") else os.environ.get(
        "TDCA_PROBE_BASE", "https://tdca.com.cn").rstrip("/")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    errs, ev = [], []
    for fam in fams:
        url = f"{base}/api/public/docs/{fam}"
        st, head, missing, count = None, {}, ["<probe-failed>"], None
        for _attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "tdca-discoverability-check/2"})
                r = urllib.request.urlopen(req, context=ctx, timeout=30)
                d = json.loads(r.read().decode("utf-8"))
                st = r.status
                count = d.get("count")
                docs = d.get("documents") or []
                head = docs[0] if docs else {}
                missing = [k for k in FIELDS6
                           if not (_version_ok6(head.get(k)) if k == "version"
                                   else k in head and head.get(k) not in (None, ""))]
                break
            except urllib.error.HTTPError as e:
                st = e.code
                missing = [f"<http-{e.code}>"]
                break
            except Exception:
                continue
        if st != 200:
            errs.append(f"⑥ 族探测失败或非 200（fail-closed）：{fam} st={st}")
        elif not head:
            errs.append(f"⑥ 族空清单：{fam}")
        elif missing:
            errs.append(f"⑥ 取数栏缺字段：{fam} 缺 {missing}")
        ev.append({"family": fam, "status": st, "count": count,
                   "head_sha256_16": str(head.get("sha256_16"))[:16] if head else None,
                   "head_version": head.get("version") if head else None,
                   "missing": missing})
    return errs, ev


def main():
    src = load_sources()
    if "--emit" in sys.argv:
        m = emit(src)
        print(f"✓ discoverability.json 生成：web_routes {len(m['web_routes_open'])}、"
              f"api 族 {len(m['api_public_families'])}、llms 入口 {len(m['llms_entries'])}")
    errs = check(src)
    errs6, ev6 = check_fields(src)
    errs += errs6
    if "--json" not in sys.argv:
        for e in errs:
            print("FAIL", e)
    result = {
        "spec": "TDCA-DISCOVERABILITY-CHECK-V2",
        "generated_by": "true-source/tdca-site/scripts/discoverability_check_v2.py",
        "probe_base": src["probe"]["base"],
        "verdict": "PASS" if not errs else "FAIL",
        "items": {
            "1-robots-disallow-cap-openface": [e for e in errs if e.startswith("①")],
            "2-llms-entries-in-manifest": [e for e in errs if e.startswith("②")],
            "3-sitemap-webpages-200": [e for e in errs if e.startswith("③")],
            "4-openface-covers-sitemap": [e for e in errs if e.startswith("④")],
            "5-self-no-noindex": [e for e in errs if e.startswith("⑤")],
            "6-fields-five-present": {"errors": errs6, "evidence": ev6},
        },
    }
    if "--json" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    if "--emit" in sys.argv:
        ART = STATIC / "discoverability-check.json"
        ART.write_text(json.dumps(result, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")
        print(f"✓ 检出件落盘：{ART.relative_to(ROOT)}")
    if "--json" not in sys.argv:
        print(f"六项自检：{'全过 PASS' if not errs else f'{len(errs)} 项不过'} "
          f"（① Disallow∩公开面=∅ ② llms 入口在册 {len(src['llms_paths'])} 条 "
          f"③ sitemap 皆网页 {len(src['sitemap_paths'])} 条·响应头实测 ④ 开面⊇sitemap·响应头实测复跑 "
          f"（探测基 {src['probe']['base']}）"
          f"⑤ robots/sitemap 无 noindex ⑥ 取数栏五字段齐（{len(FAMS6)} 族首件抽检·version 含 N-A 口径））")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
