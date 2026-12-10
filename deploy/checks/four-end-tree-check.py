#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDCA 四端树校验（ENG1-001 C件）

比对主仓四镜像端（atomgit / gitcode / gitee / GitHub）main 分支的树一致性。
三态：绿=同树，黄=端取不到，红=树不同；总态按 红>黄>绿，混合按最高出并附注黄项。
纪律：⛔ 不判落后、⛔ 不自动修复、⛔ 不触推送；本脚本只读（ls-remote / fetch 到 FETCH_HEAD）。

用法（在仓库根目录内运行，勿用 git -C 中文路径）：
    python3 deploy/checks/four-end-tree-check.py                # 正例
    python3 deploy/checks/four-end-tree-check.py --demo-red github   # 假头红演练
    python3 deploy/checks/four-end-tree-check.py --skip-end gitcode  # 屏蔽端黄演练
退出码：0=全绿，1=有红，2=无红但有黄。
"""
import argparse
import subprocess
import sys

BRANCH = "main"
ENDS = [
    ("atomgit", "git@atomgit.com:siweihanshuzhineng/siweihanshuzhineng-TDCA.git"),
    ("gitcode", "https://gitcode.com/siweihanshuzhineng/siweihanshuzhineng-TDCA.git"),
    ("gitee",   "https://gitee.com/siweihanshuzhineng_0/tdca-protocol.git"),
    ("github",  "https://github.com/henyi-tdca/tdca-protocol.git"),
]


def run(argv, timeout=120):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def remote_head(url):
    r = run(["git", "ls-remote", url, "refs/heads/" + BRANCH], timeout=90)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return r.stdout.split()[0]


def tree_of_head(url):
    """fetch 分支头到 FETCH_HEAD（--depth=1，不改动本地分支）后取树。"""
    r = run(["git", "fetch", "--quiet", "--depth=1", url, "refs/heads/" + BRANCH], timeout=180)
    if r.returncode != 0:
        return None
    r2 = run(["git", "rev-parse", "FETCH_HEAD^{tree}"], timeout=30)
    if r2.returncode != 0:
        return None
    return r2.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description="四端树校验（只读，三态）")
    ap.add_argument("--skip-end", help="演练：屏蔽此端（报黄）")
    ap.add_argument("--demo-red", metavar="END", help="演练：此端用本仓库旧提交冒充远端头（必出红）")
    args = ap.parse_args()

    base_tree = None
    rows = []          # (end, head, tree, state, note)
    for name, url in ENDS:
        if args.skip_end == name:
            rows.append((name, "-", "-", "黄", "端被屏蔽（演练）"))
            continue
        head = remote_head(url)
        if head is None:
            rows.append((name, "-", "-", "黄", "ls-remote 取不到端头"))
            continue
        if args.demo_red == name:
            # 演练：从本地历史挑一个树与基线确实不同的旧提交冒充该端头（必出红）
            old = run(["git", "rev-list", "--max-count=200", "HEAD"], timeout=30)
            cand = [l for l in old.stdout.split() if l.strip()]
            fake = None
            for c in cand:
                r = run(["git", "rev-parse", c + "^{tree}"], timeout=30)
                t = r.stdout.strip() if r.returncode == 0 else None
                if t and base_tree and t != base_tree:
                    fake = (c, t)
                    break
            if not fake:
                rows.append((name, head[:12], "-", "黄", "demo-red 找不到树不同的旧提交"))
                continue
            rows.append((name, fake[0][:12] + "(假)", fake[1][:12], "红", "演练注入假头"))
            continue
        tree = tree_of_head(url)
        if tree is None:
            rows.append((name, head[:12], "-", "黄", "fetch/取树失败"))
            continue
        if base_tree is None:
            base_tree = tree
            rows.append((name, head[:12], tree[:12], "绿", "基线端"))
        elif tree == base_tree:
            rows.append((name, head[:12], tree[:12], "绿", ""))
        else:
            rows.append((name, head[:12], tree[:12], "红", "树与基线不同"))

    states = [r[3] for r in rows]
    overall = "红" if "红" in states else ("黄" if "黄" in states else "绿")
    yellows = [r[0] for r in rows if r[3] == "黄"]

    print("TDCA 四端树校验（分支 %s，基线=atomgit 树）" % BRANCH)
    print("| 端 | main头 | 树 | 态 | 附注 |")
    print("|---|---|---|---|---|")
    for name, head, tree, st, note in rows:
        print("| %s | %s | %s | %s | %s |" % (name, head, tree, st, note))
    note = ("；黄项：" + "、".join(yellows)) if (overall != "绿" and yellows) else ""
    print("总态：%s%s" % (overall, note))
    print("纪律：⛔不判落后 ⛔不自动修复 ⛔不触推送")

    return 1 if overall == "红" else (2 if overall == "黄" else 0)


if __name__ == "__main__":
    sys.exit(main())
