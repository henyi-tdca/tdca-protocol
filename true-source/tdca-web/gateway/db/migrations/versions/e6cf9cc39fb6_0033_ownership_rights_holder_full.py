"""0033 ownership_records 增列 rights_holder_full（RIGHTHOLDER-002／TDCA-HANDOFF-EXEC-L1SI251-RIGHTHOLDER-002·甲案只录不公开）

- 背景：站上登记记录无「权利人全称」字段、无补记通道；在册裁定取值：
  创世节点类＋理论著作类 → 恒益场景（厦门）数字经济研究院；
  工具与运营类 → 思为函数智能科技有限公司（全称·⛔ 简写·⛔ 自然人姓名）。
- 本迁移只建位：加列 rights_holder_full（Text 可空），⛔ 回填（回填走补记通道、
  逐条写 NCA 链留痕）；判存在则跳（幂等可重入）；含 downgrade（同列撤除）。
"""
from alembic import op
import sqlalchemy as sa


revision = 'e6cf9cc39fb6'
down_revision = 'f4a7c2e9b1d3'
branch_labels = None
depends_on = None

TABLE = 'ownership_records'

COL = sa.Column('rights_holder_full', sa.Text(), nullable=True)


def _existing() -> set:
    bind = op.get_bind()
    return {r['name'] for r in sa.inspect(bind).get_columns(TABLE)}


def upgrade() -> None:
    have = _existing()
    if 'rights_holder_full' not in have:
        op.add_column(TABLE, COL)
    # 建位即终态：⛔ 迁移内回填（RIGHTHOLDER-002 甲案——回填经 holder-backfill
    # 通道逐条补记并写 NCA 链，不在迁移内静默写值）


def downgrade() -> None:
    with op.batch_alter_table(TABLE) as bop:
        bop.drop_column('rights_holder_full')
