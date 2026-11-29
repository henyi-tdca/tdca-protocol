# ⛔ 禁发标记 · DO NOT PUBLISH

## 本树永久禁止作为发布源

本目录 `archive/frontend-legacy/tdca-frontend/` 为 **旧版前端构建树归档**（自 `true-source/tdca-web/tdca-frontend` 移入，保留全部历史）。

## 事故依据（两次同因误发）

| 次 | 时点 | 事实 | 站机备份证据 |
|---|------|------|--------------|
| 一 | 2026-11-26 | 误发本树构建 ⟹ 创始人投诉「回老版」⟹ 当日回退 | `dist.bak-frontendwrongtree-20261126` |
| 二 | 2026-11-28 02:38 | ADAPTPUB-002 再误发本树（bundle `index-yTwgX7H4.js`），覆盖 11-27 正确版，至 11-29 未回退 | `dist.bak-adaptpub002-predeploy-20261128` |

处置依据：创始人 2026-11-29 逐字「这个事故不是一次出现，那个老版的构建树要隔离」（TREE-ISOLATE-001）。

## 现行口径

- **在役前端树唯一**：`true-source/tdca-site/`（发布必过 `deploy/check-publish-source.sh` 白名单校验）。
- 构建产物归属必过 `deploy/check-artifact-attribution.py` 核验（⛔ 以目录名/壳 title 判定）。
- 本树仅作历史留档可读；**⛔ 构建 ⛔ 发布 ⛔ 作为任何部署输入**。

*TREE-ISOLATE-001 块 B · 2026-11-29（+08）*
