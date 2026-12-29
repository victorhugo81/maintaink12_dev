"""add asset meters, readings and maintenance plans that follow a meter

Revision ID: a1c0de000004
Revises: a1c0de000003
Create Date: 2026-12-29 00:00:03.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1c0de000004'
down_revision = 'a1c0de000003'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('asset_meter',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('asset_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('value', sa.Numeric(precision=12, scale=1), nullable=True),
    sa.Column('read_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['asset_id'], ['asset.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('asset_id', 'kind', name='uq_asset_meter_kind'),
    )
    op.create_index(op.f('ix_asset_meter_asset_id'), 'asset_meter', ['asset_id'], unique=False)
    op.create_table('meter_reading',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('meter_id', sa.Integer(), nullable=False),
    sa.Column('value', sa.Numeric(precision=12, scale=1), nullable=False),
    sa.Column('is_reset', sa.Boolean(), nullable=False),
    sa.Column('note', sa.String(length=255), nullable=True),
    sa.Column('user_id', sa.Integer(), nullable=True),
    sa.Column('read_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['meter_id'], ['asset_meter.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_meter_reading_meter_id'), 'meter_reading', ['meter_id'], unique=False)
    op.add_column('maintenance_plan', sa.Column('meter_kind', sa.String(length=20), nullable=True))
    op.add_column('maintenance_plan', sa.Column('meter_interval', sa.Numeric(precision=12, scale=1), nullable=True))
    op.add_column('maintenance_schedule', sa.Column('next_meter_value', sa.Numeric(precision=12, scale=1), nullable=True))


def downgrade():
    op.drop_column('maintenance_schedule', 'next_meter_value')
    op.drop_column('maintenance_plan', 'meter_interval')
    op.drop_column('maintenance_plan', 'meter_kind')
    op.drop_index(op.f('ix_meter_reading_meter_id'), table_name='meter_reading')
    op.drop_table('meter_reading')
    op.drop_index(op.f('ix_asset_meter_asset_id'), table_name='asset_meter')
    op.drop_table('asset_meter')
