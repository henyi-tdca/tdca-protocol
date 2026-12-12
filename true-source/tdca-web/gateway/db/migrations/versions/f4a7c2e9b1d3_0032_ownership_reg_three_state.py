"""0032 ownership_records 登记三态五列（MINPATH-001／TDCA-STD-L1SI250-REGINTERNAL-001）

- 背景：登记面加三态字段（registration_state／third_party_effect／as_of／evidence／
  certificate_no），RG-1 值域封闭由模型 CheckConstraint（ck_own_regstate）守；
- 存量回填（不回改登记行为，仅新列派生默认值）：
  * registration_state='REG-INTERNAL'（系统内权属登记即内部登记，⛔ 拔高为国家登记）
  * third_party_effect=0（RG-2：内部登记不对抗第三人）
  * as_of=substr(created_at,1,10)（效力基准日派生自登记时刻）
  * evidence='nca:'||nca_ref（依据引用派生自既有存证号）
- 判存在则跳（每列独立判，幂等可重入）；含 downgrade（五列同撤）；
- 幂等回填用 UPDATE…WHERE 兜底（重入不覆写运维手工修正值除 as_of/evidence 派生列）。
"""
from alembic import op
import sqlalchemy as sa


revision = 'f4a7c2e9b1d3'
down_revision = 'c7d9e1f3a5b6'
branch_labels = None
depends_on = None

TABLE = 'ownership_records'

COLS = (
    ('registration_state', sa.Column(
        'registration_state', sa.Text(), nullable=False, server_default='REG-INTERNAL')),
    ('third_party_effect', sa.Column(
        'third_party_effect', sa.Integer(), nullable=False, server_default='0')),
    ('as_of', sa.Column('as_of', sa.Text(), nullable=False, server_default='')),
    ('evidence', sa.Column('evidence', sa.Text(), nullable=False, server_default='')),
    ('certificate_no', sa.Column('certificate_no', sa.Text(), nullable=True)),
)


def _existing() -> set:
    bind = op.get_bind()
    return {r['name'] for r in sa.inspect(bind).get_columns(TABLE)}


def upgrade() -> None:
    have = _existing()
    for name, col in COLS:
        if name not in have:
            op.add_column(TABLE, col)
    # 存量回填（仅补空缺，不覆写既有非空值）
    op.execute(
        f"UPDATE {TABLE} SET registration_state='REG-INTERNAL'"
        f" WHERE registration_state='' OR registration_state IS NULL")
    op.execute(
        f"UPDATE {TABLE} SET third_party_effect=0"
        f" WHERE third_party_effect IS NULL")
    op.execute(
        f"UPDATE {TABLE} SET as_of=substr(created_at,1,10) WHERE as_of=''")
    op.execute(
        f"UPDATE {TABLE} SET evidence='nca:'||nca_ref"
        f" WHERE evidence='' AND nca_ref IS NOT NULL AND nca_ref!=''")


def downgrade() -> None:
    with op.batch_alter_table(TABLE) as bop:
        for name, _ in reversed(COLS):
            bop.drop_column(name)
