// =============================================================================
// TDCA 制度水印
// FC-ID: TDCA-FC-FRONTEND-001 | 目标函数: DEPLOY-002 步7 状态面徽标（StateFaceBadge）
// 约束矩阵: DEPLOY-002 §步7——只接两登记页之状态列；读 GET /api/v1/state/asset 取单；
//           state 显归一值；NA 显「无数据」（⛔显「正常」）；space=sandbox 条带「沙盒」标
// 制度锚点: ID92（模拟态标注）/ AMEND-1 §二（space 四优先级，端点为对外口径）
// 边界: ⛔ 不改 gateway 契约（端点响应无 NCA 水印封套，本件走匿名只读裸 fetch，
//       不走 api() 客户端——水印门槛会拒染；⛔ 不为此改端点）；
//       ⛔ 不轮询（ mount 取一次，静默降级「无数据」）；端点 fail-closed 一律显「无数据」
// =============================================================================
import { useEffect, useState } from 'react'
import { BASE } from '@/lib/client'

interface StateFace {
  state: string
  space: string
}

export function StateFaceBadge({ assetId }: { assetId: string }) {
  const [face, setFace] = useState<StateFace | null>(null)
  const [loaded, setLoaded] = useState(false)

  useEffect(() => {
    let alive = true
    setLoaded(false)
    fetch(`${BASE}/api/v1/state/asset?asset_id=${encodeURIComponent(assetId)}`, {
      headers: { Accept: 'application/json' },
      // 状态面为匿名只读公共端点；不带会话令牌，避免登录墙后读数误导公开列
    })
      .then((r) => {
        if (r.status === 404) return null
        if (!r.ok) return null // fail-closed / 503：静默降级「无数据」
        return r.json() as Promise<StateFace>
      })
      .then((d) => {
        if (!alive) return
        setFace(d && typeof d.state === 'string' ? d : null)
        setLoaded(true)
      })
      .catch(() => {
        if (!alive) return
        setFace(null)
        setLoaded(true)
      })
    return () => {
      alive = false
    }
  }, [assetId])

  if (!loaded) return <span className="text-[10px] text-gray-300">…</span>
  // NA 或取不到一律「无数据」——⛔显「正常」
  if (!face || face.state === 'NA') {
    return <span className="rounded bg-gray-100 px-1.5 py-0.5 text-[10px] text-gray-400">无数据</span>
  }
  return (
    <span className="inline-flex items-center gap-1 whitespace-nowrap">
      <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[10px] text-blue-700">{face.state}</span>
      {face.space === 'sandbox' && (
        <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] text-amber-700">沙盒</span>
      )}
    </span>
  )
}
