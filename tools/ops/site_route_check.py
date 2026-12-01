# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# SITESTATE-001 E 段·路由面前置校验：在册路由表（PagesIndex.tsx 登记，38 条，与 a7-routes.json 同源）
# 逐路由 GET；通过线＝200 或在册豁免表（须具名）；未豁免之非 200 ⟹ FAIL 且退出码非零。
# 用法: python3 site_route_check.py <base_url> [--exempt route,route] [--routes-file f]
# 产物: stdout JSON（逐路由 + 汇总），--out 可落盘。
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
import urllib.error

DEFAULT_ROUTES = [
    "/overview", "/about", "/pages", "/announcements", "/", "/register",
    "/review", "/docs", "/search", "/channel/my", "/channel/register",
    "/channel", "/curation", "/contribute", "/public-face", "/private",
    "/nodes", "/me/node", "/me/node/net", "/me/compile", "/me/privacy",
    "/disclosure", "/lab", "/demo", "/start", "/nca-guide", "/rules",
    "/help", "/negativespace", "/academy/outline", "/start/three-questions",
    "/verify", "/five-orders", "/official-assets", "/status", "/terms",
    "/use/upload", "/use/agent",
]


def check(base: str, routes: list[str], exempt: set[str], timeout: float) -> dict:
    rows = []
    for r in routes:
        url = base.rstrip("/") + (r if r.startswith("/") else "/" + r)
        t0 = time.monotonic()
        status = None
        final_url = url
        err = ""
        try:
            req = urllib.request.Request(url, method="GET",
                                         headers={"User-Agent": "tdca-site-route-check/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.status
                final_url = resp.geturl()
        except urllib.error.HTTPError as e:
            status = e.code
            final_url = e.geturl() or url
        except Exception as e:  # DNS/超时/拒绝连等
            status = -1
            err = f"{type(e).__name__}: {e}"
        elapsed_ms = round((time.monotonic() - t0) * 1000, 1)
        judged = "EXEMPT" if (r in exempt and status == 200 or r in exempt) else (
            "PASS" if status == 200 else "FAIL")
        rows.append({"route": r, "status": status, "elapsed_ms": elapsed_ms,
                     "final_url": final_url, "judged": judged, **({"error": err} if err else {})})
    fails = [x for x in rows if x["judged"] == "FAIL"]
    return {"base": base, "routes": rows,
            "summary": {"total": len(rows), "pass": sum(1 for x in rows if x["judged"] == "PASS"),
                        "exempt": sum(1 for x in rows if x["judged"] == "EXEMPT"),
                        "fail": len(fails),
                        "failed_routes": [x["route"] for x in fails]}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base_url")
    ap.add_argument("--exempt", default="", help="逗号分隔之在册豁免路由（须具名）")
    ap.add_argument("--routes-file", default=None, help="路由清单文件（每行一条）；缺省用内嵌在册 38 条")
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    routes = [l.strip() for l in open(a.routes_file, encoding="utf-8")
              if l.strip() and not l.startswith("#")] if a.routes_file else DEFAULT_ROUTES
    exempt = {x.strip() for x in a.exempt.split(",") if x.strip()}
    report = check(a.base_url, routes, exempt, a.timeout)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    return 1 if report["summary"]["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
