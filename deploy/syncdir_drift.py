# -*- coding: utf-8 -*-
"""
syncdir_drift —— SYNCDIR-001 单向同步漂移表检测器（增一路·日巡路八）。

口径（TDCA-REG-SYNCDIR-001 V1.0-FROZEN ＋ P4FIX-001 §二 七类）：
- 方向：仓为源、机为运行拷贝；⛔反向。
- 比对域：站机镜像位（gateway-channel）↔ 仓 true-source/tdca-web/gateway/ 子树。
- 清单：路径＋内容 sha256_16（sha256 前 16 位十六进制，⛔用 git blob id）。
- 判定序（逐件）：
    原始哈希等 → OK；去 CR 规范化等 → D·行尾差（CRLF，待刷机统一 LF）；
    否则历史判别（规范化哈希对 main 历史 ≤50 提交搜索）：
    命中 → D（机＝历史版 <c0ffee>，仓已更新，待刷机）；未命中 → R（机改仓未改，当日回仓义务）。
- M＝机有仓无；host 七类只登记不回仓，精确匹配（路径段或 basename 相等，⛔子串）：
    .env ｜ nginx 目录与 web.conf ｜ freeze-pair-1009.yml ｜ docker-compose.yml ｜
    portal/index.html ｜ install.sh ｜ 兜底逐件列名经确认者（--extra-host）。
  兜底之外之 M 不自行归豁免（S-2：存疑列名候确认）。
- 机验支持：--repo-json 由任一侧预生成仓侧清单，比对段可在站机独立复跑。

用法（全程只读，⛔零写远端）：
  python syncdir_drift.py --repo-dir <仓> --rev atomgit/main \
      --remote root@47.76.42.139 --remote-dir "${TDCA_REMOTE_DIR:-/root/tdca-site/gateway-channel-cc0c5fd}"
退出码：0＝零差异；1＝有差异；2＝清单采集失败；3＝浅克隆命中防浅闸（⛔出数）。

防浅闸（SHALLOWGATE-001 §二）：仓为浅克隆时 main 历史窗不全，D/R 历史判别
不可信。起手即双路判别（git rev-parse --is-shallow-repository ＋ .git/shallow
首行边界），命中打印「○ 无从查（浅克隆·边界 <sha>）」并以退出码 3 拒绝出数，
⛔产出任何 M/R/D 读数；先 git fetch --unshallow 复原后复跑即恢复。
R 逐件只报不改判：每行附「史窗命中 0（窗 ≤50）＋ 末入仓短哈希与日期」自证，
便于人核「未命中」是真空窗而非取数失败。
执行面登记（SAMESRC-001 B，2026-12-04）：本件之执行面＝TDCA 站点日巡独立硬定时
（08:52，SYNCDIR-001 检测点），非 CI workflow——①取数须 SSH 站机＋在册私钥
（CI runner 无此凭据面）；②D/R 历史判别须本地全史仓（防浅闸起手即为此设）。
与 .github/scripts/dualcopy_drift_check.py 分工并存：彼管仓内双副本对拍（CI 面），
本件管站机↔仓漂移（日巡面）；同名「drift」而异对象异面，未挂 workflow 系设计如此。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

REPO_PREFIX = "true-source/tdca-web/gateway/"

# host 专属七类（P4FIX-001 §二，精确匹配：basename 相等或路径段相等）
HOST_BASENAMES = {".env", "web.conf", "freeze-pair-1009.yml",
                  "docker-compose.yml", "install.sh"}
HOST_PATH_SEGMENTS = {"nginx"}                     # 目录段
HOST_RELPATHS = {"portal/index.html"}              # 全相对路径


def h16(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def h16n(data: bytes) -> str:
    """去 CR 规范化哈希（行尾差异判别用；清单仍以原始哈希为可溯判据）。"""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()[:16]


def _git(repo_dir: str, *args: str, binary: bool = False):
    r = subprocess.run(["git", "-C", repo_dir, *args],
                       capture_output=True, check=True,
                       encoding=None if binary else "utf-8",
                       errors=None if binary else "replace")
    return r.stdout if binary else str(r.stdout)


def repo_manifest(repo_dir: str, rev: str, prefix: str) -> dict[str, dict]:
    """{相对路径: {raw, nrm}} —— git 树遍历＋内容实哈希。"""
    out = _git(repo_dir, "ls-tree", "-r", rev, "--", prefix)
    manifest: dict[str, dict] = {}
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        rel = path[len(prefix):]
        blob = _git(repo_dir, "cat-file", "blob", meta.split()[2], binary=True)
        manifest[rel] = {"raw": h16(blob), "nrm": h16n(blob)}
    return manifest


def remote_manifest(host: str, remote_dir: str, identity: str) -> dict[str, dict]:
    """站机侧清单：find 全文件＋sha256sum（原始哈希），本地补算规范化哈希。只读。"""
    ssh_base = ["ssh", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
                "-o", "StrictHostKeyChecking=accept-new",
                "-i", identity, host]
    scp_base = ["scp", "-q", "-o", "BatchMode=yes", "-o",
                "IdentitiesOnly=yes", "-i", identity]
    out = subprocess.run(
        ssh_base + [f"cd {remote_dir} && find . -type f -printf '%P\\n'"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=True).stdout
    files = [l.strip() for l in out.splitlines() if l.strip()]
    manifest: dict[str, dict] = {}
    if not files:
        return manifest
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                     encoding="utf-8", newline="\n") as tf:
        tf.write("\n".join(files))
        tmp = tf.name
    subprocess.run(scp_base + [tmp, f"{host}:/tmp/.syncdir-files.txt"],
                   check=True)
    out2 = subprocess.run(
        ssh_base + [f"cd {remote_dir} && xargs -a /tmp/.syncdir-files.txt "
                    "-d '\\n' sha256sum; rc=$?; rm -f /tmp/.syncdir-files.txt; "
                    "exit $rc"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=True).stdout
    for line in out2.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            h, rel = parts
            manifest[rel.strip()] = {"raw": h[:16], "nrm": ""}
    # 规范化哈希需原始内容——经 scp 拉回（比对域 ~几百 KB~数 MB，可接受）
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                     encoding="utf-8", newline="\n") as tf:
        tf.write("\n".join(files))
        tmp2 = tf.name
    subprocess.run(scp_base + [tmp2, f"{host}:/tmp/.syncdir-files.txt"],
                   check=True)
    raw = subprocess.run(
        ssh_base + [f"cd {remote_dir} && tar czf - -T /tmp/.syncdir-files.txt; "
                    "rm -f /tmp/.syncdir-files.txt"],
        capture_output=True, check=True).stdout
    import io
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        for m in tar.getmembers():
            if m.isfile():
                data = tar.extractfile(m).read()
                rel = m.name.lstrip("./")
                if rel in manifest:
                    manifest[rel]["nrm"] = h16n(data)
    return manifest


def host_class(rel: str, extra: set[str]) -> str | None:
    """七类判定：basename／路径段／全相对路径精确匹配；extra＝兜底已确认清单。"""
    norm = rel.replace("\\", "/").lstrip("./")
    base = norm.rsplit("/", 1)[-1]
    segs = set(norm.split("/"))
    if norm in extra:
        return "兜底（已确认）"
    if norm in HOST_RELPATHS:
        return "portal/index.html"
    if base in HOST_BASENAMES:
        return base
    if segs & HOST_PATH_SEGMENTS:
        return "nginx 目录"
    return None


def history_match(repo_dir: str, rev: str, prefix: str, rel: str,
                  target_nrm: str, limit: int = 50) -> str | None:
    """规范化哈希对 main 历史搜索；命中返回短哈希，未命中 None。"""
    path = prefix + rel
    try:
        commits = _git(repo_dir, "log", "--format=%H", f"-{limit}",
                       rev, "--", path).split()
    except subprocess.CalledProcessError:
        return None
    for c in commits:
        try:
            blob = _git(repo_dir, "show", f"{c}:{path}", binary=True)
        except subprocess.CalledProcessError:
            continue
        if h16n(blob) == target_nrm:
            return c[:8]
    return None


def last_commit_info(repo_dir: str, rev: str, prefix: str,
                     rel: str) -> tuple[str, str]:
    """R 自证：该件末次入仓提交（短哈希＋日期）；取不到则 ('-','-')。"""
    try:
        out = _git(repo_dir, "log", "-1", "--format=%H %cs", rev, "--",
                   prefix + rel).strip()
    except subprocess.CalledProcessError:
        return "-", "-"
    if not out:
        return "-", "-"
    sha, _, date = out.partition(" ")
    return sha[:8], date


def shallow_state(repo_dir: str) -> tuple[bool, str]:
    """浅克隆双路判别：rev-parse ＋ .git/shallow 首行边界；返回 (是否浅, 边界sha)。"""
    try:
        flag = _git(repo_dir, "rev-parse",
                    "--is-shallow-repository").strip()
    except subprocess.CalledProcessError:
        flag = "false"
    shallow = flag == "true"
    boundary = ""
    shallow_file = os.path.join(repo_dir, ".git", "shallow")
    if os.path.isfile(shallow_file):
        with open(shallow_file, encoding="utf-8", errors="replace") as fh:
            boundary = fh.readline().strip()
        shallow = True
    return shallow, boundary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", default="")
    ap.add_argument("--rev", default="atomgit/main")
    ap.add_argument("--repo-json", default="",
                    help="仓侧清单 JSON（机验时由任一侧预生成）")
    ap.add_argument("--machine-json", default="",
                    help="机侧清单 JSON（机验时由站机独立重出后拉回）")
    ap.add_argument("--remote", default="root@47.76.42.139")
    ap.add_argument("--remote-dir",
                    # EXTTEST-001 D-1：参数化——环境变量 TDCA_REMOTE_DIR 可覆写，
                    # 缺省照旧（⛔不改站机实况默认）。
                    default=os.environ.get(
                        "TDCA_REMOTE_DIR",
                        "/root/tdca-site/gateway-channel-cc0c5fd"))
    ap.add_argument("--identity",
                    default=r"C:\Users\22850\.ssh\tdca-cloud-deploy")
    ap.add_argument("--extra-host", default="",
                    help="兜底 host 件 JSON 清单（已逐件经智库确认之相对路径）")
    args = ap.parse_args()

    # 起手闸（⛔先于任何清单采集/远端动作）：浅克隆命中即拒绝出数
    shallow, boundary, branch, head = False, "", "", ""
    if args.repo_dir:
        shallow, boundary = shallow_state(args.repo_dir)
        try:
            branch = _git(args.repo_dir, "rev-parse",
                          "--abbrev-ref", "HEAD").strip()
            head = _git(args.repo_dir, "rev-parse", "HEAD").strip()[:8]
        except subprocess.CalledProcessError:
            pass
    b8 = boundary[:8] or "无"
    if shallow:
        print(f"[syncdir] 取数自证：浅=true｜边界={b8}｜支={branch}｜HEAD={head}")
        print(f"○ 无从查（浅克隆·边界 {b8}）")
        print("[syncdir] 防浅闸（SHALLOWGATE-001 §二）：历史窗不全，D/R 判别"
              "不可信，拒绝出数；git fetch --unshallow 复原后复跑。")
        return 3
    print(f"[syncdir] 取数自证：浅=false｜边界={b8}｜支={branch}｜HEAD={head}")

    extra = set(json.loads(args.extra_host)) if args.extra_host else set()

    if args.repo_json:
        repo = json.load(io_open(args.repo_json))
    else:
        if not args.repo_dir:
            print("[syncdir] RED: 须给 --repo-dir 或 --repo-json")
            return 2
        try:
            repo = repo_manifest(args.repo_dir, args.rev, REPO_PREFIX)
        except subprocess.CalledProcessError as exc:
            print(f"[syncdir] RED: 仓侧清单失败：{exc}")
            return 2
    if args.machine_json:
        machine = json.load(io_open(args.machine_json))
    else:
        try:
            machine = remote_manifest(args.remote, args.remote_dir,
                                      args.identity)
        except subprocess.CalledProcessError as exc:
            print(f"[syncdir] RED: 站机侧清单失败：{exc}")
            return 2

    M, R, D, HOST, CRLF = [], [], [], [], []
    for rel, mm in machine.items():
        norm = rel.replace("\\", "/").lstrip("./")
        if norm not in repo:
            cls = host_class(norm, extra)
            (HOST if cls else M).append((norm, cls))
    for rel, rh in repo.items():
        mm = machine.get(rel)
        if mm is None:
            D.append((rel, "机缺件"))
            continue
        if mm["raw"] == rh["raw"]:
            continue
        if mm.get("nrm") and mm["nrm"] == rh["nrm"]:
            CRLF.append(rel)
            D.append((rel, "行尾差(CRLF)"))
            continue
        hit = (history_match(args.repo_dir, args.rev, REPO_PREFIX, rel,
                             mm["nrm"]) if args.repo_dir else None)
        if hit:
            D.append((rel, f"机=历史版 {hit}"))
        else:
            R.append(rel)

    total_pairs = len(repo)
    diff = len(M) + len(R) + len(D)
    print(f"[syncdir] 比对域 {REPO_PREFIX} ↔ {args.remote_dir}")
    print(f"[syncdir] 仓侧 {total_pairs} 件（rev {args.rev}），机侧 {len(machine)} 件")
    print(f"[syncdir] M（机有仓无）{len(M)} ｜ R（机改仓未改→当日回仓）{len(R)} ｜ "
          f"D（仓改机未更→待刷机）{len(D)}（含行尾差 {len(CRLF)}）")
    print(f"[syncdir] 两个总数：差异行 {diff} ｜ host 七类只登记 {len(HOST)}")
    if HOST:
        print("[syncdir] host 七类（只登记不回仓）：")
        for rel, cls in sorted(HOST):
            print(f"  - [{cls}] {rel}")
    if M:
        print("[syncdir] M 逐件（入仓程序／存疑候确认，⛔自行归豁免）：")
        for rel, _ in sorted(M):
            print(f"  - {rel}")
    if R:
        print("[syncdir] R 逐件（当日回仓义务）：")
        for rel in sorted(R):
            sha8, date = (last_commit_info(args.repo_dir, args.rev,
                                           REPO_PREFIX, rel)
                          if args.repo_dir else ("-", "-"))
            print(f"  - {rel}｜史窗命中 0（窗 ≤50）｜末入仓 {sha8}（{date}）")
    if D:
        print("[syncdir] D 逐件（待刷机）：")
        for rel, tag in sorted(D):
            print(f"  - {rel}（{tag}）")
    if not diff and not HOST:
        print("[syncdir] 零差异（一行短报口径）")
    return 1 if diff else 0


def io_open(path: str):
    import io
    return io.open(path, encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
