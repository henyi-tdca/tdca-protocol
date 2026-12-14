# -*- coding: utf-8 -*-
"""暂存位保鲜条一（NEGFresh-008 段B）：专表在仓变更合并后，同步仓 main 专表件 → 站机暂存位，并报两值对账。

用法：
    python tools/neg_staging_sync.py

行为：
    1. 读仓 main 工作副本 protocols/negspace/neg-table.yaml，算 sha256；
    2. 站机暂存位（/root/tdca-site/gateway/neg-table.yaml，gateway 容器文件级只读挂载之源）
       先留时间戳备份，再 scp 覆盖；
    3. 回读暂存位 sha256，与仓值对账打印——⛔ 只报「已同步」，必须两值并列；
    4. 同步后两值不等 ⟹ exit 1（fail loud）。

硬约束：本脚本只写站机暂存位，⛔ 写仓内；⛔ 在网关容器内执行（挂载为只读）。
"""
from __future__ import annotations

import datetime
import hashlib
import subprocess
import sys

REPO_FILE = "protocols/negspace/neg-table.yaml"
HOST = "root@47.76.42.139"
KEY = "C:/Users/22850/.ssh/tdca-cloud-deploy"
STAGING = "/root/tdca-site/gateway/neg-table.yaml"


def sha16(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest().upper()[:16]


def ssh(*args: str) -> str:
    p = subprocess.run(
        ["ssh", "-i", KEY, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20",
         HOST, *args], capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise SystemExit(f"SSH 失败 rc={p.returncode}: {p.stderr.strip()[:300]}")
    return p.stdout


def main() -> int:
    repo_bytes = open(REPO_FILE, "rb").read()
    repo_hash = sha16(repo_bytes)
    print(f"仓 main 件：{REPO_FILE}  sha256_16={repo_hash}  {len(repo_bytes)} B")

    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    ssh(f"cp {STAGING} {STAGING}.bak-negsync-{ts} && echo BACKUP_OK")
    p = subprocess.run(
        ["scp", "-i", KEY, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20",
         REPO_FILE, f"{HOST}:{STAGING}"], capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise SystemExit(f"scp 失败 rc={p.returncode}: {p.stderr.strip()[:300]}")

    out = ssh(f"sha256sum {STAGING} | awk '{{print $1}}'").strip()
    staging_hash = out.upper()[:16]
    print(f"暂存位件：{STAGING}  sha256_16={staging_hash}")

    if staging_hash == repo_hash:
        print(f"对账 PASS：两值一致（{repo_hash}）")
        return 0
    print(f"对账 FAIL：仓 {repo_hash} ≠ 暂存位 {staging_hash}——⛔ 自行再覆盖，查因后重跑")
    return 1


if __name__ == "__main__":
    sys.exit(main())
