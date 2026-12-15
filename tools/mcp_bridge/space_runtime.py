# FC-ID: DCD-MCP-BRIDGE-001 | TRISPACE3A-001 三空间运行态落地（批 3a：Space 值域入业务 NCA）
"""三空间运行态运行时（TRISPACE3A-001 批 3a，纯新增件）。

令文规格（自足含明文）：
  ① Space 字段入业务 NCA，值域闭集 NS/SBX/PCM（⛔ 另起 N/S/P 简写）。
     判定法 D∈{0,1} × action∈{reject, compute} 正交：
       D=0 & reject  → NS
       D=0 & compute → SBX
       D=1           → PCM（action 恒为 compute）
     (D=1, reject) 为不可能组合：出现即 fail-closed 抛错停报（S-5），
     ⛔ 自行裁量归因。
  ② 落盘断言：沙盒零发射（SBX 调用不得发射业务 NCA）＋
     正空间必发（每次 PCM 调用必有一条业务 NCA，缺即 fail-closed）。
     业务 NCA 与链内 SIMULATED 存证（watermark.stamp，分链
     TDCA-MCP-CHAIN-001）为两层：本件只发射业务层 NCA-BIZ-*，
     ⛔ 改既有链内 stamp 行为。
  ③ 模拟态用量采集接已收官计量层 tools/cypress_pool/meter.py
     （⛔ 另建计量器）。basis ∈ {NA, REAL, SIMULATED}（本层只许
     SIMULATED/NA），settlement.status 一律 'n/a'；输出剥除一切
     金额字段（metered_value/schedule_tax/billing），
     ⛔ 真调付费接口 ⛔ 引单价 ⛔ 钱换算 ⛔ 结算。

值域来源：tools/mcp_bridge/trispace.py 194 期既建 space_id 常量
SPACE_NS/SPACE_SBX/SPACE_PCM（本件直接复用，⛔ 视为两套）。
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Union

from cypress_pool.meter import CypressPoolAdapter  # noqa: E402  # 已收官计量层（采集侧）

from .trispace import SPACE_NS, SPACE_PCM, SPACE_SBX  # noqa: E402  # 194 期值域常量

# basis 闭集（TRISPACE3A-001：本层只许 SIMULATED/NA；REAL 走真实计费链，另令）
BASIS_NA = "NA"
BASIS_SIMULATED = "SIMULATED"
_ALLOWED_BASIS = frozenset({BASIS_NA, BASIS_SIMULATED})

# 判定法 action 闭集
ACTION_REJECT = "reject"
ACTION_COMPUTE = "compute"

_PATH_T = Union[str, Path]


def classify_space(d: int, action: str) -> str:
    """D×action 正交判定 → Space 值域（闭集 NS/SBX/PCM）。

    判定表（TRISPACE3A-001 ①）：
      D=0 & reject  → NS   （未越线且拒绝：零空间不动作）
      D=0 & compute → SBX  （未越线且计算：沙盒态）
      D=1           → PCM  （越线升正空间，action 恒为 compute）
    (D=1, reject) 为不可能组合：fail-closed 抛 ValueError 停报（S-5）。
    """
    if d not in (0, 1):
        raise ValueError(f"[S-5] D 只许 0/1，实收 {d!r}（工况不明，fail-closed 停报）")
    if action not in (ACTION_REJECT, ACTION_COMPUTE):
        raise ValueError(
            f"[S-5] action 只许 reject/compute，实收 {action!r}（fail-closed 停报）")
    if d == 1:
        if action == ACTION_REJECT:
            raise ValueError(
                "[S-5] (D=1, reject) 为不可能组合：越线态只许 compute；"
                "实收 reject（fail-closed 停报，⛔ 自行裁量归因）")
        return SPACE_PCM
    return SPACE_NS if action == ACTION_REJECT else SPACE_SBX


class BusinessNCAEmitter:
    """业务层 NCA 发射器（仅 PCM 可发射；SBX/NS 零发射 fail-closed）。

    与链内 SIMULATED 存证（watermark.stamp，分链 TDCA-MCP-CHAIN-001）
    物理分层：本发射器只写 NCA-BIZ-* 业务件，⛔ 动链内 stamp。
    """

    def __init__(self, evidence_dir: _PATH_T):
        self._dir = Path(evidence_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def emit(self, *, space_id: str, operation: str,
             caller: str = "", detail: dict | None = None) -> Path:
        """发射一条业务 NCA。space_id 非 PCM 一律拒发（零发射）。"""
        if space_id not in (SPACE_NS, SPACE_SBX, SPACE_PCM):
            raise ValueError(f"[S-5] space_id 越值域：{space_id!r}（只许 NS/SBX/PCM，停报）")
        if space_id != SPACE_PCM:
            # 沙盒零发射：fail-closed 拒发且不落盘
            raise ValueError(
                f"[TRISPACE3A-001 ②] 沙盒零发射：space_id={space_id} 不得发射业务 NCA"
                f"（拒发，盘上不落件）")
        ts = datetime.now(timezone.utc)
        stamp = ts.strftime("%Y%m%dT%H%M%S")
        nca = {
            "NCA-ID": f"NCA-BIZ-{stamp}",
            "Operation-Type": operation,
            "Timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "Space": space_id,
            "Caller": caller,
            "Detail": detail or {},
        }
        path = self._dir / f"NCA-BIZ-{stamp}.json"
        path.write_text(json.dumps(nca, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        return path


def collect_usage(reading: dict, *, basis: str = BASIS_SIMULATED,
                  run_id: str = "run-1") -> dict:
    """模拟态用量采集：接已收官计量层 meter.py（采集侧，⛔ 另建计量器）。

    - 调 CypressPoolAdapter(provenance=basis).metering 取件数/通过率读数；
    - 输出剥除 metered_value/schedule_tax 等一切金额字段（⛔ 钱换算）；
    - settlement.status 一律 'n/a'（⛔ 结算）；
    - basis 只许 SIMULATED/NA（本令口径），越集 fail-closed。
    """
    if basis not in _ALLOWED_BASIS:
        raise ValueError(
            f"[S-5] basis 越值域：{basis!r}（本层只许 NA/SIMULATED，停报）")
    adapter = CypressPoolAdapter(provenance=basis)
    run = dict(reading)
    run.setdefault("run_id", run_id)
    meter = adapter.metering(run)
    return {
        "run_id": meter.run_id,
        "total_tests": meter.total_tests,
        "passed_tests": meter.passed_tests,
        "failed_tests": meter.failed_tests,
        "pass_rate": round(meter.pass_rate, 4),
        "basis": basis,
        "settlement": {"status": "n/a"},
    }
