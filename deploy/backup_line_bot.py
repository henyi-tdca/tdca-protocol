# -*- coding: utf-8 -*-
# TDCA 每日备份一行回报：ssh 登站机核当日备份，投一行至 FROM-EXEC
# 注意：备份文件名时间戳为 UTC，判「当日」按站机本地 mtime（+08）计
#
# ── 入仓溯源（GAP2-R-001 R-3 裁定①入仓，2026-12-09）──
# 本件为通报生成器之仓内正本（deploy/backup_line_bot.py，与 deploy/backup_db.py 同处）。
# 运行实例：Kimi Work 定时任务资产（每日 07:13 +08 触发）：
#   E:\KimiData\daimon-share\daimon\agents\main\blueprint\automations\automation_49e6548e-6f3e-4ecc-8530-21a008cacabc\assets\automation.py
# 改动口径：以仓内本件为版本源，运行实例随每日通报任务从本件同步；版本以 git 提交为准。
import subprocess, os, datetime, shutil

SSH_KEY = r'C:\Users\22850\.ssh\tdca-cloud-deploy'
HOST = 'root@47.76.42.139'
MAILBOX = r'C:\Users\22850\Desktop\TDCA交付取件\_MAILBOX\FROM-EXEC'
REMOTE_DIR = '/root/tdca-site/backups/daily-db'

# GAPFIX-001（2026-12-09）通报行四要素：件数（实数）·总字节·源·校验结果。
# 件数覆盖全链：库备（daily-db 当日 manifest 数）＋异地源目录（/root/backups-daily/当日 实文件数）。
# 校验：异地源目录内 sha256sum -c（依赖 daily-site-backup.sh 相对路径口径，已同步修正）。
# 以 manifest 判当日：manifest 于备份时刻新建，sqlite 因 copy2 继承源库 mtime 不可用于判日
REMOTE_CMD = (
    f'cd {REMOTE_DIR} && '
    'latest=$(ls -t tdca-db-*.sqlite.manifest.json 2>/dev/null | head -1 | sed s/.manifest.json//); echo "L:$latest"; '
    'n1=$(find . -maxdepth 1 -name "tdca-db-*.sqlite.manifest.json" -newermt "$(date +%F) 00:00" 2>/dev/null | wc -l); echo "N1:$n1"; '
    'b1=$(for m in $(find . -maxdepth 1 -name "tdca-db-*.sqlite.manifest.json" -newermt "$(date +%F) 00:00" 2>/dev/null); do s=${m%.manifest.json}; [ -f "$s" ] && du -cb "$s"; done | tail -1 | cut -f1); echo "B1:$b1"; '
    'D=/root/backups-daily/$(date +%F); '
    'n2=$(find "$D" -maxdepth 1 -type f 2>/dev/null | wc -l); echo "N2:$n2"; '
    'b2=$(du -cb "$D"/* 2>/dev/null | tail -1 | cut -f1); echo "B2:$b2"; '
    'if [ -f "$D/SHA256SUMS" ]; then chk=$(cd "$D" && sha256sum -c SHA256SUMS >/dev/null 2>&1 && echo OK || echo FAIL); else chk=无SHA256SUMS; fi; echo "C:$chk"; '
    'tail -1 /root/tdca-site/backups/push-backup.log 2>/dev/null | grep -q OK && echo "P:OK" || echo "P:FAIL"'
)

SSH_CANDIDATES = [
    r'E:\KimiData\daimon-bundle\runtime\git\usr\bin\ssh.exe',
    shutil.which('ssh'),
    r'C:\Windows\System32\OpenSSH\ssh.exe',
]


def _ssh(remote_cmd):
    last = (255, '', 'no ssh candidate')
    seen = set()
    for ssh in SSH_CANDIDATES:
        if not ssh or ssh in seen or not os.path.exists(ssh):
            continue
        seen.add(ssh)
        try:
            r = subprocess.run(
                [ssh, '-i', SSH_KEY, '-o', 'StrictHostKeyChecking=no', '-o', 'ConnectTimeout=20',
                 HOST, remote_cmd],
                capture_output=True, timeout=60)
            rc = r.returncode
            out = r.stdout.decode('utf-8', 'replace').strip()
            err = r.stderr.decode('utf-8', 'replace').strip()
        except Exception as e:
            rc, out, err = 255, '', f'{type(e).__name__}: {e}'
        last = (rc, out, err)
        if rc == 0 and out:
            return rc, out, err
    return last


def run(ctx):
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d')
    line = None
    rc, out, err = _ssh(REMOTE_CMD)
    if rc == 0 and out:
        kv = {}
        for ln in out.splitlines():
            if len(ln) > 2 and ln[1] == ':':
                kv[ln[0]] = ln[2:].strip()
        latest = kv.get('L', '无')
        n1, b1 = kv.get('N1', '0'), kv.get('B1', '0')
        n2, b2 = kv.get('N2', '0'), kv.get('B2', '0')
        chk, push = kv.get('C', '?'), kv.get('P', 'FAIL')
        try:
            n_int = int(n1) + int(n2)
        except ValueError:
            n_int = 0
        n = f'{n_int}（库备 {n1}＋异地 {n2}）'
        b = str((int(b1) if b1.isdigit() else 0) + (int(b2) if b2.isdigit() else 0))
        src = '站机·库tdca.db＋网关配置→备份机'
        if n_int >= 1 and chk == 'OK' and push == 'OK':
            line = f'BACKUP｜{today}｜件数 {n}｜总字节 {b}｜源 {src}｜最新件 {latest}｜校验 {chk}｜推送 {push}｜结果 OK'
        elif n_int >= 1:
            line = f'BACKUP｜{today}｜件数 {n}｜总字节 {b}｜源 {src}｜最新件 {latest}｜校验 {chk}｜推送 {push}｜结果 FAIL 件在而校验或推送未过'
        else:
            line = f'BACKUP｜{today}｜件数 0｜总字节 0｜源 {src}｜最新件 {latest}｜校验 无件｜推送 {push}｜结果 FAIL 当日无备份件（最近一件 {latest}）'
    else:
        tail = (err or 'no output').splitlines()
        tail = tail[-1][:60] if tail else 'no output'
        line = f'BACKUP｜{today}｜件数 ?｜总字节 ?｜最新件 ?｜结果 FAIL 站机核查失败（rc={rc}：{tail}）'

    try:
        os.makedirs(MAILBOX, exist_ok=True)
        fname = os.path.join(MAILBOX, f'TDCA-EXEC-BACKUP-LINE-{today}.md')
        with open(fname, 'w', encoding='utf-8', newline='\n') as f:
            f.write(line + '\n')
        written = fname
    except Exception as e:
        written = f'写入信箱失败：{type(e).__name__}'
    return {"artifact": {"summary": line, "mailbox": written}}


if __name__ == '__main__':
    print(run({})['artifact']['summary'])
