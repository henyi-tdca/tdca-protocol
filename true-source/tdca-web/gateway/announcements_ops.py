# -*- coding: utf-8 -*-
"""
A-23 公告栏：/api/v1/announcements/* —— 站点对外公告区。

口径（创始人 2026-10-04 明示）：
  - 本区只授权【建公告栏这一功能】；初始状态【空栏】——⛔ 不预置内容、
    ⛔ 不预置示例公告冒充正式公告；
  - 公告内容须创始人逐次明示后才可发布；发布入口仅 operator／founder，
    发布落 NCA 存证链（data_provenance=real）；
  - 对外纪律：零内部编号、零凭据值、零人名、零自然人敏感信息；
  - 公开读取（对外可见，无需登录）；写入口会话鉴权 fail-closed。
SPDX-License-Identifier: TDCA-Internal
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from db import get_session, get_sessionmaker  # noqa: E402
from db import models as M  # noqa: E402
from api_v1 import (_consumer_face_m1, _nca_append, _nca_watermark,  # noqa: E402
                    _nature_of, _require_session_user, _utc)  # noqa: E402
from ops_auth_gate import require_write_privilege  # noqa: E402  AUTHFOUR-001/D-1

router = APIRouter(prefix="/api/v1/announcements", tags=["announcements"])


@router.get("/list")
def announcements_list():
    """公告栏公开列表（对外可见；按发布时间倒序；初始空栏如实报 count=0）。"""
    with get_session() as s:
        rows = (s.query(M.Announcement)
                .order_by(M.Announcement.published_at.desc()).all())
    nature = _nature_of([r.data_provenance for r in rows]) if rows else "simulated"
    # API-SHAPE F-3 兼容期：新增 data.items/data.total 统一形态，旧键 count/announcements 保留 ≥1 版
    return _nca_watermark({
        "count": len(rows),
        "announcements": [{"announcement_id": r.announcement_id, "title": r.title,
                           "body": r.body, "published_at": r.published_at}
                          for r in rows],
        "items": [{"announcement_id": r.announcement_id, "title": r.title,
                   "body": r.body, "published_at": r.published_at}
                  for r in rows],
        "total": len(rows),
        "note": "公告栏（对外公告区）——公告内容须经创始人明示后由运营发布；"
                "空栏为常态，不预置内容"},
        nature=nature) | _consumer_face_m1()  # FACE-FIX-001 F-3：M-1 三键附加（公告内容未动）


class AnnouncementPublish(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str
    body: str


@router.post("/publish", status_code=201)
def announcement_publish(req: AnnouncementPublish, request: Request,
                         user: dict = Depends(require_write_privilege("operator", action="发布公告"))):
    """发布公告（operator／founder；落 NCA 存证链。⛔ 内容未经创始人明示不得发布）。"""
    title = req.title.strip() if req.title else ""
    body = req.body.strip() if req.body else ""
    if not title or not body:
        raise HTTPException(400, "title / body 不得为空")
    aid = f"AN-{uuid.uuid4().hex[:10]}"
    nca_ref = _nca_append("SiteAnnounce",
                          f"gateway:announcements/publish:{aid}",
                          artifact_path=f"announcements:{aid}", prov="real")
    with get_sessionmaker().begin() as s:
        s.add(M.Announcement(announcement_id=aid, title=title, body=body,
                             published_by=user.get("username"), nca_ref=nca_ref,
                             data_provenance="real", published_at=_utc()))
    return _nca_watermark({"announcement_id": aid, "title": title,
                           "nca_ref": nca_ref,
                           "note": "公告已发布并入存证链；对外纪律：零内部编号、"
                                   "零凭据值、零人名、零自然人敏感信息"},
                          nature="real")
class AnnouncementWithdraw(BaseModel):
    model_config = ConfigDict(extra="forbid")
    announcement_id: str


@router.post("/withdraw", status_code=200)
def announcement_withdraw(req: AnnouncementWithdraw, request: Request,
                          user: dict = Depends(require_write_privilege("operator", action="撤回公告"))):
    """撤回公告（operator／founder；须创始人明示；落 NCA 存证链。
    物理删行——发布与撤回双事件均入存证链可溯，列表即刻不再展示）。"""
    aid = (req.announcement_id or "").strip()
    if not aid:
        raise HTTPException(400, "announcement_id 不得为空")
    with get_session() as s:
        row = s.get(M.Announcement, aid)
        if row is None:
            raise HTTPException(404, "公告不存在或已撤回")
        title = row.title
    nca_ref = _nca_append("SiteAnnounce",
                          f"gateway:announcements/withdraw:{aid}",
                          artifact_path=f"announcements:{aid}", prov="real")
    with get_sessionmaker().begin() as s:
        s.query(M.Announcement).filter(M.Announcement.announcement_id == aid).delete()
    return _nca_watermark({"announcement_id": aid, "withdrawn_title": title,
                           "nca_ref": nca_ref,
                           "note": "公告已撤回；发布与撤回双事件均入 NCA 存证链可溯"},
                          nature="real")

# =====================================================================
# FINAL3-001 段A 批收：尾斜杠空段钉 400（乙案逐端点精确路由；实测 2026-12-15）
# 背景：下列固定段本有精确路由，其尾斜杠空段变体 /<seg>/ 原无命中，被 starlette
# redirect_slashes 307 折入前缀内捕获路由（或同资源精确路由）→ 终态旁路
# （与 DFACE-001 /gate/ 同型）。逐段钉精确路由吃掉空段请求，旁路即断；
# ⛔ 不动捕获路由本身——合法号尾斜杠 307 在册行为保留（DFACE-001 A-3 判据 2）。
# 新增路由纳入机制（DFACE-001 A-2 附句）：凡本前缀新增固定段，其 /<seg>/ 空段变体
# 须同步钉 400，列入 code review 清单与新增端点自检模板第一项。
# =====================================================================
@router.get("/list/")
def empty_segment_list_f3a():
    """FINAL3-001 段A：/list/ 尾斜杠空段钉 400（原 307 折入捕获 → 终态 200）。"""
    raise HTTPException(400, "路径末段为空（段不合法）：/list/ ⛔为空（FINAL3-001 段A）")


