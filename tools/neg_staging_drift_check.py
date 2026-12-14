# -*- coding: utf-8 -*-
"""暂存位保鲜条二（NEGFresh-008 段C）：巡检对账——暂存位件 与 仓 main 同路径件逐字节比对。

用法：
    python tools/neg_staging_drift_check.py            # 仓 main 工作副本 vs 站机暂存位
    python tools/neg_staging_drift_check.py --atomgit  # AtomGit main raw 件 vs 站机暂存位（⛔ 本地工作副本）

行为：只读核对，⛔ 写任何一侧；不等即 exit 1 并打 DRIFT（供巡检线捕获转告警）。
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import urllib.request

REPO_FILE = "protocols/negspace/neg-table.yaml"
ATOMGIT_RAW = ("https://atomgit.com/api/v5/repos/"
               "siweihanshuzhineng/siweihanshuzhineng-TDCA/"
               f"raw/{REPO_FILE}?ref=main")
TOKEN_FILE = "C:/Users/22850/.atomgit-token"
HOST = "root@47.76.42.139"
KEY = "C:/Users/22850/.ssh/tdca-cloud-deploy"
STAGING = "/root/tdca-site/gateway/neg-table.yaml"


def sha16(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest().upper()[:16]


def repo_bytes(use_atomgit: bool) -> bytes:
    if not use_atomgit:
        return open(REPO_FILE, "rb").read()
    token = open(TOKEN_FILE, encoding="utf-8").read().strip()
    req = urllib.request.Request(ATOMGIT_RAW, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def staging_bytes() -> bytes:
    p = subprocess.run(
        ["ssh", "-i", KEY, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20",
         HOST, f"cat {STAGING}"], capture_output=True, timeout=60)
    if p.returncode != 0:
        raise SystemExit(f"SSH 取暂存位失败 rc={p.returncode}: {p.stderr.decode()[:300]}")
    return p.stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--atomgit", action="store_true",
                    help="以 AtomGit main raw 件为仓侧（巡检线用，⛔ 本地工作副本状态）")
    args = ap.parse_args()

    src = "AtomGit main" if args.atomgit else "仓 main 工作副本"
    rb = repo_bytes(args.atomgit)
    sb = staging_bytes()
    rh, sh = sha16(rb), sha16(sb)
    print(f"仓侧（{src}）：{rh}  {len(rb)} B")
    print(f"暂存位（{STAGING}）：{sh}  {len(sb)} B")
    if rb == sb:
        print(f"NEG-STAGING-DRIFT-CHECK PASS：逐字节一致（{rh}）")
        return 0
    print(f"NEG-STAGING-DRIFT-CHECK DRIFT：不等——只报不改，候人工判方向")
    return 1


if __name__ == "__main__":
    sys.exit(main())
