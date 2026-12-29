"""add work timer for the my work page

Revision ID: a1c0de000002
Revises: a1c0de000001
Create Date: 2026-12-29 00:00:01.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1c0de000002'
down_revision = 'a1c0de000001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('work_timer',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('work_order_id', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['work_order_id'], ['work_order.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id'),
    )
    op.create_index(op.f('ix_work_timer_work_order_id'), 'work_timer', ['work_order_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_work_timer_work_order_id'), table_name='work_timer')
    op.drop_table('work_timer')
