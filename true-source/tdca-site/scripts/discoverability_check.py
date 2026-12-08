# -*- coding: utf-8 -*-
"""PUBFACE-001 C 块：可发现面清单真源生成器＋五项一致性自检（L1SI246，2026-12-08）。

依 TDCA-HANDOFF-EXEC-L1SI246-PUBFACE-001 §一-C：
- 「可发现面清单」一处真源：deploy/ops-files/public-static/discoverability.json，
  全部由机器派生（S-5：⛔ 手写维护）——网页开面取 nginx $seo_robots map、
  API 公开族取 gateway _PUBLIC_DOCS、sitemap/llms/robots 三消费件为对账输入；
- 五项一致性自检（裁定件 §三）：Disallow∩公开面=∅／llms 入口皆在清单／
  sitemap 皆网页且 200 面在册／nginx 开放面⊇清单网页路由／robots 与 sitemap
  自身无 noindex。任一不过 exit 1（fail-closed）。
- 入闸建议：本脚本并入 gate-deploy 或 online-parity（生成即验）——工作流本体
  改动按 WLBACK-REDO-001 ③ 先出方案报核，本脚本只增不改。
用法：python3 discoverability_check.py [--emit]
"""
import json, re, sys, pathlib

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
        "api_public_families": src["families"],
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
    # ③ sitemap 皆网页且开面在册
    for p in src["sitemap_paths"]:
        if p.startswith("/api/"):
            errs.append(f"③ sitemap 列 /api/ 裸文件：{p}")
        if p not in src["open_faces"]:
            errs.append(f"③ sitemap 路由无 nginx 开面：{p}")
    # ④ nginx 开放面 ⊇ sitemap 路由（③ 已逐条等价覆盖，复跑以明项）
    for p in src["sitemap_paths"]:
        if p not in src["open_faces"]:
            errs.append(f"④ 开面缺 sitemap 路由：{p}")
    # ⑤ robots/sitemap 自身无 noindex（两 location 内不得有 X-Robots-Tag）
    for name in ("/robots.txt", "/sitemap.xml"):
        m = re.search(rf"location = {re.escape(name)} \{{(.*?)\n    \}}", src["nginx"], re.S)
        if m and "X-Robots-Tag" in m.group(1):
            errs.append(f"⑤ {name} location 仍带 X-Robots-Tag")
    return errs


def main():
    src = load_sources()
    if "--emit" in sys.argv:
        m = emit(src)
        print(f"✓ discoverability.json 生成：web_routes {len(m['web_routes_open'])}、"
              f"api 族 {len(m['api_public_families'])}、llms 入口 {len(m['llms_entries'])}")
    errs = check(src)
    for e in errs:
        print("FAIL", e)
    print(f"五项自检：{'全过 PASS' if not errs else f'{len(errs)} 项不过'} "
          f"（① Disallow∩公开面=∅ ② llms 入口在册 {len(src['llms_paths'])} 条 "
          f"③ sitemap 皆网页 {len(src['sitemap_paths'])} 条 ④ 开面⊇sitemap "
          f"⑤ robots/sitemap 无 noindex）")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
