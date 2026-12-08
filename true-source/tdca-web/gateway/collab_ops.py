# -*- coding: utf-8 -*-
"""
STATUSPANE-001 · 状态面「协作交付」只读端点（/api/v1/collab/deliveries）

制度口径（照 TDCA-HANDOFF-EXEC-L1SI245-STATUSPANE-001 V1.1）：
- 纯增面：⛔ 改鉴权／白名单／访问控制；⛔ 动其它族／既有接口返回／数据语义；
  ⛔ 面外写入／埋点／外部资源。
- 匿名只读（同现有公开面），值须与台账一致。
- 值源＝台账件 gateway/data/collab_deliveries.json ——由智库侧登记器生成后交付；
  执行侧 ⛔ 自建 ⛔ 自填值。本模块只定义「读契约」，⛔ 含任何台账值。

台账件读契约（供登记器生成时对照，schema 以本段为准）：
{
  "generated_at": "ISO-8601（+08 或 Z）",
  "generated_by": "登记器标识（自由文本）",
  "items": [
    {"id": "件标识（自由文本）", "name": "件名", "status": "状态位",
     "landing": "公示落点"}
  ]
}
件序与件数以台账件为准；台账件缺如时端点照常 200，items 退回结构骨架
（件名／公示落点＝公开事实，非台账值），状态位一律显「待登记器生成」，
data_nature＝registry_pending——面可读、值不伪造。
"""

import json
import os

from fastapi import APIRouter

from api_v1 import _nca_watermark  # noqa: E402 公开信封惯例（单一事实源）

router = APIRouter(prefix="/api/v1/collab", tags=["collab"])

_LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "data", "collab_deliveries.json")

# 结构骨架：三件试点之件名与公示落点为公开事实（-847 回报载），非台账值；
# 状态位恒由台账件供给，骨架不预填。
_SKELETON = [
    {"id": "PUBLICFACE-001", "name": "公开目录双端点", "status": None,
     "landing": "/api/v1/authorization/rules/catalog ＋ /api/v1/ownership/catalog"},
    {"id": "LIBDOC-001", "name": "openapi.json（公开清单）", "status": None,
     "landing": "/openapi.json"},
    {"id": "ADAPTPUB-002", "name": "新首页（PC＋移动）＋适配包公开", "status": None,
     "landing": "docs/adapt/（首页下载入口）"},
]


def _load_ledger():
    """读台账件；缺如／坏 JSON／无 items 一律返回 None（不抛、不伪造）。"""
    try:
        with open(_LEDGER, encoding="utf-8") as f:
            d = json.load(f)
        items = d.get("items")
        if not isinstance(items, list):
            return None
        return d
    except Exception:
        return None


@router.get("/deliveries")
def collab_deliveries():
    """状态面「协作交付」块数据源：三件之当前态（值源＝台账件）。"""
    d = _load_ledger()
    if d is None:
        return _nca_watermark({
            "source": "registry_pending",
            "items": [
                {**it, "status": "待登记器生成"} for it in _SKELETON
            ],
        }, nature="registry_pending")
    return _nca_watermark({
        "source": "registry",
        "generated_at": d.get("generated_at"),
        "items": d["items"],
    }, nature="registry")
