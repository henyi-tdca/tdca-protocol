"""0031 join_requests 七列补录（DDL-ALIGN-002 块A：契约对齐 join_requests 存储面）

- 背景：join_requests 契约登记七列——public_token_hash／contact／agent_card／payload／
  nsfl_scan_at／nsfl_hits／status_history——生产表实缺（2026-11-29 PRAGMA 实取仅 11 列），
  三查（DDL-ALIGN-001）登记在册，DDL-ALIGN-002 块A 令迁移补齐；
- 本迁移：七列全部 sa.Text() 可空、无默认、只 ADD COLUMN 不建索引不触数据——
  与块A令 §迁移定义逐字一致；副本演练已验（11→18 列、0.08s、数据哈希不变、
  downgrade 表重建可回滚）；
- 判存在则跳（每列独立判，幂等可重入）；
- 含 downgrade（七列同撤，batch alter）。
"""
from alembic import op
import sqlalchemy as sa


revision = 'c7d9e1f3a5b6'
down_revision = 'f3a9c1e7b2d4'
branch_labels = None
depends_on = None

TABLE = 'join_requests'

COLS = (
    ('public_token_hash', sa.Column('public_token_hash', sa.Text(), nullable=True)),
    ('contact', sa.Column('contact', sa.Text(), nullable=True)),
    ('agent_card', sa.Column('agent_card', sa.Text(), nullable=True)),
    ('payload', sa.Column('payload', sa.Text(), nullable=True)),
    ('nsfl_scan_at', sa.Column('nsfl_scan_at', sa.Text(), nullable=True)),
    ('nsfl_hits', sa.Column('nsfl_hits', sa.Text(), nullable=True)),
    ('status_history', sa.Column('status_history', sa.Text(), nullable=True)),
)


def _existing() -> set:
    bind = op.get_bind()
    return {r['name'] for r in sa.inspect(bind).get_columns(TABLE)}


def upgrade() -> None:
    have = _existing()
    for name, col in COLS:
        if name not in have:
            op.add_column(TABLE, col)


def downgrade() -> None:
    with op.batch_alter_table(TABLE) as bop:
        for name, _ in reversed(COLS):
            bop.drop_column(name)
