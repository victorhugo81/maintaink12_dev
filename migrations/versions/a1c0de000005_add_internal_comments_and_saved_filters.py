"""add internal work order comments and saved filters

Revision ID: a1c0de000005
Revises: a1c0de000004
Create Date: 2026-12-29 00:00:04.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1c0de000005'
down_revision = 'a1c0de000004'
branch_labels = None
depends_on = None


def upgrade():
    # Comments written before this stay visible to the requester, as they were.
    op.add_column('work_order_comment', sa.Column('is_internal', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table('saved_filter',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=40), nullable=False),
    sa.Column('filters', sa.String(length=500), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'name', name='uq_saved_filter_user_name'),
    )
    op.create_index(op.f('ix_saved_filter_user_id'), 'saved_filter', ['user_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_saved_filter_user_id'), table_name='saved_filter')
    op.drop_table('saved_filter')
    # Without the column nothing marks these as private, and the older app
    # shows every comment to the requester.
    op.execute(sa.text('DELETE FROM work_order_comment WHERE is_internal'))
    op.drop_column('work_order_comment', 'is_internal')
