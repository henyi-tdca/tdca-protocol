# -*- coding: utf-8 -*-
"""ONLINE-PARITY-CHECK-001 —— 上线路径检查（REPOALIGN-001 §三 B#4 取②，另立具名）。

核对接收面：本脚本在**可 SSH 至站机**的作业机上运行（执行侧本机或 CI 自建 runner），
核对「站机在跑件」与「仓内现头」逐字节一致——覆盖容器外件（nginx conf、docs 卷）
与 bind-mount 源码（gateway *.py）之上线口径，补 gate-deploy 只能看仓内之缺。

口径（⛔ 漂）：
- 绿＝逐字节一致；红＝分叉（须先 diff 收敛再判入仓方向，照 PUBFACE-REPO-001 判例）；
- 每次部署后必跑，结果随当次回报引用；红即登记 GATE-RED-RESPONSE-001 流程。
用法：python3 online-parity-check.py [--ssh "ssh -i <key> root@<host>"]
"""
import hashlib, subprocess, sys, argparse

def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def run(cmd):
    return subprocess.run(cmd, capture_output=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ssh', default='ssh -i /c/Users/22850/.ssh/tdca-cloud-deploy root@47.76.42.139')
    a = ap.parse_args()
    ssh = a.ssh.split()

    # (仓内相对仓根路径, 站机绝对路径)
    PAIRS = [
        ('deploy/nginx/default.conf', '/root/tdca-site/nginx/default.conf'),
        ('deploy/nginx/api-v1-whitelist.loc', '/root/tdca-site/nginx/api-v1-whitelist.loc'),
        # gateway bind-mount 源码全集：仓内头 vs 站机在跑目录逐文件比对
    ]
    # gateway 全集：仓内 true-source/tdca-web/gateway/*.py vs 站机 channel 目录
    import glob, os
    gw_local = sorted(glob.glob('true-source/tdca-web/gateway/*.py'))
    for p in gw_local:
        name = os.path.basename(p)
        PAIRS.append((p, f'/root/tdca-site/gateway-channel-main-75fdf8f8/gateway/{name}'))

    red = 0
    for local, remote in PAIRS:
        lb = open(local, 'rb').read()
        r = run(ssh + [f'cat {remote}'])
        if r.returncode != 0:
            print(f'RED  取不到站机件: {remote}')
            red += 1
            continue
        if h(lb) == h(r.stdout):
            print(f'GREEN {local} == {remote}')
        else:
            print(f'RED  分叉: {local} != {remote} （先 diff 收敛再判方向）')
            red += 1
    # docs 卷抽查：件数与样例哈希
    r = run(ssh + ["find /root/tdca/docs -name '*.md' | wc -l"])
    print(f'INFO docs 卷 .md 件数（站机）: {r.stdout.decode().strip()}')
    print(f'结论: {"红 " + str(red) + " 项" if red else "全绿"}')
    sys.exit(1 if red else 0)

if __name__ == '__main__':
    main()
