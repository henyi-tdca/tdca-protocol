# =============================================================================
# TDCA 制度水印
# FC-ID: KIMI-WEB-DB-TASK-001-M1 | 目标函数: M1 数据库层——10 表 ORM 模型（严格按 KIMI-WEB-DB-M1-DESIGN-001 DDL）
# 约束矩阵: 任务书 §二 M1 验收①（表结构覆盖 agents/MOU/NCA/税收/沙盒状态）；金额整分；时间 ISO-8601 UTC 文本
# 制度锚点: ID92（每表 data_provenance CHECK 约束）/ ID71（治理事件人类签批人字段）/ 宪法第 4 条 C01（存证链可观测）
# 先验分布: 前端 15 页面接口定义 + gateway api_v1.py 21 端点（字段溯源见设计包 §一）
# 配置权边界: L2 数据层；不触碰 FROZEN 前端；不改 gateway 既有端点
# 预期分配: 10 个 ORM 模型类，与 0001 迁移一一对应
# 审计轨迹: NCA-KIMIWEB-003/004
# =============================================================================
"""M1 ORM 模型：10 表。字段命名与设计包 DDL 严格一致。"""
from sqlalchemy import (REAL, Boolean, CheckConstraint, ForeignKey, Index, Integer,
                        Text, Computed, PrimaryKeyConstraint, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column

from . import Base

# ID92：合法取值闭集，非法值插入即被 CHECK 拒绝（fail-closed）
_PROVENANCE_CHECK = "data_provenance IN ('simulated','real','mixed')"


class Agent(Base):
    """1. 智能体注册表（/agents 面板 + /notifier MRCR 角色）。"""

    __tablename__ = "agents"
    agent_id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    endpoint: Mapped[str | None] = mapped_column(Text)
    capability: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    tdid: Mapped[str | None] = mapped_column(Text)
    five_role: Mapped[str | None] = mapped_column(Text)
    scene: Mapped[str | None] = mapped_column(Text)
    attestation_state: Mapped[str] = mapped_column(Text, nullable=False, default="valid")
    audit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # M5：归属字段——人类用户 ↔ 智能体唯一纽带（/me 个人后台聚合锚点；NULL=未认领存量）
    owner_username: Mapped[str | None] = mapped_column(ForeignKey("users.username"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("five_role IN ('H','M','L','mu','G')", name="ck_agents_five_role"),
        CheckConstraint("attestation_state IN ('valid','expiring','invalid')", name="ck_agents_attest"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_agents_prov"),
    )


class MouRecord(Base):
    """2. MOU 效用计量（/tax；MOU = tax_in + tax_out，ID79；金额单位：分）。"""

    __tablename__ = "mou_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.agent_id"), nullable=False)
    period: Mapped[str] = mapped_column(Text, nullable=False)
    mou_inbound: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mou_outbound: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mou_total: Mapped[int] = mapped_column(
        Integer, Computed("mou_inbound + mou_outbound"), nullable=False
    )
    mou_irreducible: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    note: Mapped[str | None] = mapped_column(Text)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint(_PROVENANCE_CHECK, name="ck_mou_prov"),
        Index("uq_mou_agent_period", "agent_id", "period", unique=True),
    )


class NcaChain(Base):
    """3. NCA 存证链（/audit + /nca/chain；链式性 = 断链即无效）。"""

    __tablename__ = "nca_chain"
    nca_id: Mapped[str] = mapped_column(Text, primary_key=True)
    prev_nca: Mapped[str | None] = mapped_column(Text)  # 首条 = GENESIS
    action: Mapped[str] = mapped_column(Text, nullable=False)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(Text)
    sha256_8: Mapped[str | None] = mapped_column(Text)
    handshake_id: Mapped[str | None] = mapped_column(Text)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    # L1SI154-020/023 五列（存证自查 M1″ 判据基础）——现库已具此五列（服务器面 2026-10-19
    # 增强并回填 179 行，rc_hash 口径与本仓一致）；此处为 ORM 对齐，⛔ 不改表结构、⛔ 无新迁移。
    rec_hash: Mapped[str | None] = mapped_column(Text)        # 记录级哈希（写时锚定，M1″ 判据 2）
    prev_hash: Mapped[str | None] = mapped_column(Text)       # 前件 rec_hash；断链者固定串 MISSING
    anchor_ok: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 入当日锚 leaf 集
    detached: Mapped[int] = mapped_column(Integer, default=0, nullable=False)   # 1=无法回溯至创世
    detach_reason: Mapped[str | None] = mapped_column(Text)   # missing_predecessor ／ 空
    # SMALL2-001 块 B（迁移 0024_site_me_nca_attestation3，RENUM-001 自 0018 换号）——举证六项之三有源；
    # 均 nullable，无源保持 null（页面标「本期无」，⛔ 造值）；compare_result 值域封闭三值。
    subject_ref: Mapped[str | None] = mapped_column(Text)     # 主体脱敏形（sha256(actor)[:12]，⛔ 返全值）
    authz_ref: Mapped[str | None] = mapped_column(Text)       # 授权件编号（⛔ 返授权正文）
    compare_result: Mapped[str | None] = mapped_column(Text)  # match／mismatch／not_compared 三值封闭
    __table_args__ = (
        CheckConstraint(_PROVENANCE_CHECK, name="ck_nca_prov"),
        CheckConstraint("compare_result IN ('match','mismatch','not_compared')",
                        name="ck_nca_chain_compare_result"),
        Index("idx_nca_prev", "prev_nca"),
    )


class TaxEvent(Base):
    """4. 税收事件/公共账本（/audit ledger + /tax history + shapley 分配；金额单位：分）。"""

    __tablename__ = "tax_events"
    event_id: Mapped[str] = mapped_column(Text, primary_key=True)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    agent_id: Mapped[str | None] = mapped_column(ForeignKey("agents.agent_id"))
    call_id: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    tax_rate_bp: Mapped[int | None] = mapped_column(Integer)  # 基点：2%=200 / 7.5%=750 / 0.75%=75
    shapley_phi: Mapped[int | None] = mapped_column(Integer)
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint(_PROVENANCE_CHECK, name="ck_tax_prov"),
        Index("idx_tax_agent", "agent_id"),
    )


class SandboxState(Base):
    """5a. 沙盒 SEA 要件状态（/sandbox；GREEN/AMBER/RED 闭集）。"""

    __tablename__ = "sandbox_states"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    requirement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    checked_at: Mapped[str] = mapped_column(Text, nullable=False)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    __table_args__ = (
        CheckConstraint("status IN ('GREEN','AMBER','RED')", name="ck_sea_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_sea_prov"),
    )


class SandboxApplication(Base):
    """5b. 沙盒申请记录（POST /sandbox/apply 落库）。"""

    __tablename__ = "sandbox_applications"
    apply_id: Mapped[str] = mapped_column(Text, primary_key=True)
    applicant: Mapped[str] = mapped_column(Text, nullable=False)
    sea_snapshot: Mapped[str] = mapped_column(Text, nullable=False)  # JSON
    result: Mapped[str | None] = mapped_column(Text)
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("result IN ('admitted','denied','pending')", name="ck_apply_result"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_apply_prov"),
    )


class SystemMetric(Base):
    """6. 系统指标快照（/home overview 时序；金额单位：分）。"""

    __tablename__ = "system_metrics"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    total_deliveries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_tax_settled: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_latency_ms: Mapped[float] = mapped_column(REAL, nullable=False, default=0)
    total_fused: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_fail_closed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dispatch_tax_bp: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    royalty_bp: Mapped[int] = mapped_column(Integer, nullable=False, default=750)
    transaction_fee_bp: Mapped[int] = mapped_column(Integer, nullable=False, default=75)
    theta: Mapped[float | None] = mapped_column(REAL)
    phi: Mapped[float | None] = mapped_column(REAL)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (CheckConstraint(_PROVENANCE_CHECK, name="ck_metrics_prov"),)


class AttestationRequest(Base):
    """7. 确权请求（/attestation queue/history/meta/dynamic）。"""

    __tablename__ = "attestation_requests"
    request_id: Mapped[str] = mapped_column(Text, primary_key=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.agent_id"), nullable=False)
    request_type: Mapped[str] = mapped_column(Text, nullable=False)  # meta/dynamic
    urgency: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    decided_by: Mapped[str | None] = mapped_column(Text)  # HUF 签批人（M3 接鉴权）
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('pending','approved','rejected')", name="ck_att_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_att_prov"),
    )


class AssetOrder(Base):
    """8. 五阶资产池（/market，只读优先）。"""

    __tablename__ = "asset_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    asset_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    __table_args__ = (
        CheckConstraint("order_no BETWEEN 1 AND 5", name="ck_order_no"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_asset_prov"),
    )


class TermsRegistry(Base):
    """9. 术语注册表（/academy，只读种子；真实口径 → provenance=real）。"""

    __tablename__ = "terms_registry"
    term_id: Mapped[str] = mapped_column(Text, primary_key=True)  # T-001~
    term: Mapped[str] = mapped_column(Text, nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    registry_version: Mapped[str] = mapped_column(Text, nullable=False, default="V2.1")
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    __table_args__ = (CheckConstraint(_PROVENANCE_CHECK, name="ck_terms_prov"),)


class GovernanceEvent(Base):
    """10. 治理事件（/governance huf-sign/emergency-fuse；M3 鉴权复用）。"""

    __tablename__ = "governance_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    op: Mapped[str] = mapped_column(Text, nullable=False)  # huf_sign/emergency_fuse
    operator: Mapped[str] = mapped_column(Text, nullable=False)  # 人类签批人标识（ID71）
    payload: Mapped[str | None] = mapped_column(Text)  # JSON
    fuse_state: Mapped[str | None] = mapped_column(Text)
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("fuse_state IN ('CLOSED','SUSPENDED','BLOCKED')", name="ck_fuse_state"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_gov_prov"),
    )


class User(Base):
    """11. 用户表（M3 鉴权 F-2；密码 PBKDF2 哈希+盐，绝不明文/不可逆）。"""

    __tablename__ = "users"
    username: Mapped[str] = mapped_column(Text, primary_key=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    salt: Mapped[str] = mapped_column(Text, nullable=False)
    iterations: Mapped[int] = mapped_column(Integer, nullable=False, default=120000)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="viewer")
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("role IN ('founder','operator','viewer')", name="ck_users_role"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_users_prov"),
    )


class AuthSession(Base):
    """12. 会话表（M3；token 只存 sha256 哈希；单会话制，登录即吊销旧会话）。"""
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    username: Mapped[str] = mapped_column(ForeignKey("users.username"), nullable=False)
    expires_at: Mapped[str] = mapped_column(Text, nullable=False)
    revoked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint(_PROVENANCE_CHECK, name="ck_sessions_prov"),
    )


class UserIdentity(Base):
    """13. 用户身份扩展表（GSEQ-0700：identity_type/agent_card/owner_auth 持久化，
    注册端点不再静默丢弃；非原生性链上可机验）。"""

    __tablename__ = "user_identities"
    username: Mapped[str] = mapped_column(ForeignKey("users.username"), primary_key=True)
    identity_type: Mapped[str] = mapped_column(Text, nullable=False, default="native")  # native|external
    agent_card_json: Mapped[str | None] = mapped_column(Text)   # external 必填（JSON 序列化）
    owner_auth: Mapped[str | None] = mapped_column(Text)        # external 必填（授权引用编号）
    nca_ref: Mapped[str | None] = mapped_column(Text)           # 缔约/补录存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("identity_type IN ('native','external')", name="ck_user_identities_type"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_user_identities_prov"),
    )


class WorkflowDef(Base):
    """14. 工作流定义（P1 WorkBuddy 上站：POST /api/v1/workbuddy/workflow/create 落库；DSL JSON 全量）。"""

    __tablename__ = "workflow_defs"
    workflow_id: Mapped[str] = mapped_column(Text, primary_key=True)
    owner_username: Mapped[str | None] = mapped_column(ForeignKey("users.username"))
    dsl_json: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="PENDING_HUMAN_GATE")
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (CheckConstraint(_PROVENANCE_CHECK, name="ck_wfdef_prov"),)


class WorkflowRun(Base):
    """15. 工作流执行记录（execute 落库：状态/步骤/NCA 全链可追溯；端到端 <10s 硬指标留痕）。"""

    __tablename__ = "workflow_runs"
    execution_id: Mapped[str] = mapped_column(Text, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflow_defs.workflow_id"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="RUNNING")
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    nsfl_status: Mapped[str] = mapped_column(Text, nullable=False, default="CLEAR")
    nca_refs_json: Mapped[str | None] = mapped_column(Text)
    results_json: Mapped[str | None] = mapped_column(Text)
    elapsed_ms: Mapped[float | None] = mapped_column(REAL)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        CheckConstraint("status IN ('RUNNING','COMPLETED','BLOCKED','FAILED')", name="ck_wfrun_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_wfrun_prov"),
    )


class SignatureRequest(Base):
    """16. 人类签名请求（signature/request→confirm 全链留痕；硬件签名模拟校验 ≥8 字符，自动化签名熔断）。"""

    __tablename__ = "signature_requests"
    request_id: Mapped[str] = mapped_column(Text, primary_key=True)
    workflow_id: Mapped[str | None] = mapped_column(Text)
    gate_id: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    applicant: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    tx_hash: Mapped[str | None] = mapped_column(Text)
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    signed_at: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        CheckConstraint("status IN ('pending','signed')", name="ck_sig_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_sig_prov"),
    )


class AuthGrant(Base):
    """17. 授权件登记（P2 准入闸门：配置类调用须授权件机验——四要件逐条核验，
    智能体不得代签代持；parent_grant_id 承载多层转授链）。"""

    __tablename__ = "auth_grants"
    grant_id: Mapped[str] = mapped_column(Text, primary_key=True)  # AG-xxx
    subject_agent: Mapped[str] = mapped_column(Text, nullable=False)
    scene_constraint: Mapped[str] = mapped_column(Text, nullable=False)  # 要件①场景约束
    asset_order: Mapped[int] = mapped_column(Integer, nullable=False)    # 要件②五阶资产形态 1~5
    full_composition: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 要件③全构成已授权
    legal_signer: Mapped[str] = mapped_column(Text, nullable=False)      # 要件④法律主体签名
    signature: Mapped[str] = mapped_column(Text, nullable=False)         # 模拟硬件签 ≥8 字符
    parent_grant_id: Mapped[str | None] = mapped_column(Text)            # 转授链上级（首授=NULL）
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("asset_order BETWEEN 1 AND 5", name="ck_grant_order"),
        CheckConstraint("full_composition IN (0,1)", name="ck_grant_full"),
        CheckConstraint("status IN ('active','revoked')", name="ck_grant_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_grant_prov"),
        Index("idx_grant_subject", "subject_agent"),
    )


class LineageEntry(Base):
    """18. 谱系账本（P2：授权谱系——授权件＋多层转授链全量留痕，只增不改）。"""

    __tablename__ = "lineage_entries"
    entry_id: Mapped[str] = mapped_column(Text, primary_key=True)  # LE-xxx
    agent_id: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)  # grant/subgrant/revoke
    grant_id: Mapped[str | None] = mapped_column(Text)
    parent_grant_id: Mapped[str | None] = mapped_column(Text)  # 链上级（谱系追溯）
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    ts: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("kind IN ('grant','subgrant','revoke')", name="ck_lineage_kind"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_lineage_prov"),
        Index("idx_lineage_agent", "agent_id"),
    )


class FormalConclusion(Base):
    """19. 形式化与实验线结论入站（P3：只做结论面——不转公式、不引数值、不带内部编号；
    数据性质显式标注；入站 ≠ 入主仓 ≠ 对外）。"""

    __tablename__ = "formal_conclusions"
    conclusion_id: Mapped[str] = mapped_column(Text, primary_key=True)  # FC-xxx
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)       # 结论面（纯文字）
    data_nature: Mapped[str] = mapped_column(Text, nullable=False)      # formal-proved/simulated/assessed
    scope_note: Mapped[str | None] = mapped_column(Text)                # 适用边界（条件形态须载明；内部版保留不动）
    scope_summary: Mapped[str | None] = mapped_column(Text)             # 对外版适用范围（纯中文；⛔内部假设标号/件名编号；CLAIMFIX-001）
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("data_nature IN ('formal-proved','simulated','assessed')",
                        name="ck_fc_nature"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_fc_prov"),
    )


class ToolItem(Base):
    """20. 工具货架（P4：站内工具/模板目录——编译器、适配器等；requires_grant 标记配置类）。"""

    __tablename__ = "tool_items"
    tool_id: Mapped[str] = mapped_column(Text, primary_key=True)  # TL-xxx
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)   # compiler/adapter/template/other
    description: Mapped[str | None] = mapped_column(Text)
    version: Mapped[str | None] = mapped_column(Text)
    requires_grant: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="available")
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("category IN ('compiler','adapter','template','other')",
                        name="ck_tool_cat"),
        CheckConstraint("requires_grant IN (0,1)", name="ck_tool_grant"),
        CheckConstraint("status IN ('available','offline')", name="ck_tool_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_tool_prov"),
    )


class CiRun(Base):
    """21. CI 手动触发机验记录（P5：手动入口先行——lake build＋core-go 测试＋网关回归；
    绿灯徽章供 P3 页面展示；自动门禁待官方 CI 白名单，期一后半再补）。"""

    __tablename__ = "ci_runs"
    run_id: Mapped[str] = mapped_column(Text, primary_key=True)  # CI-xxx
    suite: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)    # PASS/FAIL/ERROR
    exit_code: Mapped[int | None] = mapped_column(Integer)
    detail: Mapped[str | None] = mapped_column(Text)             # 输出尾部留痕
    operator: Mapped[str | None] = mapped_column(Text)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        CheckConstraint("status IN ('PASS','FAIL','ERROR')", name="ck_ci_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_ci_prov"),
        Index("idx_ci_suite", "suite"),
    )


class CopyrightEvent(Base):
    """22. 权属登记事件（P6：登记／变更／注销——跑在版权链模拟锚（NCA 链）上；
    ⛔ 转让／许可不在一期（归 8b）；全程 SIMULATED）。"""

    __tablename__ = "copyright_events"
    event_id: Mapped[str] = mapped_column(Text, primary_key=True)  # CE-xxx
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    work_title: Mapped[str] = mapped_column(Text, nullable=False)
    owner_ref: Mapped[str] = mapped_column(Text, nullable=False)
    source_lineage: Mapped[str | None] = mapped_column(Text)   # 生成来源谱系（登记必填）
    note: Mapped[str | None] = mapped_column(Text)
    template_ref: Mapped[str | None] = mapped_column(Text)     # CRIGHT-EVENT-001~003
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("event_type IN ('register','amend','cancel')", name="ck_ce_type"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_ce_prov"),
        Index("idx_ce_type", "event_type"),
    )


class OwnershipRecord(Base):
    """24. 权属登记记录（P8a 一期段：登记／变更／注销／查询——权属侧；
    登记二分之本面只做「归谁」，授权侧归 8b；入口＝凡具表达形式者皆可登记；
    须载生成来源谱系；场景非必须；法域四支仅为索引分支，⛔ 不代作法律判定）。"""

    __tablename__ = "ownership_records"
    record_id: Mapped[str] = mapped_column(Text, primary_key=True)  # OR-xxx
    work_title: Mapped[str] = mapped_column(Text, nullable=False)   # 登记对象（表达形式）
    owner_ref: Mapped[str] = mapped_column(Text, nullable=False)    # 权利人引用
    expression_form: Mapped[str | None] = mapped_column(Text)       # 表达形式描述（可空）
    jurisdiction_branch: Mapped[str] = mapped_column(
        Text, nullable=False, default="unspecified")                # copyright/patent/data/trademark/unspecified
    source_lineage: Mapped[str] = mapped_column(Text, nullable=False)  # 生成来源谱系（登记必填）
    scene: Mapped[str | None] = mapped_column(Text)                 # 场景（⛔ 非必须；无场景不得拒登记）
    status: Mapped[str] = mapped_column(Text, nullable=False, default="registered")
    note: Mapped[str | None] = mapped_column(Text)
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    # MINPATH-001（2026-12-12，L1SI250）：登记三态——TDCA-STD-L1SI250-REGINTERNAL-001
    # （三态每态必带 as_of＋evidence；RG-1 值域封闭；RG-2 REG-INTERNAL 必 third_party_effect=false；
    #  RG-3 REG-NATIONAL 必携 certificate_no；效力边界：内部登记记录不回改，国家登记后另追加）
    registration_state: Mapped[str] = mapped_column(
        Text, nullable=False, default="REG-INTERNAL")
    third_party_effect: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False)
    as_of: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    certificate_no: Mapped[str | None] = mapped_column(Text)
    # RIGHTHOLDER-002（2026-12-13，L1SI251·甲案只录不公开）：权利人全称补记位。
    # 取值域封闭两在册全称（见 ownership_ops._HOLDERS_ALLOWLIST）；⛔ 简写 ⛔ 自然人姓名。
    # 匿名面返回口径：RIGHTHOLDER-002「⛔ 匿名面返回」已被 OWNERNAME-001（L1SI257，
    # 2026-12-17，V1.1·创始人明示对外可查）**更正**——/api/v1/ownership/catalog
    # 每行须带 rights_holder_full（仍受四条不公开负空间 fail-closed）；明细面 /query 同。
    # 只准「空→有」或「旧→新且旧值入 NCA 链」（holder-backfill 通道）。
    rights_holder_full: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("jurisdiction_branch IN ('copyright','patent','data',"
                        "'trademark','unspecified')", name="ck_own_branch"),
        CheckConstraint("status IN ('registered','amended','cancelled')",
                        name="ck_own_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_own_prov"),
        CheckConstraint("registration_state IN ('REG-NATIONAL','REG-INTERNAL',"
                        "'REG-NONE')", name="ck_own_regstate"),
        Index("idx_own_owner", "owner_ref"),
    )


class MarketSimRun(Base):
    """25. 配置权市场沙盒最小链运行记录（P9：发布→准入审查→撮合→结算，
    全程 SIMULATED 硬标注；准入审查复用 P2 授权件机验结果，⛔ 不重做）。"""

    __tablename__ = "market_sim_runs"
    run_id: Mapped[str] = mapped_column(Text, primary_key=True)  # MS-xxx
    offer_json: Mapped[str] = mapped_column(Text, nullable=False)   # 发布要约（JSON）
    steps_json: Mapped[str] = mapped_column(Text, nullable=False)   # 逐步留痕（含 NCA refs）
    result: Mapped[str] = mapped_column(Text, nullable=False)       # settled / denied
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("result IN ('settled','denied')", name="ck_msim_result"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_msim_prov"),
    )


class OpsTicket(Base):
    """23. 运维工单（P7：反馈→红线分类→提案→沙盒→上线；触碰红线升 ESCALATED_DCD；
    上线 NCA 存证＋reconcile 对账可回滚）。"""

    __tablename__ = "ops_tickets"
    ticket_id: Mapped[str] = mapped_column(Text, primary_key=True)  # OPS-xxx
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="INTAKE")
    redline_hit: Mapped[str | None] = mapped_column(Text)   # 命中的红线名目（升 DCD 依据）
    classifier_note: Mapped[str | None] = mapped_column(Text)
    proposal: Mapped[str | None] = mapped_column(Text)
    nca_ref: Mapped[str | None] = mapped_column(ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('INTAKE','CLASSIFIED','PROPOSED','SANDBOXED',"
                        "'RELEASED','ESCALATED_DCD')", name="ck_ops_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_ops_prov"),
        Index("idx_ops_status", "status"),
    )


class Announcement(Base):
    """26. 公告栏（对外公告区：标题／日期／正文；初始空栏——⛔ 不预置内容；
    发布须 operator／founder 且内容须经创始人明示；发布落 NCA 存证链）。"""

    __tablename__ = "announcements"
    announcement_id: Mapped[str] = mapped_column(Text, primary_key=True)  # AN-xxx
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)               # 正文（纯文字）
    category: Mapped[str] = mapped_column(Text, nullable=False, default="通知")  # LIB-DOCS-SCOPE-001 E：闭集四值（通知/信息公开/动态周报/资讯）
    published_by: Mapped[str | None] = mapped_column(Text)                # 发布账号（内部面）
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    published_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint(_PROVENANCE_CHECK, name="ck_ann_prov"),
        CheckConstraint("category IN ('通知','信息公开','动态周报','资讯')", name="ck_ann_category"),
    )


class AuthorizationRecord(Base):
    """26. 授权登记记录（P8b 一期段：登记／变更／注销／查询／操作——授权侧；
    登记二分之本面只做「谁能怎么用」；四要件（场景约束／五阶资产形态／全构成已授权／
    法律主体签名）缺一即拒；授权件模板八字段以 template_fields 透传存证；
    签名＝电子签名与授权码皆须本人，智能体不代持、不代填；公开面仅四字段）。"""

    __tablename__ = "authorization_records"
    record_id: Mapped[str] = mapped_column(Text, primary_key=True)  # AR-xxx
    asset_ref: Mapped[str] = mapped_column(Text, nullable=False)    # 授权对象引用
    grantee_ref: Mapped[str] = mapped_column(Text, nullable=False)  # 被授权方引用
    scene: Mapped[str] = mapped_column(Text, nullable=False)        # 场景（四要件①载体）
    req_scene: Mapped[bool] = mapped_column(nullable=False, default=False)          # ① 场景约束
    req_five_forms: Mapped[bool] = mapped_column(nullable=False, default=False)     # ② 五阶资产形态
    req_full_grant: Mapped[bool] = mapped_column(nullable=False, default=False)     # ③ 全构成已授权
    req_legal_signature: Mapped[bool] = mapped_column(nullable=False, default=False)  # ④ 法律主体签名
    scope_note: Mapped[str | None] = mapped_column(Text)            # 权限范围说明（⛔ 不代定取值）
    term_note: Mapped[str | None] = mapped_column(Text)             # 期限说明（⛔ 不代定取值）
    special_terms: Mapped[str | None] = mapped_column(Text)         # D-2 特别条款约定文本（以智能合约约定）
    special_terms_sha256: Mapped[str | None] = mapped_column(Text)  # D-2 约定文本 sha256（机验锚）
    template_fields: Mapped[str] = mapped_column(Text, nullable=False, default="{}")  # 模板八字段 JSON
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    note: Mapped[str | None] = mapped_column(Text)
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('pre-accepted','active','amended','cancelled')",
                        name="ck_authz_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_authz_prov"),
        Index("idx_authz_grantee", "grantee_ref"),
    )


class MarketListing(Base):
    """29. 配置权市场挂出件（管理面 A-1/A-3/A-4：挂出／状态变更／下架；
    先有成件闸门（权属成件＋授权成件＋四要件齐；例外仅沙盒演练显式标记）；
    初始条件必公开；下架不溯及已生成授权件；操作限权属登记人本人）。"""

    __tablename__ = "market_listings"
    listing_id: Mapped[str] = mapped_column(Text, primary_key=True)  # ML-xxx
    owner_ref: Mapped[str] = mapped_column(Text, nullable=False)     # 权属登记人本人
    ownership_record_id: Mapped[str] = mapped_column(Text, nullable=False)   # 权属成件
    authorization_record_id: Mapped[str] = mapped_column(Text, nullable=False, default="")  # 授权成件（沙盒例外空）
    asset_summary: Mapped[str] = mapped_column(Text, nullable=False)
    scene: Mapped[str] = mapped_column(Text, nullable=False)
    scope_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    term_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    initial_conditions: Mapped[str] = mapped_column(Text, nullable=False)  # 初始条件（必公开）
    sandbox_flag: Mapped[int] = mapped_column(nullable=False, default=0)   # 沙盒例外显式标记
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    published_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','paused','delisted')", name="ck_ml_status"),
        CheckConstraint("sandbox_flag IN (0,1)", name="ck_ml_sandbox"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_ml_prov"),
        Index("idx_ml_owner", "owner_ref"),
        Index("idx_ml_status", "status"),
    )


class MarketListingEvent(Base):
    """30. 挂出件事件留痕（双留痕：事件表＋NCA；publish／pause／resume／delist
    各记原态与新态；操作人限权属登记人本人）。"""

    __tablename__ = "market_listing_events"
    event_id: Mapped[str] = mapped_column(Text, primary_key=True)    # MLE-xxx
    listing_id: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)        # publish/pause/resume/delist
    from_status: Mapped[str] = mapped_column(Text, nullable=False, default="")
    to_status: Mapped[str] = mapped_column(Text, nullable=False)
    operator: Mapped[str] = mapped_column(Text, nullable=False)
    nca_ref: Mapped[str | None] = mapped_column(Text, ForeignKey("nca_chain.nca_id"))
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("action IN ('publish','pause','resume','delist')", name="ck_mle_action"),
        CheckConstraint("to_status IN ('active','paused','delisted')", name="ck_mle_to"),
        Index("idx_mle_listing", "listing_id"),
    )


class UserAnchor(Base):
    """31. 用户身份锚表（L1SI145-ANCHOR-B2-001：注册选锚落存证＋人工受理核验）。

    明文最小化硬约束：只落 anchor_kind 枚举引用与 *_present 布尔＋evidence_ref 引用，
    ⛔ 绝不落真实姓名/手机号明文取值；选锚不产生权限、不发身份类令牌。
    未选锚者注册时照常建一行（anchor_kind NULL＝未选如实，tier 记名级·态待补）。
    """

    __tablename__ = "user_anchors"
    username: Mapped[str] = mapped_column(ForeignKey("users.username"), primary_key=True)
    anchor_kind: Mapped[str | None] = mapped_column(Text)          # notifier|realname-phone；NULL=未选
    anchor_tier: Mapped[str] = mapped_column(Text, nullable=False, default="记名级")
    tier_state: Mapped[str] = mapped_column(Text, nullable=False, default="待补")   # 待补|已补
    real_name_present: Mapped[int | None] = mapped_column(Integer)  # 核验后 1/0；未核 NULL
    phone_present: Mapped[int | None] = mapped_column(Integer)      # 同上（非必填，可为 0）
    evidence_ref: Mapped[str | None] = mapped_column(Text)          # 证据引用编号（⛔ 非明文）
    verified_at: Mapped[str | None] = mapped_column(Text)
    verifier: Mapped[str | None] = mapped_column(Text)              # 受理人账号
    nca_ref: Mapped[str | None] = mapped_column(Text)               # 最近锚段存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("anchor_kind IN ('notifier','realname-phone')", name="ck_user_anchors_kind"),
        CheckConstraint("anchor_tier IN ('固锚级','移锚级','记名级','未达门槛','未定档')",
                        name="ck_user_anchors_tier"),
        CheckConstraint("tier_state IN ('待补','已补')", name="ck_user_anchors_state"),
        CheckConstraint("real_name_present IN (0,1)", name="ck_user_anchors_rn"),
        CheckConstraint("phone_present IN (0,1)", name="ck_user_anchors_ph"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_user_anchors_prov"),
    )


class SiteAgentRegistry(Base):
    """32. 站点智能体通道·登记表（L1SI147-CHANNEL-B1-001：登记即创建、未登记即未创建；
    块 E（L1SI167-AGENT-REG-001）：自助登记入口——六要素逐项落列＋两路 channel_type）。

    主体与执行体二分：owner_username 为主体（人类账户）列，智能体执行体无财产；
    智能体侧标识＝登记号 reg_no（⛔ 不叫 TDID、不自造编号体例）；
    status＝正常＋惩罚三态（冻结／降权／吊销，批 4 执行器落表）。
    GUEST 行 owner_username 记哨兵 guest:<decl_hash_16>（创建者未在本网注册，
    ⛔ 非本站用户）；外部声明／联系方式只入库不上公开面（不公开四条）。
    """

    __tablename__ = "site_agent_registry"
    reg_no: Mapped[str] = mapped_column(Text, primary_key=True)          # 登记号（通道内唯一）
    owner_username: Mapped[str] = mapped_column(ForeignKey("users.username"), nullable=False)
    six_elements_ref: Mapped[str] = mapped_column(Text, nullable=False)  # 创世六要素引用
    anchor_ref: Mapped[str | None] = mapped_column(Text)                 # 锚定项引用（user_anchors 锚段）
    tier: Mapped[str] = mapped_column(Text, nullable=False, default="basic")  # 等第（取值域后续批次裁定）
    status: Mapped[str] = mapped_column(Text, nullable=False, default="正常")
    nca_ref: Mapped[str | None] = mapped_column(Text)                    # 登记存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    # ── 块 E 新增列（0014 迁移；中文名照条例第8/9/10条，机读键名随回报）──
    channel_type: Mapped[str] = mapped_column(Text, nullable=False, default="ANCHOR")  # ANCHOR／GUEST（三项裁定 5742）
    six_device: Mapped[str] = mapped_column(Text, nullable=False, default="")          # 设备
    six_compute: Mapped[str] = mapped_column(Text, nullable=False, default="")         # 算力
    six_protocol: Mapped[str] = mapped_column(Text, nullable=False, default="")        # 协议
    six_role: Mapped[str] = mapped_column(Text, nullable=False, default="")            # 角色
    six_knowledge: Mapped[str] = mapped_column(Text, nullable=False, default="")       # 知识
    six_permission_ttl: Mapped[str] = mapped_column(Text, nullable=False, default="")  # 权限时效
    anchor_account: Mapped[str | None] = mapped_column(Text)      # 锚定之人类账户（第8条第2款）
    root_token_ref: Mapped[str | None] = mapped_column(Text)      # 根令牌引用（只收引用，⛔ 不收值）
    participants: Mapped[str] = mapped_column(Text, nullable=False, default="[]")  # 资产配置参与方（JSON 数组）
    source_lineage: Mapped[str | None] = mapped_column(Text)      # 来源谱系（第10条派生登记必填）
    agent_card: Mapped[str | None] = mapped_column(Text)          # GUEST：agent_card 全量（JSON 文本，≤4KB）
    ext_declaration: Mapped[str | None] = mapped_column(Text)     # GUEST：外部创建者声明·主体声明（⛔ 不上公开面）
    ext_contact: Mapped[str | None] = mapped_column(Text)         # GUEST：可核验联系方式（⛔ 不上公开面）
    idem_key: Mapped[str | None] = mapped_column(Text)            # 幂等键（sha256_16；唯一索引见迁移 0014）
    # ── GO-LIVE-001 步2 新增列（0018 迁移；转正状态位——NULL＝未转正，⛔ 与 A 项收窄不冲突：
    #   收窄禁的是 agents 表加 channel_type；本表同表加列照 RULING-L1SI167-FIVE-STATE-001 §三）──
    promoted_at: Mapped[str | None] = mapped_column(Text)         # 转正时点（ISO 串；NULL＝未转正）
    promotion_nca_ref: Mapped[str | None] = mapped_column(Text)   # 转正存证号（⛔ 存令牌值）
    __table_args__ = (
        CheckConstraint("status IN ('正常','冻结','降权','吊销')", name="ck_site_agent_registry_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_registry_prov"),
        CheckConstraint("channel_type IN ('ANCHOR','GUEST')", name="ck_site_agent_registry_ctype"),
    )


class SiteAgentCredential(Base):
    """33. 站点智能体通道·凭据族（⛔ 只存不可逆指纹，凭据值一律不入库）。

    人类会话内签发（issuer_session 存会话指纹，⛔ 非会话值本身）；
    吊销即时生效（批 4 执行器；status=revoked 即全库拒）。
    """

    __tablename__ = "site_agent_credential"
    cred_no: Mapped[str] = mapped_column(Text, primary_key=True)
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    cred_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)  # sha256 不可逆指纹
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    issued_at: Mapped[str] = mapped_column(Text, nullable=False)
    rotated_at: Mapped[str | None] = mapped_column(Text)
    revoked_at: Mapped[str | None] = mapped_column(Text)
    issuer_session: Mapped[str | None] = mapped_column(Text)             # 签发人类会话指纹（⛔ 非值）
    nca_ref: Mapped[str | None] = mapped_column(Text)                    # 签发存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    __table_args__ = (
        CheckConstraint("status IN ('active','revoked')", name="ck_site_agent_credential_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_credential_prov"),
    )


class SiteAgentPromoToken(Base):
    """40. 站点智能体通道·转正令牌表（对外补齐 B 项；裁定 TDCA-RULING-L1SI166-GUEST-THREE-001 项二）。

    出盒凭证定名「转正令牌」，与身份凭据族**物理分离**：独立表／独立编号前缀 SPT-／
    独立存证类型（⛔ 不共用 site_agent_credential 表、⛔ 不共用 SCD- 前缀）；
    与在册「执行令牌」（根节点令牌）**不同物**（⛔ 名称不得用「执行令牌」）。
    只存 sha256 不可逆指纹（凭据值至多一次性回显，⛔ 入库、⛔ 入日志）；
    签发即轮换（同登记号旧 active 自动 revoked）；吊销即时生效；
    签发须人类会话内（人类签名权不可绕，⛔ 智能体不得代签代持）＋
    沙盒签批四要件（人／时／物／意）逐项齐 ＋ 沙盒签批记录在册 且 出盒判据达标
    （③负空间审查与④沙盒验证皆 passed，物＝闸步表 sandbox 行 result_ref 引用绑定）；
    ⛔ 转授、⛔ 复合、⛔ 跨场景复用；⛔ 作身份凭证使用（验伪端只判此令牌真伪与态）。
    """

    __tablename__ = "site_agent_promo_token"
    token_no: Mapped[str] = mapped_column(Text, primary_key=True)   # SPT-＋12 位大写十六进制
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    token_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)  # sha256 不可逆指纹
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    approver: Mapped[str] = mapped_column(Text, nullable=False)          # 四要件·人（须＝会话主体）
    approved_at: Mapped[str] = mapped_column(Text, nullable=False)       # 四要件·时
    sandbox_approval_ref: Mapped[str] = mapped_column(Text, nullable=False)  # 四要件·物
    approval_intent: Mapped[str] = mapped_column(Text, nullable=False)   # 四要件·意（签批意旨）
    issued_at: Mapped[str] = mapped_column(Text, nullable=False)
    rotated_at: Mapped[str | None] = mapped_column(Text)
    revoked_at: Mapped[str | None] = mapped_column(Text)
    issuer_session: Mapped[str | None] = mapped_column(Text)             # 签发人类会话指纹（⛔ 非值）
    nca_ref: Mapped[str | None] = mapped_column(Text)                    # 签发存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','revoked')", name="ck_site_agent_promo_token_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_promo_token_prov"),
        Index("idx_site_agent_promo_token_fp", "token_fingerprint"),
    )


class SiteAgentUtilityDeposit(Base):
    """41. 站点智能体通道·效用保金事件账（对外补齐 C 项；裁定 TDCA-RULING-L1SI166-GUEST-THREE-001 项三之 2／Q-2）。

    四态事件账：押付 paid／冻结 frozen／没收 confiscated／退还 refunded，逐笔落行；
    当前有效保金＝Σpaid−Σconfiscated−Σrefunded（冻结单列记账、⛔ 不减有效额）；
    进沙盒须先押付有效保金（无有效保金 ⟹ fail-closed 拒入盒，与六步硬序同向叠加、
    ⛔ 不造旁路）；没收权在人类裁决（founder 会话），没收金额入**保险金池**
    （在册保险金机制同向，⛔ 另起一套）；金额一律 MOU 折算（mou_ref 载折算依据引用）；
    准入阈值读配置（TDCA_UTILITY_DEPOSIT_MIN_MOU），⛔ 硬编码。
    """

    __tablename__ = "site_agent_utility_deposit"
    event_no: Mapped[str] = mapped_column(Text, primary_key=True)   # SUD-＋12 位大写十六进制
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)       # paid|frozen|confiscated|refunded
    amount_mou: Mapped[int] = mapped_column(Integer, nullable=False)
    mou_ref: Mapped[str | None] = mapped_column(Text)               # MOU 折算依据引用（押付必填）
    pool: Mapped[str | None] = mapped_column(Text)                  # 没收去向（保险金池）
    note: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text, nullable=False)        # 操作人类账户
    nca_ref: Mapped[str | None] = mapped_column(Text)               # 存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("action IN ('paid','frozen','confiscated','refunded')",
                        name="ck_site_agent_utility_deposit_action"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_utility_deposit_prov"),
        Index("idx_site_agent_utility_deposit_reg", "reg_no"),
    )


class SiteAgentInsurancePolicy(Base):
    """42. 站点智能体通道·履约保证保险保单表（对外补齐 D 项；裁定 TDCA-RULING-L1SI166-GUEST-THREE-001 项三／五条）。

    履约保证保险挂接：登记主体须持有效保单方可转正（无有效保单 ⟹ fail-closed 拒转正，
    ⛔ 告警放行）；有效＝status active 且 保障期覆盖当前时点；status 闭集
    active／expired／revoked（期满即 expired 口径：判效以 period 覆盖为准，fail-closed）；
    保额一律 MOU 折算；保单登记即落 NCA 存证。
    """

    __tablename__ = "site_agent_insurance_policy"
    policy_no: Mapped[str] = mapped_column(Text, primary_key=True)  # SIP-＋12 位大写十六进制
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    insurer: Mapped[str] = mapped_column(Text, nullable=False)      # 承保方（人类可读名）
    coverage_mou: Mapped[int] = mapped_column(Integer, nullable=False)  # 保额（MOU 折算）
    period_start: Mapped[str] = mapped_column(Text, nullable=False)  # 保障期起（ISO 串）
    period_end: Mapped[str] = mapped_column(Text, nullable=False)    # 保障期止（ISO 串）
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    nca_ref: Mapped[str | None] = mapped_column(Text)               # 登记存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','expired','revoked')",
                        name="ck_site_agent_insurance_policy_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_insurance_policy_prov"),
        Index("idx_site_agent_insurance_policy_reg", "reg_no"),
    )


class SiteAgentInsuranceClaim(Base):
    """43. 站点智能体通道·漏洞损失申报表（对外补齐 D 项——申报入口留痕载体）。

    漏洞损失申报：loss_type 闭集 制度漏洞／技术漏洞；提交即落 NCA 存证
    （AGENT_CHANNEL_INSURANCE_CLAIM）；状态口径照在册保险规则（TDCA-INSURANCE-RULES-001）：
    INSURED＝事件触发态（定损→池兑付 NCA 留痕→追偿回补由在册机制承接，本表只记触发态）。
    """

    __tablename__ = "site_agent_insurance_claim"
    claim_no: Mapped[str] = mapped_column(Text, primary_key=True)   # SIC-＋12 位大写十六进制
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    loss_type: Mapped[str] = mapped_column(Text, nullable=False)    # 制度漏洞|技术漏洞
    description: Mapped[str] = mapped_column(Text, nullable=False)  # 损失情述明文
    amount_mou: Mapped[int] = mapped_column(Integer, nullable=False)   # 申报损失额（MOU 折算）
    status: Mapped[str] = mapped_column(Text, nullable=False, default="INSURED")
    actor: Mapped[str] = mapped_column(Text, nullable=False)        # 申报人类账户
    nca_ref: Mapped[str | None] = mapped_column(Text)               # 申报存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("loss_type IN ('制度漏洞','技术漏洞')",
                        name="ck_site_agent_insurance_claim_loss_type"),
        CheckConstraint("status IN ('INSURED')",
                        name="ck_site_agent_insurance_claim_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_insurance_claim_prov"),
        Index("idx_site_agent_insurance_claim_reg", "reg_no"),
    )


class SiteAgentAdmission(Base):
    """34. 站点智能体通道·闸步表（批 2：六步硬序之状态机落点，①③④ 批 2 接真、⑤批 3）。

    每（登记号, 步）一行；状态闭集 passed／failed／pending——fail-closed 非 passed 即未达；
    负空间未过/沙盒未过如实记 failed（拒绝入网／⛔ 不得正空间执行）；
    ②token 步状态由凭据表 active 指纹派生，⛔ 不在本表落行（单一事实源）。
    """

    __tablename__ = "site_agent_admission"
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), primary_key=True)
    step: Mapped[str] = mapped_column(Text, primary_key=True)   # protocol-load|ns-review|sandbox|execute
    state: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    result_ref: Mapped[str | None] = mapped_column(Text)        # 结果引用（⛔ 非凭据值）
    detail: Mapped[str | None] = mapped_column(Text)            # 要件绑定/申报摘要（JSON 文本）
    nca_ref: Mapped[str | None] = mapped_column(Text)           # 本步存证回链
    actor: Mapped[str | None] = mapped_column(Text)             # 操作人类账户
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("step IN ('protocol-load','ns-review','sandbox','execute')",
                        name="ck_site_agent_admission_step"),
        CheckConstraint("state IN ('passed','failed','pending')",
                        name="ck_site_agent_admission_state"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_admission_prov"),
    )


class SiteAgentGrant(Base):
    """35. 站点智能体通道·授权件表（批 3：四要件机验，缺一不成立；配置即侵权口径）。

    照令七字段（grant_no/reg_no/scene_constraint/legal_signer/signature_ref/
    parent_grant_no/status）＋detail 四要件机验明细（R2 五阶清单/R3 全构成声明/逐条判值）；
    四要件依在册《授权件模板》（R1 场景约束/R2 五阶资产形态/R3 全构成已授权/R4 法律主体签名）；
    人类会话内登记（⛔ 智能体不代签代持）；⛔ 不承接不动草案 auth_grants。
    """

    __tablename__ = "site_agent_grant"
    grant_no: Mapped[str] = mapped_column(Text, primary_key=True)
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    scene_constraint: Mapped[str] = mapped_column(Text, nullable=False)   # R1（未列明场景不在授权范围）
    legal_signer: Mapped[str] = mapped_column(Text, nullable=False)       # R4 法律主体签名者
    signature_ref: Mapped[str] = mapped_column(Text, nullable=False)      # R4 签名事件引用（落 NCA）
    parent_grant_no: Mapped[str | None] = mapped_column(
        ForeignKey("site_agent_grant.grant_no"))                          # 转授上层件号
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    detail: Mapped[str | None] = mapped_column(Text)   # 四要件机验明细（JSON）
    nca_ref: Mapped[str | None] = mapped_column(Text)  # 登记存证回链
    actor: Mapped[str | None] = mapped_column(Text)    # 操作人类账户
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','revoked')", name="ck_site_agent_grant_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_grant_prov"),
    )


class SiteAgentClassification(Base):
    """37. 站点智能体通道·判级事件表（T-037 任务 A：引擎判级档）。

    引擎只写事件＋存证，⛔ 永不写 site_agent_registry.status（Q-3/Q-12）；
    档位由服务端依三空间分档口径从 signal_source 导出（⛔ 调用方不得自报档位）；
    呈待裁：ruling_state=pending→ruled|dismissed，裁决由 founder 人类会话落（采纳只走既有惩罚端点）。
    """

    __tablename__ = "site_agent_classification"
    event_id: Mapped[str] = mapped_column(Text, primary_key=True)         # PRS-＋12 位十六进制
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    signal_source: Mapped[str] = mapped_column(Text, nullable=False)      # sensor_warning|sensor_cryogenic|sensor_blocked|legal_matrix
    signal_ref: Mapped[str] = mapped_column(Text, nullable=False)         # 信号锚（verdict 摘要/NSFL 引用，可核）
    band: Mapped[str] = mapped_column(Text, nullable=False)               # 轻度|中度|严重|法律级（服务端导出）
    band_basis: Mapped[str] = mapped_column(Text, nullable=False)         # 分档依据（在册口径件号与条款位引用）
    ruling_state: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    ruling_ref: Mapped[str | None] = mapped_column(Text)                  # 裁决回链（punish 存证号或驳回存证号）
    nca_ref: Mapped[str | None] = mapped_column(Text)                     # 判级存证回链
    actor: Mapped[str | None] = mapped_column(Text)                       # 写入者（引擎＝engine；裁决＝founder 账户）
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("signal_source IN ('sensor_warning','sensor_cryogenic','sensor_blocked','legal_matrix')",
                        name="ck_site_agent_classification_source"),
        CheckConstraint("band IN ('轻度','中度','严重','法律级')", name="ck_site_agent_classification_band"),
        CheckConstraint("ruling_state IN ('pending','ruled','dismissed')",
                        name="ck_site_agent_classification_ruling"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_classification_prov"),
    )


class SiteAgentRemediation(Base):
    """38. 站点智能体通道·恢复径周期表（T-037 任务 B：重塑／重新验证独立记录）。

    每周期一行：remediate 落 remediated_at（同周期可续重塑，次数不限）；
    reverify 独立落行字段（⛔ 不与重塑合并为一步，S-3）；restore 只认「已重塑＋已验证(passed)」事实。
    ⛔ 无 TTL/悬置字段（不合格续留沙盒重塑，不倒计不悬置，第十五条）。
    """

    __tablename__ = "site_agent_remediation"
    cycle_no: Mapped[str] = mapped_column(Text, primary_key=True)         # REM-＋12 位十六进制
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), nullable=False)
    cycle_seq: Mapped[int] = mapped_column(nullable=False)                # 主体内周期序（自 1 递增）
    remediated_at: Mapped[str | None] = mapped_column(Text)               # 重塑时点（回沙盒重塑落）
    remediate_nca_ref: Mapped[str | None] = mapped_column(Text)           # 重塑存证回链
    reverify_at: Mapped[str | None] = mapped_column(Text)                 # 重新验证时点（独立记录）
    reverify_result: Mapped[str | None] = mapped_column(Text)             # passed|failed
    reverify_nca_ref: Mapped[str | None] = mapped_column(Text)            # 验证存证回链
    actor: Mapped[str | None] = mapped_column(Text)                       # 操作 founder 账户
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("reverify_result IN ('passed','failed')", name="ck_site_agent_remediation_rev"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_remediation_prov"),
    )


class SiteAgentPermanent(Base):
    """39. 站点智能体通道·永久终态标记表（T-037 任务 C：超期升档）。

    吊销满 30 天（以惩罚生效时点计）未达解禁 ⟹ 置永久（第十一条：⛔ 不经人工、永久为终态）；
    写口仅服务内定时扫掠（⛔ 不入请求径），只许写永久、⛔ 不写其它态、⛔ 不降档、⛔ 不复活；
    标记在册即恢复径全闭（remediate/reverify/restore 一律 403，第十六条法律级口径一致）。
    ⛔ 不动 registry.status 闭集（不改表结构闭集）：主体 status 保持吊销，本表为终态叠加标记。
    """

    __tablename__ = "site_agent_permanent"
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), primary_key=True)
    source: Mapped[str] = mapped_column(Text, nullable=False, default="sweep_upgrade")  # 写口来源闭集
    nca_ref: Mapped[str | None] = mapped_column(Text)                     # 升档存证回链（独立存证类型）
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("source IN ('sweep_upgrade')", name="ck_site_agent_permanent_source"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_permanent_prov"),
    )


class SiteAgentCallLedger(Base):
    """36. 站点智能体通道·计量表（批 3：聚合窗口落账，⛔ 不高频直写致锁）。

    聚合窗口内同（登记号,端点,窗口起点）一行累计 units（窗口值施工取 60 秒，方案未定值）；
    units 数值按方案标模拟（SIMULATED 水印）；provenance=mixed（落账事实真＋计量数值模拟）。
    """

    __tablename__ = "site_agent_call_ledger"
    reg_no: Mapped[str] = mapped_column(ForeignKey("site_agent_registry.reg_no"), primary_key=True)
    endpoint: Mapped[str] = mapped_column(Text, primary_key=True)     # execute 等正空间端点名
    ts: Mapped[str] = mapped_column(Text, primary_key=True)           # 聚合窗口起点（ISO 分钟截断）
    units: Mapped[int] = mapped_column(nullable=False, default=0)     # 窗口累计（数值模拟）
    nca_anchor: Mapped[str | None] = mapped_column(Text)              # 本窗口最近存证锚
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="mixed")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint(_PROVENANCE_CHECK, name="ck_site_agent_ledger_prov"),
    )


class OpsLog(Base):
    """37. 运维每日日志（乙案 P2：TDCA-TPL-OPS-LOG-001-MACHINE 表单化；L1SI150-OPS-STORAGE-P2-001）。

    六组明细（A~F）以 sections JSON 原键入库（键名与机读版模板 1:1）；
    一人一日一行（log_date 唯一——当日多人则分行靠 duty_no 区分，模板口径）；
    exceptions_count/unclosed_count 由 sections.F.exceptions 派生（便于统计）；
    保留 12 个月（纪律，库内不自动清除；delete_allowed=false 照模板）。
    """

    __tablename__ = "ops_logs"
    log_date: Mapped[str] = mapped_column(Text, primary_key=True)      # YYYY-MM-DD（+08 自然日）
    duty_no: Mapped[str] = mapped_column(Text, primary_key=True)       # 工号（⛔ 姓名）
    duty_role: Mapped[str] = mapped_column(Text, nullable=False)       # 值班角色
    handover: Mapped[str] = mapped_column(Text, nullable=False)        # 交接人（角色/工号，模板键 handover_role）
    sections: Mapped[str] = mapped_column(Text, nullable=False)        # JSON：A~F 六组（键名照模板）
    exceptions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unclosed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    backfill: Mapped[str] = mapped_column(Text, nullable=False, default="false")  # bool 文本
    backfill_reason: Mapped[str | None] = mapped_column(Text)
    filled_by: Mapped[str] = mapped_column(Text, nullable=False)       # 角色+工号
    filled_at: Mapped[str] = mapped_column(Text, nullable=False)       # ISO 时间戳
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    __table_args__ = (
        Index("idx_ops_logs_filled_at", "filled_at"),
        Index("idx_ops_logs_duty_no", "duty_no"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_ops_logs_prov"),
    )


class JoinRequest(Base):
    """38. 缔约申请评审队列（批3「门与闸」A块，TDCA-HANDOFF-EXEC-L1SI176-B3-GATE-001）。

    评审只读队列＋审核写之数据落点；status 五态照前端冻结契约（⛔ 不改名）：
    pending／sandbox／active／rejected／nsfl_rejected；
    放行两段 pending→sandbox、sandbox→active，谢绝 →rejected；
    nsfl_result 记负空间复核结论（触负拦截照 A-2，状态不变）；
    ⛔ 本表不含凭据值；display_name 为面客展示名（自然人敏感信息不入库）。
    """

    __tablename__ = "join_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)       # 面客展示名（⛔ 自然人敏感信息）
    applicant_kind: Mapped[str] = mapped_column(Text, nullable=False)     # 申请主体类别
    channel: Mapped[str] = mapped_column(Text, nullable=False)            # 缔约通道
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    nsfl_result: Mapped[str] = mapped_column(Text, nullable=False, default="")   # 负空间复核结论
    reviewer_note: Mapped[str | None] = mapped_column(Text)               # 审核备注（留痕）
    nca_ref: Mapped[str | None] = mapped_column(Text)                     # 审核存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('pending','sandbox','active','rejected','nsfl_rejected')",
                        name="ck_join_requests_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_join_requests_prov"),
    )


class UploadRecord(Base):
    """39. 「用」组 U-1 素材上传留痕（TDCA-HANDOFF-EXEC-L1SI181-USE-U1-001）。

    每次上传落一条（谁、何时、多大、哈希、受理类别）＝站内留痕＋逐件哈希清单；
    幂等：同 sha256 同 username 唯一（重复传同一件返回既有记录，⛔ 多一条）；
    磁盘文件名用哈希前段（天然防重，同人同件不重复落盘）；
    ⛔ 本表不含文件正文；stored_path 为容器内路径（/data/uploads 卷）。
    """

    __tablename__ = "upload_records"
    upload_id: Mapped[str] = mapped_column(Text, primary_key=True)        # UPL-<12 位>
    username: Mapped[str] = mapped_column(ForeignKey("users.username"), nullable=False)  # 归属（登录账号）
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    sha256_16: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    accept_category: Mapped[str] = mapped_column(Text, nullable=False)    # 受理十类之一
    stored_path: Mapped[str] = mapped_column(Text, nullable=False)
    nca_ref: Mapped[str | None] = mapped_column(Text)                     # 上传存证回链
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        UniqueConstraint("sha256", "username", name="uq_upload_records_sha_user"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_upload_records_prov"),
    )


class AuditBatchAnchor(Base):
    """AUDIT-ANCHOR-001：批锚表（一日一批一期实现；更正留新版，旧版不删）。"""

    __tablename__ = "audit_batch_anchors"
    batch_id: Mapped[str] = mapped_column(Text, primary_key=True)          # B<YYYY-MM-DD>
    version: Mapped[int] = mapped_column(Integer, primary_key=True)        # 日锚版本（同进退）
    date: Mapped[str] = mapped_column(Text, nullable=False)                # +08 日界 YYYY-MM-DD
    batch_root: Mapped[str] = mapped_column(Text, nullable=False)          # sha256: 64 位小写十六进制
    event_count: Mapped[int] = mapped_column(Integer, nullable=False)
    first_event_id: Mapped[str] = mapped_column(Text, nullable=False)
    last_event_id: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        Index("idx_audit_batch_date", "date"),
    )


class AuditDayAnchor(Base):
    """AUDIT-ANCHOR-001：日锚表（anchored/none；缺日仍出行；更正＝新版行，旧行原样保留）。"""

    __tablename__ = "audit_day_anchors"
    date: Mapped[str] = mapped_column(Text, primary_key=True)              # +08 日界 YYYY-MM-DD
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)              # anchored | none
    day_anchor: Mapped[str | None] = mapped_column(Text)                   # none 日恒 null（⛔ 占位哈希）
    prev_day_anchor: Mapped[str | None] = mapped_column(Text)              # none 日返回 null，不入链
    batch_count: Mapped[int] = mapped_column(Integer, nullable=False)
    event_count: Mapped[int] = mapped_column(Integer, nullable=False)
    published_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('anchored','none')", name="ck_audit_day_status"),
    )


class AuthorizationPanelDoc(Base):
    """L1SI193-B1-001：C1 授权配置面板授权件（五操作／八字段四要件／本人签署／五态机）。

    与 P8b 合约备案（authorization_records）分立：本面管「授权配置面板」的
    起草→签署→生效→停权／撤回流程；五态 draft→pending_sign→active→
    suspended/revoked（可回摆：suspended→active 经 operator 复核解冻）。
    每次状态推进逐笔落 NCA（nca_seq＝最新一笔指针；rec_hash＝该笔对拍副本，
    双库哈希对拍与断链恢复（从 NCA 反查复建）之用）；凭据值 ⛔ 不入件。
    """

    __tablename__ = "authorization_panel_docs"
    auth_id: Mapped[str] = mapped_column(Text, primary_key=True)       # AP-xxx
    operation: Mapped[str] = mapped_column(Text, nullable=False)       # 五操作之一
    grantor: Mapped[str] = mapped_column(Text, nullable=False)         # ① 授权方（主体名称）
    grantee: Mapped[str] = mapped_column(Text, nullable=False)         # ② 被授权方（主体名称）
    subject: Mapped[str] = mapped_column(Text, nullable=False)         # ③a 标的
    scope: Mapped[str] = mapped_column(Text, nullable=False)           # ③b 范围
    term: Mapped[str] = mapped_column(Text, nullable=False)            # ④a 期限
    conditions: Mapped[str] = mapped_column(Text, nullable=False)      # ④b 条件 JSON（再授权/商用/标注来源）
    signer: Mapped[str | None] = mapped_column(Text)                   # 签署人（须＝起草人本人）
    drafter: Mapped[str] = mapped_column(Text, nullable=False)         # 起草人（未登录⛔起草；签署须本人）
    credential_ref: Mapped[str | None] = mapped_column(Text)           # 凭据号（只回指针，⛔ 值不入件）
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft")
    nca_seq: Mapped[str | None] = mapped_column(Text)                  # 最新 NCA 指针（无存证＝未发生）
    rec_hash: Mapped[str | None] = mapped_column(Text)                 # NCA 行哈希对拍副本
    hash_mismatch_streak: Mapped[int] = mapped_column(nullable=False, default=0)  # 熔断②计数
    note: Mapped[str | None] = mapped_column(Text)
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="simulated")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','pending_sign','active','suspended','revoked')",
            name="ck_authz_panel_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_authz_panel_prov"),
        Index("idx_authz_panel_grantor", "grantor"),
    )


class AuthorizationPanelEvent(Base):
    """L1SI193-B1-001：面板事件流水（append-only——撤回后已发生使用另记一笔，⛔ 抹）。

    每笔事件自带 NCA 指针；编号与字段可从 NCA 反查复建（可靠性·恢复）。
    """

    __tablename__ = "authorization_panel_events"
    event_id: Mapped[str] = mapped_column(Text, primary_key=True)      # APE-xxx
    auth_id: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)      # draft/submit/sign/suspend/resume/revoke
    actor: Mapped[str] = mapped_column(Text, nullable=False)           # 操作人（签署须本人）
    nca_ref: Mapped[str | None] = mapped_column(Text)                  # 本笔 NCA 指针
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        Index("idx_authz_panel_ev_auth", "auth_id"),
    )


class AuthorizationPanelFreeze(Base):
    """L1SI193-B1-001：熔断冻结表（触发即停该链，后续全拒；operator 复核解冻，⛔ 自动恢复）。

    reason：resign（同一 auth_id 短时重复签署异常）／hash（哈希连续不符≥3）／
            standard（标准无法对应）。每链至多一条活跃冻结（unfrozen_at 非空即解冻）。
    """

    __tablename__ = "authorization_panel_freezes"
    freeze_id: Mapped[str] = mapped_column(Text, primary_key=True)     # APF-xxx
    auth_id: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    detail: Mapped[str | None] = mapped_column(Text)
    frozen_by: Mapped[str] = mapped_column(Text, nullable=False)       # 触发来源（system/操作人）
    unfrozen_by: Mapped[str | None] = mapped_column(Text)              # operator 复核解冻人（⛔ 空＝仍冻结）
    unfrozen_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    unfrozen_at: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        Index("idx_authz_panel_freeze_auth", "auth_id"),
    )


class AcceptanceVerdict(Base):
    """L1SI218-ACCTABLE-001（乙路·账不动）：验收结论另建表，两栏合表＋两视图分隔。

    公示栏（4 字段，公开视图 acceptance_verdicts_public 只放这些）：
      verdict／decided_at／subject_ref／evidence_nca_id
    私域栏（5 字段，仅运维面视图 acceptance_verdicts_ops）：
      ops_process／ops_actions／ops_trace／credential_ref（⛔值）／internal_ref
    硬规：两栏由表结构＋视图分隔，⛔前端隐藏代隔离；evidence_nca_id 外链 nca_chain，
    ⛔复制台账内容⛔双写；登记「谁判谁登」——智库出核证件时同批登记，⛔站点管理面手填。
    subject_type 五类枚举（C-3 交付验收单链归入 batch_construction，⛔另建套）。
    """

    __tablename__ = "acceptance_verdicts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    verdict: Mapped[str] = mapped_column(Text, nullable=False)         # passed/conditional/failed
    decided_at: Mapped[str] = mapped_column(Text, nullable=False)      # 系统取（⛔手填）
    subject_type: Mapped[str] = mapped_column(Text, nullable=False)    # 五类枚举
    subject_ref: Mapped[str] = mapped_column(Text, nullable=False)     # 结构化标识（pr:557/doc:…/agent:…）
    evidence_nca_id: Mapped[str] = mapped_column(Text, nullable=False) # 外链台账（判此结论之核证件号）
    ops_process: Mapped[str | None] = mapped_column(Text)              # ── 私域栏起 ──
    ops_actions: Mapped[str | None] = mapped_column(Text)
    ops_trace: Mapped[str | None] = mapped_column(Text)
    credential_ref: Mapped[str | None] = mapped_column(Text)           # 凭据引用（⛔值）
    internal_ref: Mapped[str | None] = mapped_column(Text)             # 内部操作编号
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("verdict IN ('passed','conditional','failed')"),
        CheckConstraint("subject_type IN ('institution_effective','doc_ingest',"
                        "'site_function','batch_construction','agent_network')"),
        Index("idx_acceptance_verdicts_subject", "subject_type", "subject_ref"),
        Index("idx_acceptance_verdicts_nca", "evidence_nca_id"),
    )


class IdempotencyKey(Base):
    """WIDEMPOT-BUILD-001（照准 GSEQ-9091/9093）幂等键表：押付／发授权两写端点之
    重复提交闸（甲路 Idempotency-Key 头＋丙路无键指纹 60s 窗）。

    九字段照令：subject／endpoint／key／status／http_code／resp_digest／
    resp_body_ref／nca_seq／created_at；唯一索引 (subject, endpoint, key)。
    口径：键表只存 nca_seq 锚——⭐重复请求⛔再落链节⭐；status 三态
    pending（首次成功前）／done（成功＋响应摘要）／failed（业务失败、同键可重试）；
    丙路无键同体 60s 窗内视为重试即拒（设计件 §六 取舍），隔窗 upsert 重置旧行。
    resp_body_ref 体内联存储成功响应 JSON 全文（重放同码同体之据）。
    """

    __tablename__ = "idempotency_key"
    subject: Mapped[str] = mapped_column(Text, nullable=False)      # 会话主体（写操作归属）
    endpoint: Mapped[str] = mapped_column(Text, nullable=False)     # 端点路由模板全路径
    key: Mapped[str] = mapped_column(Text, nullable=False)          # 甲路=客户端键；丙路=指纹
    status: Mapped[str] = mapped_column(Text, nullable=False)       # pending|done|failed
    http_code: Mapped[int | None] = mapped_column(Integer)          # done 时之首成码
    resp_digest: Mapped[str | None] = mapped_column(Text)           # 请求体规范化摘要（防同键异体）
    resp_body_ref: Mapped[str | None] = mapped_column(Text)         # 成功响应体 JSON 全文（内联）
    nca_seq: Mapped[str | None] = mapped_column(Text)               # 首成之 NCA 序号（锚，⛔重放不新增）
    created_at: Mapped[str] = mapped_column(Text, nullable=False)   # 行创建/重置时点（丙路窗判据）
    __table_args__ = (
        PrimaryKeyConstraint("subject", "endpoint", "key"),
        Index("uq_idempotency_key_scope", "subject", "endpoint", "key", unique=True),
        CheckConstraint("status IN ('pending','done','failed')"),
    )


class SubjectBinding(Base):
    """40. 主体绑定表（K1FIX-001/GSEQ-9125：归属校验之锚）。

    五列照 GSEQ-9102 §三之二；role 本批值域 registrant|grantee（signer 第二批）；
    ref_value 机器锚 reg:<登记号>|tok:<主体标识>（AMEND-1 二之二，⛔自由文本）；
    唯一索引防重复绑定；建行路径仅服务端（登记成功 registrant／授权件生效 grantee），
    ⛔被授权方自建自改（无对外端点）。迁移 0029。
    """

    __tablename__ = "subject_bindings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject_username: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    object_ref: Mapped[str] = mapped_column(Text, nullable=False)
    ref_value: Mapped[str] = mapped_column(Text, nullable=False)
    binding_state: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        UniqueConstraint("subject_username", "role", "object_ref", "ref_value",
                         name="uq_subject_bindings"),
        CheckConstraint("role IN ('registrant','grantee')", name="ck_sb_role"),
        CheckConstraint("binding_state IN ('active','revoked')", name="ck_sb_state"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_sb_prov"),
        CheckConstraint("ref_value LIKE 'reg:%' OR ref_value LIKE 'tok:%'",
                        name="ck_sb_anchor_format"),
    )


class CluePoolEntry(Base):
    """41. 线索池条目（B-7，POOL-001/UXWRITE-B7KICK-001）：真实外部提交之池（⛔非链）。

    状态位两态默认「未认定」；升「已认定」须记谁认定（adjudicated_by）何时
    （adjudicated_at）；状态位落地前 ⛔ 对外称「已登记／已认定／可核验存证」。
    软清＝标「作废」（⛔物理删除、⛔破 append-only），留 void_* 与 cleanup_id。
    source_key＝限流来源键（客户端 IP 之 sha256 前 16，⛔明文 IP 入库）；
    source_tier＝来源分级：留空（NULL）——待 CHANNEL-MCP-001 乙案①（去常量 caller／
    加来源标识）落地后填，⛔自造分级。池只收真实外部提交，模拟写（B-5）⛔入池。
    """

    __tablename__ = "clue_pool_entries"
    clue_id: Mapped[str] = mapped_column(Text, primary_key=True)   # CLU-xxxxxxxx
    body: Mapped[str] = mapped_column(Text, nullable=False)        # 线索正文（API 限 10..2000 字）
    page: Mapped[str | None] = mapped_column(Text)                 # 线索所指页面路径（可空，≤300）
    source_key: Mapped[str] = mapped_column(Text, nullable=False)  # sha256(ip)[:16]（限流键）
    source_tier: Mapped[str | None] = mapped_column(Text)          # 来源分级：留空待 CHANNEL-MCP-001
    status: Mapped[str] = mapped_column(Text, nullable=False, default="未认定")
    adjudicated_by: Mapped[str | None] = mapped_column(Text)       # 谁认定（operator/founder 会话名）
    adjudicated_at: Mapped[str | None] = mapped_column(Text)       # 何时认定（ISO 时刻）
    void_reason: Mapped[str | None] = mapped_column(Text)          # 软清作废依据（清次 basis）
    void_by: Mapped[str | None] = mapped_column(Text)              # 软清执行者
    void_at: Mapped[str | None] = mapped_column(Text)              # 软清时刻
    cleanup_id: Mapped[str | None] = mapped_column(Text)           # 关联清次（clue_pool_cleanups）
    data_provenance: Mapped[str] = mapped_column(Text, nullable=False, default="real")
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('未认定','已认定','作废')", name="ck_clue_status"),
        CheckConstraint(_PROVENANCE_CHECK, name="ck_clue_prov"),
        Index("idx_clue_status", "status"),
    )


class CluePoolCleanup(Base):
    """42. 线索池软清留痕（B-7 件3）：五要素 append-only（⛔改⛔删）。

    五要素：日期（cleaned_at）／条数（count）／被清条目 ID 清单（id_list，JSON 数组）／
    依据（basis）／执行者（executor）；另有清前导出留档位置（export_path）。
    ⛔ 清「已认定」条目、⛔ 清真实业务账（S-4）。
    """

    __tablename__ = "clue_pool_cleanups"
    cleanup_id: Mapped[str] = mapped_column(Text, primary_key=True)  # CLC-xxxxxxxx
    cleaned_at: Mapped[str] = mapped_column(Text, nullable=False)    # 日期（ISO 时刻）
    count: Mapped[int] = mapped_column(Integer, nullable=False)      # 条数
    id_list: Mapped[str] = mapped_column(Text, nullable=False)       # 被清条目 ID 清单（JSON 数组）
    basis: Mapped[str] = mapped_column(Text, nullable=False)         # 依据
    executor: Mapped[str] = mapped_column(Text, nullable=False)      # 执行者（会话名）
    export_path: Mapped[str] = mapped_column(Text, nullable=False)   # 清前导出留档位置
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
