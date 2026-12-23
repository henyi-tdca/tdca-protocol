// OLDANNOUNCE-CLEAN-001（L1SI257，2026-12-17，创始人本框明示）：旧公告对外呈现净面映射。
// 语义钉死：呈现层覆盖——存储原文与机读 API（/api/v1/announcements/list）一律不回改（追加制）；
// 仅 HTML 呈现（运行时 React 渲染＋构建期预渲染烘焙）按本映射净面。
// 键 = 公告 announcement_id（精确）；值 = [原串, 净面串]（定稿唯一串·⛔ 自拟·⛔ 扩面他公告——另令）。
// 匹配语义：仅当公告 ID 精确命中且 body 含原串时替换首处；否则原样返回
// （fail-soft：存储若已异，呈现不得自创内容——停手语义由回报侧登记，不在渲染层臆造）。
const ANN_PRESENTATION_CLEAN = Object.freeze({
  'AN-73badc5c05': ['存证编号形如 NCA-… 的序列', '存证编号之序列'],
  'AN-8536570ad9': ['版本以件内 records_digest_sha256 指纹为准。', '版本以件内 records_digest_sha256 指纹为准。本页为导出时点之快照，时点见 meta.generated_at。'],
})

export function annPresentationCleanBody(announcementId, body) {
  const pair = ANN_PRESENTATION_CLEAN[announcementId]
  if (!pair || typeof body !== 'string' || !body.includes(pair[0])) return body
  return body.replace(pair[0], pair[1])
}
