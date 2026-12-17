// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 + OLDANNOUNCE-CLEAN-001 | 目标函数: 公告对外呈现净面映射单测
// 约束矩阵: TDCA-HANDOFF-EXEC-L1SI257-OLDANNOUNCE-CLEAN-001（只清对外呈现·存储原文不回改）
// 语义: 仅「公告 ID 精确命中 且 body 含原串」时替换首处；他公告／缺串一律原样返回（fail-soft）
// =============================================================================
import { describe, expect, it } from 'vitest'
import { annPresentationCleanBody } from '@/lib/ann_presentation_clean.mjs'

const ORIG = '一、本站现已开放的匿名查询与自行复算，范围为站侧存证链（存证编号形如 NCA-… 的序列）：任何人可凭编号查询。'

describe('annPresentationCleanBody（OLDANNOUNCE-CLEAN-001 净面映射）', () => {
  it('目标公告命中：原串替换为定稿净面串', () => {
    const out = annPresentationCleanBody('AN-73badc5c05', ORIG)
    expect(out).toContain('存证编号之序列')
    expect(out).not.toContain('存证编号形如 NCA-… 的序列')
  })

  it('净面后条文义不变：仅该举例词变动', () => {
    const out = annPresentationCleanBody('AN-73badc5c05', ORIG)
    expect(out).toBe(ORIG.replace('（存证编号形如 NCA-… 的序列）', '存证编号之序列'))
  })

  it('他公告 ID：原样返回（S-3 不牵动）', () => {
    const other = '存证编号形如 NCA-… 的序列'
    expect(annPresentationCleanBody('AN-0fb43c2adb', other)).toBe(other)
  })

  it('目标公告但原文已不含原串：fail-soft 原样返回（⛔ 自创内容）', () => {
    const body = '正文已调整，无该举例词。'
    expect(annPresentationCleanBody('AN-73badc5c05', body)).toBe(body)
  })

  it('body 非字符串：原样返回', () => {
    expect(annPresentationCleanBody('AN-73badc5c05', undefined)).toBe(undefined)
  })
})
