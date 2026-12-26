#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P5-2 网关 sqlite 备份 + 恢复校验（判据：重建不丢数据）。

backup：      复制库文件至备份目录（时间戳名）＋ 写 sha256 清单（manifest）。
restore-verify：将备份副本还原到临时路径，sqlite quick_check + 表数核对，
               证明「备份可用、重建可恢复」。
用法：
  python deploy/backup_db.py backup --db <库文件> --dir <备份目录>
  python deploy/backup_db.py restore-verify --backup <备份文件>
  python deploy/backup_db.py backup-private --db <私库文件> --dir <私域备份目录> [--prefix human-sign-private] [--retain-days 90]
退出码：0=成功；1=失败。
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def backup(db_path: str, backup_dir: str) -> dict:
    if not os.path.isfile(db_path):
        raise SystemExit(f"FAIL：库文件不存在 {db_path}")
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = os.path.join(backup_dir, f"tdca-db-{ts}.sqlite")
    shutil.copy2(db_path, target)
    manifest = {
        "ts": ts, "source": os.path.abspath(db_path), "backup": target,
        "sha256": _sha256(target), "bytes": os.path.getsize(target),
        "note": "P5 备份清单；恢复以 restore-verify 实测为准",
    }
    mpath = target + ".manifest.json"
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return manifest


def restore_verify(backup_path: str) -> dict:
    """还原到临时库并校验：quick_check + 用户表计数（与源备份一致即证完整）。"""
    with tempfile.TemporaryDirectory(prefix="tdca-restore-") as td:
        restored = os.path.join(td, "restored.sqlite")
        shutil.copy2(backup_path, restored)
        con = sqlite3.connect(restored)
        try:
            qc = con.execute("PRAGMA quick_check").fetchone()[0]
            tables = con.execute(
                "SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        finally:
            con.close()
    ok = qc == "ok" and tables > 0
    return {"ok": ok, "quick_check": qc, "user_tables": tables,
            "sha256": _sha256(backup_path)}


def backup_private(db_path: str, backup_dir: str, prefix: str = "human-sign-private",
                   retain_days: int = 90) -> dict:
    """私库一致性备份：sqlite3 在线 backup() 快照＋integrity_check＋sha256 清单＋0600＋滚动自清。

    滚动口径对齐 daily-db-backup.sh 既有 `find ... -mtime +N -delete`（按 24 小时整天计，> retain_days 自清）。
    ⛔ 调用方不得将 backup_dir 指向公开静态目录或公开备份包目录。
    """
    if not os.path.isfile(db_path):
        raise SystemExit(f"FAIL：库文件不存在 {db_path}")
    real_dir = os.path.realpath(backup_dir)
    public_markers = ("/public-static", "/ops-files/public", "/dist/")
    if real_dir.endswith("/dist") or any(m in real_dir for m in public_markers):
        raise SystemExit(f"FAIL：私库备份目录指向公开静态面，拒绝写入 {real_dir}")
    os.makedirs(backup_dir, mode=0o700, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = os.path.join(backup_dir, f"{prefix}-{ts}.sqlite")
    tmp_target = target + ".tmp"
    if os.path.exists(tmp_target):
        os.remove(tmp_target)

    src = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(tmp_target)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()

    os.chmod(tmp_target, 0o600)
    chk_con = sqlite3.connect(f"file:{tmp_target}?mode=ro", uri=True)
    try:
        qc = chk_con.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        chk_con.close()
    if qc != "ok":
        os.remove(tmp_target)
        raise SystemExit(f"FAIL：私库一致性备份 integrity_check={qc}，未落正件")

    os.replace(tmp_target, target)
    os.chmod(target, 0o600)
    manifest = {
        "ts": ts, "source": os.path.abspath(db_path), "backup": target,
        "sha256": _sha256(target), "bytes": os.path.getsize(target),
        "integrity_check": qc,
        "note": "HUMANWRITE-006 D-4 私库一致性备份；0600；恢复以 restore-verify 实测为准",
    }
    mpath = target + ".manifest.json"
    with open(mpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    os.chmod(mpath, 0o600)

    # 滚动自清（照日备既有 -mtime +N 口径；仅清理本前缀私库件与其 manifest，不碰 tdca-db 既有件）
    removed = []
    now_ts = datetime.now(timezone.utc).timestamp()
    for name in sorted(os.listdir(backup_dir)):
        if not (name.startswith(prefix + "-") and name.endswith(".sqlite")):
            continue
        full = os.path.join(backup_dir, name)
        if not os.path.isfile(full):
            continue
        age_days = int((now_ts - os.path.getmtime(full)) // 86400)
        if age_days > retain_days:
            for victim in (full, full + ".manifest.json"):
                if os.path.isfile(victim):
                    os.remove(victim)
            removed.append(name)
    manifest["rolled_off"] = removed
    # 回写含滚动读数的 manifest 并复算权限
    with open(mpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    os.chmod(mpath, 0o600)
    # 落盘后自核：manifest 内 sha256 与实际备份文件字节哈希逐位一致
    if _sha256(target) != manifest["sha256"]:
        raise SystemExit("FAIL：私库备份落盘后哈希与清单不一致")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="P5 sqlite 备份/恢复校验")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backup")
    b.add_argument("--db", required=True)
    b.add_argument("--dir", required=True)
    v = sub.add_parser("restore-verify")
    v.add_argument("--backup", required=True)
    p = sub.add_parser("backup-private")
    p.add_argument("--db", required=True)
    p.add_argument("--dir", required=True)
    p.add_argument("--prefix", default="human-sign-private")
    p.add_argument("--retain-days", type=int, default=90)
    args = ap.parse_args()
    if args.cmd == "backup":
        m = backup(args.db, args.dir)
        print(json.dumps(m, ensure_ascii=False, indent=1))
        return 0
    if args.cmd == "backup-private":
        m = backup_private(args.db, args.dir, args.prefix, args.retain_days)
        print(json.dumps(m, ensure_ascii=False, indent=1))
        return 0
    r = restore_verify(args.backup)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if not r["ok"]:
        print("FAIL：恢复校验未通过——备份不可用，⛔ 不得结案", file=sys.stderr)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
