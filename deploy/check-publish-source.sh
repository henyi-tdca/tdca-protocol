#!/bin/bash
# =============================================================================
# TDCA 制度水印
# FC-ID: TDCA-FC-OPS-001 | 目标函数: 发布源树白名单校验（TREE-ISOLATE-001 块C-1）
# 约束矩阵: 创始人裁断「老版的构建树要隔离」；FRONTEND-ROLLBACK-001 口径四条#1
# 用法: check-publish-source.sh <待发布源树路径>
#   路径属白名单（唯一 true-source/tdca-site）→ exit 0
#   白名单外（含归档树）→ 打印拦截原因 → exit 1（⛔ 发布）
# 嵌入: 发布流程第一步 / CI job；fail 即阻断
# =============================================================================
set -euo pipefail

ALLOWED="true-source/tdca-site"

if [ $# -ne 1 ]; then
  echo "用法: $0 <待发布源树路径>" >&2
  exit 64
fi

IN="$(cd "$1" 2>/dev/null && pwd)" || { echo "❌ 路径不存在: $1"; exit 66; }

# 归一化：取相对仓根判断（向上一级找含 true-source 的根）
ROOT="$IN"
while [ "$ROOT" != "/" ] && [ ! -d "$ROOT/true-source" ]; do ROOT="$(dirname "$ROOT")"; done
if [ ! -d "$ROOT/true-source" ]; then
  echo "❌ 无法定位仓根（true-source 不存在）: $IN"
  exit 66
fi

REL="${IN#"$ROOT"/}"

# 必须指向站点源码树本体（其内须有 vite.config.ts 与 package.json 双特征，⛔ 只核目录名）
case "$REL" in
  "$ALLOWED")
    [ -f "$IN/vite.config.ts" ] && [ -f "$IN/package.json" ] || {
      echo "❌ 路径在白名单但缺构建特征（vite.config.ts/package.json）: $REL"
      exit 1
    }
    echo "✅ 发布源树在白名单: $REL"
    exit 0
    ;;
  archive/frontend-legacy/*|true-source/tdca-web/tdca-frontend|true-source/tdca-web/tdca-frontend/*)
    echo "❌ 拦截：归档/旧版前端树，自 11-26 与 11-28 两次误发事故起永久禁止作为发布源（TREE-ISOLATE-001）"
    exit 1
    ;;
  *)
    echo "❌ 拦截：非白名单发布源（唯一在役前端树 = $ALLOWED）: $REL"
    exit 1
    ;;
esac
