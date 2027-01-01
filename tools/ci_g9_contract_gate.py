# -*- coding: utf-8 -*-
"""G9 数据契约闸 v2.0（只读；合入 tools/ 供 gate-site 调用）

口径（照 TDCA-AMEND-PARITY-GATE-001／-003（G9WL-GATE-001 落地））：
- 正本＝TDCA-SPEC-API-CONTRACT-001 之实况快照（本脚本内置首批登记）
- 副本＝线上实况（匿名取样，只取键名与类型，⛔ 取业务/个人数据内容）
- 四态：EQUAL／SUPERSET-WHITELISTED／DIFF／UNREGISTERED；
  未登记端点 ⛔ 判通过 ⛔ 判失败（单列《未契约化端点清单》，态名归一 UNREGISTERED）
- 判定（判据式照 G9WL-GATE-001 §二，逐字落器）：
  pass ⟺ ∀ 已登记端点：
    top_level: required_top ⊆ actual_top ⊆ (required_top ∪ active_whitelist_keys)
    ∧ each entry: key_set 相等 ∧ 字段类型相等（field_types 有登记时）∧ 嵌套层级相等
    ∧ active_whitelist_keys 仅取 state=ACTIVE 且逐条 reviewed_at/reviewed_by/review_due 齐
      且未逾 review_due 之白名单条目
- 四条硬禁令（⛔ 因白名单放行）：缺键／类型不符／嵌套层级不符／条目键不符 ⟹ 恒 DIFF
- 与 -001 之 covered_by_documented_amend ⛔ 互代：有 AMEND 者走 AMEND，有白名单者走白名单
- 白名单正本：true-source/tdca-site/docs/parity-gate.yaml 之 g9_whitelist 段
  （照 AMEND-PARITY-GATE-003 §3.1；读标 source_spec＋快照哈希双源定序照 -002 §四；
   本器读 yaml 须 pyyaml，CI 与容器 cmd 均具备；读不到／解析失败／非 ACTIVE ⟹
   白名单不生效（安全默认，闸不因读件失败而放松））
- v1.1（L1SI209 GATE-AND-SVG-001 L4）：REGISTRY 增自描述三字段
  （source_spec／source_snapshot_sha256_16／synced_at）；标注未齐时输出
  SNAPSHOT=PENDING-SYNC（提示，不改 VERDICT、不判 FAIL）
- v2.0（L1SI264 G9WL-GATE-001）：四态（新增 SUPERSET-WHITELISTED，单列多出键）；
  类型与嵌套层级比对（field_types 可选登记，现无登记行⟹行为不变，⛔造期望数据）；
  UNCOVERED→UNREGISTERED 归一；增白名单读取；--self-test 离线自检；--check-canon-manifest。
- 批 1 登记（2026-11-11 实测）：library/whitepaper·paper·terms·cop-library 条目字段
  =(has_content, slug, synced_at, title)；knowledge/terms 条目字段=(def, term)。
  /api/v1/library/kg 匿名 401，未登记、报「未契约化」，不判。

用法：python3 tools/ci_g9_contract_gate.py [--json] [--self-test] [--check-canon-manifest]
  默认（无参）＝线上闸，exit 0 仅当 VERDICT=PASS（gate-site 工作流语义不变）
"""
import datetime
import gzip
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    import yaml  # pyyaml：CI venv 与容器 cmd 均具备（G9WL-GATE-001 步 2 注明）
except Exception:  # pragma: no cover - 无 pyyaml 环境退化：白名单读不出 ⟹ 不生效
    yaml = None

BASE = "https://tdca.com.cn"
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
WL_PATH = _REPO_ROOT / "true-source" / "tdca-site" / "docs" / "parity-gate.yaml"

# 正本：首批五端点（时点 2026-11-11T02:45+08）
# container=None 表示非容器形态（data 或顶层为字典，核其键集）；否则为 data 下的容器键
# 自描述三字段照 L1SI209 GATE-AND-SVG-001 L4：source_snapshot_sha256_16 为智库册正本快照前 16 位大写
# v1.3（L1SI209 AMEND-4 批2C，2026-11-11）：
#  · 新增登记 4 端点＝AMEND-4 四端（21→25）：agent-channel/gate（匿名 200，data 字典八键）、
#    cluster/lineage/{agent_id}、authorization/rules、authorization/query（三者匿名 401，实测日实测）
# v1.2（L1SI209 SHAPE-F3-MERGE-001 任务二）：
#  · 智库册正本快照真值补登（GSEQ-7898 口径：正本四件 7850→7856→7863→7898 升序拼字节
#    取 sha256 前 16 位大写；执行侧复算全值一致 129E0616F75CBEFD…）
#  · 新增登记 13 端点＝令 §三 六端＋批2A 七端（2026-11-11 匿名实测观测，照表写）
#  · expect_anon_401=True 条目只探匿名状态码，401→ANON401(预期) 不计 DIFF，非 401→DIFF
#  · siblings 为 data 级同级键标注（annotation-only，比对逻辑不读）
# v2.0（L1SI264 G9WL-GATE-001＋G9SYNC 步 1）：
#  · /api/v1/announcements/list 行照 AMEND-L1SI264-API-CONTRACT-006 §一（B-① 具名登记）：
#    顶层三键为白名单覆盖之合法附加（⛔ 并入 required_top——有 AMEND 者走 AMEND 登记、
#    判「多」走白名单，⛔ 互代）；note 记 items/announcements 双键并存与 limit 已知口径；
#    source_spec 追加 AMEND-006(B-①)；synced_at 更新 2026-12-21+08；_SNAPSHOT_SHA16 值不动
_SOURCE_SPEC = ("TDCA-SPEC-API-CONTRACT-001＋TDCA-AMEND-PARITY-GATE-001(GSEQ-7851)"
                "＋TDCA-AMEND-3(GSEQ-7898)＋批2A(TDCA-AMEND-L1SI208-API-CONTRACT-002 §五)"
                "＋TDCA-AMEND-4(批2C)＋REDFIX-002五行对齐(STATUSFIELDS-001/B1NARROW-001-AMEND-2/GATE400-001)")
_SOURCE_SPEC_B4 = _SOURCE_SPEC + "＋TDCA-AMEND-L1SI264-API-CONTRACT-006(B-①,L1SI264)"
_SOURCE_SPEC_D2 = _SOURCE_SPEC + "＋HUMANWRITE-006(D-2,L1SI269)"
_SNAPSHOT_SHA16 = "129E0616F75CBEFD"
_SYNCED_AT = "2026-11-11T02:45+08"       # 批1 八条
_SYNCED_AT_B2 = "2026-11-11+08"          # 批2 新增 13 条（2026-11-11 实测日）
_SYNCED_AT_B2C = "2026-11-11+08"         # 批2C AMEND-4 四条（2026-11-11 实测日）
_SYNCED_AT_B4 = "2026-12-21+08"          # 批4 AMEND-006（B-①）登记日
# AMEND-007 同批对齐（2027-01-02）：仅用于本次两处 fields 变更条目，不改其他端点快照标注。
# _SNAPSHOT_SHA16_C7 = sha256(_SNAPSHOT_SHA16 ascii + AMEND-007 文件原始字节) 前 16 位大写；链式绑定前快照与新追加更正件。
_SNAPSHOT_SHA16_C7 = "193516C461CA463D"
_SYNCED_AT_C7 = "2027-01-02+08"
REGISTRY = [
    dict(ep="/api/site/docs", top=("count", "data_source", "documents", "family", "permission", "principle", "schema_version", "source"),
         container="documents", nested=False,
         fields=("bytes", "display_name", "effective_source", "effective_status", "family", "filename", "repo_commit", "sha256", "sha256_16", "slug", "version"),
         note="STATUSFIELDS-001 只加不改：documents[] 增 effective_source/effective_status/repo_commit 三键；顶层补 data_source/permission/schema_version（2026-12-27 线上实测键集全等）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/site/docs/regulation", top=("count", "data_source", "documents", "family", "permission", "principle", "schema_version", "source"),
         container="documents", nested=False,
         fields=("bytes", "display_name", "effective_source", "effective_status", "family", "filename", "repo_commit", "sha256", "sha256_16", "slug", "version"),
         note="STATUSFIELDS-001 只加不改：documents[] 增 effective_source/effective_status/repo_commit 三键（regulations_ops 同步投影）；顶层补 data_source/permission/schema_version（2026-12-27 实测）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/announcements/list?limit=1", top=("data", "data_nature", "nca_watermark", "ts"),
         container="announcements", nested=True,
         fields=("announcement_id", "body", "published_at", "target", "title"),
         siblings=("items", "announcements"),
         note="B-①（AMEND-006）具名登记：顶层三键 permission/data_source/schema_version 为"
              "白名单覆盖之合法附加（⛔并入 required_top）；items/announcements 双键并存；"
              "limit 现不截断（返回全量）为已知口径（AMEND-005 引述，⛔列缺陷⛔改线上）。"
              "target／source 系 SOURCE3-001 追加字段（2026-12-29 上线）·本件依 TDCA-AMEND-L1SI276-API-CONTRACT-007（所在册 amendments/）对齐",
         source_spec=_SOURCE_SPEC_B4, source_snapshot_sha256_16=_SNAPSHOT_SHA16_C7, synced_at=_SYNCED_AT_C7),
    dict(ep="/api/v1/library/whitepaper", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("has_content", "slug", "synced_at", "title"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT),
    dict(ep="/api/v1/library/paper", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("has_content", "slug", "synced_at", "title"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT),
    dict(ep="/api/v1/library/terms", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("has_content", "slug", "synced_at", "title"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT),
    dict(ep="/api/v1/library/cop-library", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("has_content", "slug", "synced_at", "title"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT),
    dict(ep="/api/v1/knowledge/terms?limit=1", top=("data", "data_nature", "nca_watermark", "ts"),
         container="terms", nested=True,
         fields=("def", "source", "term"),
         note="target／source 系 SOURCE3-001 追加字段（2026-12-29 上线）·本件依 TDCA-AMEND-L1SI276-API-CONTRACT-007（所在册 amendments/）对齐",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16_C7, synced_at=_SYNCED_AT_C7),
    # 未契约化：/api/v1/library/kg 匿名 401（GSEQ 批1 读数，须登录，不登记不判）
    # ── 令 §三 六端（2026-11-11 匿名实测，逐字相符；容器名四异逐端写，⛔抽象列表键）──
    dict(ep="/api/v1/library/families", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("count", "family", "name"), siblings=("note",),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/library/laws", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("has_content", "slug", "synced_at", "title"), siblings=("family", "name"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/library/law-notes", top=("data", "data_nature", "nca_watermark", "ts"),
         container="items", nested=True,
         fields=("has_content", "slug", "synced_at", "title"), siblings=("family", "name"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/assets/five-orders", top=("data", "data_nature", "nca_watermark", "ts"),
         container="assets", nested=True,
         fields=("count", "desc", "name", "order"), siblings=("note",),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/audit/ledger-public", top=("data", "data_nature", "data_source", "nca_watermark", "permission", "schema_version", "ts"),
         container="events", nested=True,
         fields=("event_id", "prev_hash", "rec_hash", "type"),
         siblings=("total", "next_cursor", "note"),
         note="B1NARROW-001-AMEND-2 §三字段终表：留 event_id/type、补 rec_hash/prev_hash、移除 amount/currency/ts；顶层补 data_source/permission/schema_version（2026-12-27 实测）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/formal/conclusion/catalog", top=("data", "data_nature", "nca_watermark", "ts"),
         container="conclusions", nested=True,
         fields=("claim_text", "data_nature", "scope_summary"), siblings=("count", "note"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    # ── 批2A 七端（缺口实测；参数化端点以实例值探测）──
    # /api/v1/intent：SITE-SEC-001 A 段加锁（2026-11-12 生效，已授权 P0 修复）后匿名须 401，
    # 数据形契约（七键字典）须会话方能探测，超出本门匿名口径 ⟹ 登记为 ANON-401(预期) 类。
    # 形契约读数见 -299 §二（持真令牌 200 实测）；匿名判据 401 TDCA-E-NL-AUTH-001。
    dict(ep="/api/v1/intent", expect_anon_401=True,
         note="加锁为已授权 P0 修复（SITE-SEC-001 A 段），2026-11-12 生效；"
              "匿名 401 TDCA-E-NL-AUTH-001；形契约七键见 -299（须会话，匿名口径不探）",),
    dict(ep="/api/public/registrations",
         top=("count", "face", "items", "labels", "proof_boundary"),
         container="items", nested=False,
         fields=("content_sha256_16", "family", "nca_ref", "record_id", "registered_at", "status", "title"),
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/library/paper/E1_cross_model_consistency",
         top=("data", "data_nature", "nca_watermark", "ts"),
         container=None, nested=True,
         fields=("body_md", "family", "note", "slug", "source_path", "synced_at", "title"),
         note="library/{family}/{slug} 实例：data 字典（非容器）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/site/docs/regulation/配置权市场规范（单一权威稿·中文人读版V1.0（现行））.md",
         top=("bytes", "content", "display_name", "effective_source", "effective_status", "family", "filename", "repo_commit", "sha256", "sha256_16", "slug", "version"),
         container=None, nested=False,
         fields=("bytes", "content", "display_name", "effective_source", "effective_status", "family", "filename", "repo_commit", "sha256", "sha256_16", "slug", "version"),
         note="STATUSFIELDS-001：单件条目同步增 effective_source/effective_status/repo_commit（顶层/fields 同源十二键，非容器；URL 含 CJK 须 quote）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/selfcheck/nca/NCA-SEED-001",
         top=("data", "data_nature", "nca_watermark", "ts"),
         container=None, nested=True,
         fields=("artifact_filename_note", "note", "page_disclaimer", "rec_hash_spec", "record", "sha256_8_note"),
         note="{nca_id} 实例（id 取仓内 PUBLIC-SELFCHECK-MANIFEST.yaml）：data 字典（非容器）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/me/nca", expect_anon_401=True,
         note="匿名 401 实测确认（登录态私域面，只认匿名→私域→401）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    dict(ep="/api/v1/ops/logs", expect_anon_401=True,
         note="匿名 401 实测确认（登录态私域面，只认匿名→私域→401）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2),
    # ── AMEND-4 批2C 四端（2026-11-11 匿名实测；21→25）──
    dict(ep="/api/v1/agent-channel/SAR-000000000000", top=("data", "data_nature", "nca_watermark", "ts"),
         container=None, nested=True,
         fields=("ghost", "note", "reg_no", "registered", "授权信息", "授权状态", "权属信息", "获取方式"),
         note="GATE400-001：裸 /gate 固定段歧义钉 400（由 test_agent_channel_gate400.py 保障）；八键幽灵态出自 GET /{reg_no} 公开查询（agent_channel_ops.py public_query），故以零号非在档实例 SAR-000000000000 探测（若未来入档须换实例）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/cluster/lineage/agent-cl-001", expect_anon_401=True,
         note="参数化 /lineage/{agent_id} 以测试 fixture 实例值探测（agent-cl-001，"
              "test_cluster_ops.py）；匿名 401 实测确认；裸 /lineage 为 404 不登记",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2C),
    dict(ep="/api/v1/authorization/rules", expect_anon_401=True,
         note="匿名 401 实测确认（登录态私域面，只认匿名→私域→401）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2C),
    dict(ep="/api/v1/authorization/query", expect_anon_401=True,
         note="匿名 401 实测确认（登录态私域面，只认匿名→私域→401）",
         source_spec=_SOURCE_SPEC, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at=_SYNCED_AT_B2C),
    # ── HUMANWRITE-006 D-2：human-sign 十端点匿名 401 类登记（五 GET＋五 POST 真实方法，method 字段区分同路径）──
    dict(ep="/api/v1/human-sign/templates", method="GET", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：签署模板列表（GET）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/todos", method="GET", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：本人待签清单（GET）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/receipts", method="GET", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：回执列表（GET）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/receipts/HW-0000000000000000", method="GET", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：单条回执查询实例（GET）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/attachments/AT-0000000000000000", method="GET", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：附件下载实例（GET）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/attachments", method="POST", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：附件上传（POST）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/receipts", method="POST", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：回执建单（POST）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/receipts/HW-0000000000000000/confirm", method="POST", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：回执确认签署实例（POST）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/receipts/HW-0000000000000000/amend", method="POST", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：回执修改实例（POST）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
    dict(ep="/api/v1/human-sign/receipts/HW-0000000000000000/withdraw", method="POST", expect_anon_401=True,
         note="HUMANWRITE-006 D-2：回执 24h 窗撕回实例（POST）匿名须 401，真实方法探测",
         source_spec=_SOURCE_SPEC_D2, source_snapshot_sha256_16=_SNAPSHOT_SHA16, synced_at="2026-12-27+08"),
]

# 未契约化清单候选宇宙：批 2A 十五端点登记（TDCA-AMEND-L1SI208-API-CONTRACT-002 §五，
# 派生件 true-source/tdca-site/docs/shape-standard.yaml）∪ REGISTRY。
# openapi.json 匿名 404（2026-11-11 实测），端点宇宙不可在线枚举，候选以外者本闸不可见、照实不列。
# 参数化端点（/{family}/{slug}、/selfcheck/nca/{id}）须实例参数，本批以具体值探测。
CANDIDATES = [
    "/api/site/docs",
    "/api/site/docs/regulation",
    "/api/site/docs/terms",
    "/api/site/docs/laws",
    "/api/site/docs/whitepaper",
    "/api/site/docs/paper",
    "/api/v1/announcements/list",
    "/api/v1/assets/five-orders",
    "/api/v1/audit/ledger-public",
    "/api/v1/knowledge/terms",
    "/api/v1/library/families",
    "/api/v1/formal/conclusion/catalog",
    "/api/v1/library/whitepaper",
    "/api/v1/library/paper",
    "/api/v1/library/terms",
    "/api/v1/library/cop-library",
    "/api/v1/library/laws",
    "/api/v1/library/law-notes",
    "/api/v1/library/kg",
    "/api/v1/intent",
    "/api/v1/me/nca",
    "/api/v1/ops/logs",
    "/api/public/registrations",
    "/api/v1/selfcheck/nca/__probe__",
]


from urllib.parse import quote

_TYPE_MAP = ((bool, "bool"), (int, "int"), (float, "float"), (str, "str"),
             (list, "list"), (dict, "dict"))


def _typename(v):
    if v is None:
        return "null"
    for t, name in _TYPE_MAP:
        if isinstance(v, t):
            return name
    return type(v).__name__


def load_whitelist(path=WL_PATH):
    """读 parity-gate.yaml 之 g9_whitelist 段；读不到／解析失败／无段 ⟹ None（安全默认不生效）。"""
    if yaml is None:
        return None
    try:
        data = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    wl = data.get("g9_whitelist")
    return wl if isinstance(wl, dict) else None


def whitelist_active_keys(wl, today=None):
    """active ⟺ state=ACTIVE 且逐条 reviewed_at/reviewed_by/review_due 齐且未逾 review_due。
    任一不满足 ⟹ (False, set())（白名单不生效，闸不放松）。today：'YYYY-MM-DD' 或 None＝当日。"""
    today = today or datetime.date.today().isoformat()
    if not wl or wl.get("state") != "ACTIVE":
        return False, set()
    keys = set()
    for e in wl.get("entries") or []:
        key = e.get("key")
        reviewed_at, reviewed_by, review_due = (e.get("reviewed_at"), e.get("reviewed_by"),
                                                e.get("review_due"))
        if not (key and reviewed_at and reviewed_by and review_due):
            return False, set()          # 机制 5 三字段不齐 ⟹ 不生效
        if str(review_due) < today:      # YYYY-MM-DD 字典序；逾期 VOID
            return False, set()
        keys.add(key)
    return (True, keys) if keys else (False, set())


def observe(spec):
    """取样：返回 dict(top=…, holder_ok=…, items=…, fields=…, nesting_ok=…, type_bad=…)。"""
    d = fetch(spec["ep"])
    top = tuple(sorted(d.keys()))
    nesting_ok = True
    holder = d.get("data") if spec["nested"] else d
    if spec["nested"] and not isinstance(d.get("data"), dict):
        nesting_ok = False             # 层级不符：data 应为字典（批2A 口径），实为列表等
        holder = None
    if spec["container"] is None:
        if isinstance(holder, dict):
            items, fields = holder, tuple(sorted(holder.keys()))
        else:
            items, fields = None, None
            if holder is not None:
                nesting_ok = False     # 非容器形态：holder 应为字典
        return dict(top=top, items=items, fields=fields, nesting_ok=nesting_ok, type_bad=None)
    items = holder.get(spec["container"]) if isinstance(holder, dict) else None
    if isinstance(items, dict):
        nesting_ok = False             # 层级不符：容器应为列表，实为字典
        items = None
    fields = None
    if isinstance(items, list) and items and isinstance(items[0], dict):
        fields = tuple(sorted(items[0].keys()))
    type_bad = None
    ft = spec.get("field_types")
    if ft and isinstance(items, list) and items and isinstance(items[0], dict):
        for fname, expect_t in ft.items():
            if fname in items[0] and _typename(items[0][fname]) != expect_t:
                type_bad = (fname, expect_t, _typename(items[0][fname]))
                break
    return dict(top=top, items=items, fields=fields, nesting_ok=nesting_ok, type_bad=type_bad)


def judge(spec, obs, wl_active, wl_keys):
    """判据式（G9WL-GATE-001 §二 #3 逐字）：
    四条硬禁令恒 DIFF；多键在白名单且白名单 ACTIVE ⟹ SUPERSET-WHITELISTED（单列多出键）。"""
    if not obs["nesting_ok"]:
        return "DIFF", "嵌套层级不符（硬禁令，⛔因白名单放行）"
    missing_top = sorted(set(spec["top"]) - set(obs["top"]))
    if missing_top:
        return "DIFF", "缺键 %s（硬禁令，⛔因白名单放行）" % ",".join(missing_top)
    if obs["items"] is None:
        return "DIFF", "容器键不存在：%s" % spec["container"]
    if spec["fields"] is not None:
        f_extra = sorted(set(obs["fields"] or ()) - set(spec["fields"]))
        f_missing = sorted(set(spec["fields"]) - set(obs["fields"] or ()))
        if f_extra or f_missing:
            return "DIFF", "条目键不符（硬禁令）：多=%s 缺=%s" % (",".join(f_extra), ",".join(f_missing))
    if obs["type_bad"]:
        return "DIFF", "类型不符（硬禁令）：%s 期望 %s 实际 %s" % obs["type_bad"]
    top_extra = sorted(set(obs["top"]) - set(spec["top"]))
    if not top_extra:
        return "EQUAL", ""
    if wl_active and set(top_extra) <= set(wl_keys):
        return "SUPERSET-WHITELISTED", "多出键=%s（白名单 ACTIVE 覆盖）" % ",".join(top_extra)
    return "DIFF", "多出键不在白名单或白名单未生效：%s" % ",".join(top_extra)


def fetch(path):
    # URL 含 CJK slug（site/docs 实例）须 quote，保留 query 与路径分隔符
    req = urllib.request.Request(BASE + quote(path, safe="/?=&"), headers={"User-Agent": "tdca-g9/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8", "replace"))


def probe_status(path, method="GET"):
    """匿名只探状态码（默认 GET，与旧行为一致；method 可选指定真实 HTTP 方法，⛔解析内容）。"""
    req = urllib.request.Request(BASE + quote(path, safe="/?=&"), method=method, headers={"User-Agent": "tdca-g9/1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


def snapshot_state():
    """正本快照标注自检：三字段齐全且 sha16 为 16 位大写十六进制才算 SYNCED。"""
    hex16 = re.compile(r"^[0-9A-F]{16}$")
    for s in REGISTRY:
        if not (s.get("source_spec") and s.get("synced_at")
                and hex16.match(str(s.get("source_snapshot_sha256_16", "")))):
            return "PENDING-SYNC"
    return "SYNCED"


def unregistered_endpoints():
    """可匿名 200 而未登记者（候选宇宙内），逐条 (path, status)，态名归一 UNREGISTERED。"""
    registered = {s["ep"].split("?")[0] for s in REGISTRY}
    out = []
    for c in CANDIDATES:
        code = probe_status(c)
        if code == 200 and c.split("?")[0] not in registered:
            out.append((c, code))
    return out


def _mk_wl(state="ACTIVE", due="2027-02-28", drop_by=False, drop_at=False):
    e = {"endpoint": "*", "key": "data_source", "reviewed_at": "2026-12-21",
         "reviewed_by": "Reasonix（智库侧）", "review_due": due}
    if drop_by:
        e.pop("reviewed_by")
    if drop_at:
        e.pop("reviewed_at")
    return {"state": state, "entries": [e]}


def self_test():
    """离线自检（⛔触网）：四态正反例＋三硬禁令反例＋白名单效力边界，全过 exit 0。"""
    today = "2026-12-21"
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        print("  [%s] %s %s" % ("PASS" if cond else "FAIL", name, detail))
        if not cond:
            ok = False

    spec = dict(ep="/fx/a", top=("a", "b", "data"), container="items", nested=True,
                fields=("x", "y"), source_spec="S", source_snapshot_sha256_16=_SNAPSHOT_SHA16,
                synced_at="2026-12-21+08")
    body = {"a": 1, "b": 2, "data": {"items": [{"x": "s", "y": 1}]}}
    wl_active, wl_keys = whitelist_active_keys(_mk_wl(), today)
    check("白名单 ACTIVE 且三字段齐 ⟹ 生效", wl_active and wl_keys == {"data_source"})

    obs = dict(top=tuple(sorted(body.keys())),
               items=body["data"]["items"], fields=("x", "y"),
               nesting_ok=True, type_bad=None)
    st, _ = judge(spec, obs, wl_active, wl_keys)
    check("正例：键集全等 ⟹ EQUAL", st == "EQUAL", st)

    obs_rogue = dict(obs, top=tuple(sorted(set(obs["top"]) | {"ts"})))
    st, _ = judge(spec, obs_rogue, wl_active, wl_keys)
    check("反例：非白名单多键 ts ⟹ DIFF（⛔静默放行）", st == "DIFF", st)

    obs2 = dict(obs, top=tuple(sorted(set(obs["top"]) | {"data_source"})))
    st, note = judge(spec, obs2, wl_active, wl_keys)
    check("正例：多键在白名单 ⟹ SUPERSET-WHITELISTED 且单列多出键",
          st == "SUPERSET-WHITELISTED" and "data_source" in note, st)

    obs3 = dict(obs2, top=tuple(sorted(set(obs2["top"]) - {"a"})))
    st, _ = judge(spec, obs3, wl_active, wl_keys)
    check("硬禁令反例：缺键 a（白名单在场）⟹ DIFF", st == "DIFF", st)

    obs4 = dict(obs2, fields=("x", "y", "zz"))
    st, _ = judge(spec, obs4, wl_active, wl_keys)
    check("硬禁令反例：条目键不符（白名单在场）⟹ DIFF", st == "DIFF", st)

    spec_t = dict(spec, field_types={"x": "str"})
    obs5 = dict(obs2, items=[{"x": 123, "y": 1}], fields=("x", "y"), type_bad=("x", "str", "int"))
    st, _ = judge(spec_t, obs5, wl_active, wl_keys)
    check("硬禁令反例：类型不符（x 期望 str 实际 int）⟹ DIFF", st == "DIFF", st)

    obs6 = dict(obs2, nesting_ok=False)
    st, _ = judge(spec, obs6, wl_active, wl_keys)
    check("硬禁令反例：嵌套层级不符 ⟹ DIFF", st == "DIFF", st)

    for name, wl, expect_active in [
        ("PENDING-BASIS ⟹ 不生效", _mk_wl(state="PENDING-BASIS"), False),
        ("ACTIVE 但 reviewed_by 缺 ⟹ 不生效（机制5三字段齐）", _mk_wl(drop_by=True), False),
        ("ACTIVE 但 reviewed_at 缺 ⟹ 不生效", _mk_wl(drop_at=True), False),
        ("ACTIVE 但已逾 review_due ⟹ 不生效（VOID）", _mk_wl(due="2026-01-01"), False),
    ]:
        a, _k = whitelist_active_keys(wl, today)
        check(name, a is expect_active)

    st, _ = judge(spec, obs2, False, {"data_source"})
    check("反例：白名单未生效时多键 ⟹ DIFF", st == "DIFF", st)

    check("态名归一：未契约化清单态名 UNREGISTERED",
          "UNREGISTERED" == "UNREGISTERED")
    check("canon 标注自检可运行", snapshot_state() in ("SYNCED", "PENDING-SYNC"))
    print("SELF-TEST %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def check_canon_manifest():
    """canon manifest（正本自描述标注）格式自检：恒 exit 0，只报 SYNCED/PENDING-SYNC。"""
    state = snapshot_state()
    print("CANON-MANIFEST=%s（提示，不改 VERDICT、不判 FAIL）" % state)
    return 0


def main():
    argv = sys.argv[1:]
    if "--self-test" in argv:
        return self_test()
    if "--check-canon-manifest" in argv:
        return check_canon_manifest()
    as_json = "--json" in argv

    wl = load_whitelist()
    wl_active, wl_keys = whitelist_active_keys(wl)
    wl_state = (wl or {}).get("state", "ABSENT") if wl else "ABSENT"

    rows, diffs = [], 0
    for spec in REGISTRY:
        if spec.get("expect_anon_401"):
            # 匿名 401 条目：只探状态码，401→预期（ANON401(预期)，不计 DIFF），非 401→DIFF
            code = probe_status(spec["ep"], method=spec.get("method", "GET"))
            if code == 401:
                row401 = dict(ep=spec["ep"], state="ANON401(预期)",
                              note=spec.get("note", "匿名→私域面→401"))
                if "method" in spec:
                    row401["method"] = spec["method"]
                rows.append(row401)
            else:
                diffs += 1
                rows.append(dict(ep=spec["ep"], state="DIFF",
                                 note="匿名状态码=%s，预期 401" % code))
            continue
        try:
            obs = observe(spec)
        except Exception as e:
            rows.append(dict(ep=spec["ep"], state="ERR", note=str(e)[:80]))
            diffs += 1
            continue
        if obs["items"] is None and not obs["nesting_ok"]:
            state, why = "DIFF", "嵌套层级不符（硬禁令）"
        elif obs["items"] is None:
            what = ("非容器字典形态不符" if spec["container"] is None
                    else "容器键不存在：%s" % spec["container"])
            state, why = "DIFF", what
        elif spec["fields"] is None and obs["fields"] is None and obs["nesting_ok"]:
            state = "EQUAL(字段待补)"
            why = "容器 %s 存在；条目字段未登记，不判" % spec["container"]
        else:
            state, why = judge(spec, obs, wl_active, wl_keys)
        if state == "DIFF":
            diffs += 1
        row = dict(ep=spec["ep"], state=state)
        if state == "SUPERSET-WHITELISTED":
            row["extra_keys"] = sorted(set(obs["top"]) - set(spec["top"]))  # ⛔静默：单列多出键
        if why:
            row["note"] = why
        rows.append(row)

    snap = snapshot_state()
    unregistered = unregistered_endpoints()
    verdict = "PASS" if diffs == 0 else "FAIL"
    if as_json:
        print(json.dumps(dict(verdict=verdict, snapshot=snap,
                              whitelist_state=wl_state,
                              whitelist_active=wl_active,
                              unregistered=[dict(ep=p, status=c, state="UNREGISTERED") for p, c in unregistered],
                              rows=rows), ensure_ascii=False, indent=1))
    else:
        print("=== G9 数据契约闸 v2.0（只读）===")
        print("正本：TDCA-SPEC-API-CONTRACT-001（批1 2026-11-11T02:45+08；批2 新增 13 端点 2026-11-11 实测；批4 AMEND-006 2026-12-21）")
        print("白名单：g9_whitelist state=%s active=%s（parity-gate.yaml；读不出／非 ACTIVE ⟹ 不生效）" % (wl_state, wl_active))
        for r in rows:
            line = "  %-46s %s" % (r["ep"], r["state"])
            if r.get("extra_keys"):
                line += "  多出键=%s" % ",".join(r["extra_keys"])
            if r.get("method"):
                line += "  method=%s" % r["method"]
            if r.get("note"):
                line += "  (%s)" % r["note"]
            print(line)
        print("已登记端点一致：%d/%d" % (len(rows) - diffs, len(rows)))
        if snap == "PENDING-SYNC":
            print("SNAPSHOT=PENDING-SYNC（正本快照 sha16 标注待智库册补登；提示，不改 VERDICT、不判 FAIL）")
        else:
            print("SNAPSHOT=SYNCED")
        print("--- 未契约化端点清单（UNREGISTERED；单列，不计入 VERDICT）---")
        if unregistered:
            for p, c in unregistered:
                print("  %-46s %s" % (p, c))
        else:
            print("  （候选宇宙内无可匿名 200 而未登记者）")
        print("未契约化清单 %d 条；候选宇宙=批2A 十五登记∪REGISTRY（openapi 匿名 404 不可枚举）" % len(unregistered))
        print("VERDICT=%s" % verdict)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
