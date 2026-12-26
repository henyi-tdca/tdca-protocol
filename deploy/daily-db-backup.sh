#!/bin/bash
# 每日库备份：制度脚本 deploy/backup_db.py（P5-2），落 /root/tdca-site/backups/daily-db/
set -e
TS=$(date +%Y%m%d-%H%M%S)
docker cp deploy-gateway-1:/data/tdca.db /tmp/tdca-db-src-$TS.sqlite
python3 /root/tdca/deploy/backup_db.py backup --db /tmp/tdca-db-src-$TS.sqlite --dir /root/tdca-site/backups/daily-db
rm -f /tmp/tdca-db-src-$TS.sqlite
# ENTRY-001 步3＋（-622 事故补口）：nginx 访问日志随库同备——运行痕迹纳入容灾面
# 增量极小；90 天前旧快照自清，防无界累积
NGINX_LOG=/root/tdca-site/nginx-logs/access.log
if [ -f "$NGINX_LOG" ]; then
  cp "$NGINX_LOG" /root/tdca-site/backups/daily-db/nginx-access-$TS.log
  find /root/tdca-site/backups/daily-db -name 'nginx-access-*.log' -mtime +90 -delete
fi

# HUMANWRITE-006 D-4：human-sign 私库一致性备份入日备（sqlite3 在线 backup API＋SHA256 清单＋0600＋既有 90 天滚动口径）
# 落点与 daily-db 同私域目录（⛔ 公开备份包／云公域），文件权限由 backup_db.py 显式置 0600；失败经 set -e 显式非零退出。
HS_PRIVATE_SRC=/var/lib/docker/volumes/deploy_tdca-db/_data/human-sign-private.sqlite3
if [ -f "$HS_PRIVATE_SRC" ]; then
  python3 /root/tdca/deploy/backup_db.py backup-private --db "$HS_PRIVATE_SRC" --dir /root/tdca-site/backups/daily-db
fi
