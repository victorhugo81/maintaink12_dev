"""add parts, stock locations, stock history and the low stock notification

Existing materials keep working: the two new columns on work_order_material
stay empty for them.

Revision ID: a1c0de000003
Revises: a1c0de000002
Create Date: 2026-12-29 00:00:02.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1c0de000003'
down_revision = 'a1c0de000002'
branch_labels = None
depends_on = None

INDEXES = [('stock_location', 'site_id'), ('part', 'vendor_id'), ('part_stock', 'part_id'), ('part_stock', 'location_id'),
           ('stock_movement', 'part_id'), ('stock_movement', 'location_id'), ('stock_movement', 'work_order_id'),
           ('stock_movement', 'created_at')]


def upgrade():
    op.create_table('stock_location',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('site_id', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name'),
    )
    op.create_table('part',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('part_number', sa.String(length=50), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('unit', sa.String(length=20), nullable=False),
    sa.Column('unit_cost', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('vendor_id', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['created_by_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['vendor_id'], ['vendor.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('part_number'),
    )
    op.create_table('part_stock',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('part_id', sa.Integer(), nullable=False),
    sa.Column('location_id', sa.Integer(), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('min_level', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.ForeignKeyConstraint(['location_id'], ['stock_location.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['part_id'], ['part.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('part_id', 'location_id', name='uq_part_stock_part_location'),
    sa.CheckConstraint('quantity >= 0 AND min_level >= 0', name='ck_part_stock_not_negative'),
    )
    op.create_table('stock_movement',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('part_id', sa.Integer(), nullable=False),
    sa.Column('location_id', sa.Integer(), nullable=False),
    sa.Column('change', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('balance', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('reason', sa.String(length=20), nullable=False),
    sa.Column('work_order_id', sa.Integer(), nullable=True),
    sa.Column('note', sa.String(length=255), nullable=True),
    sa.Column('user_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['location_id'], ['stock_location.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['part_id'], ['part.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['work_order_id'], ['work_order.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    )
    for table, column in INDEXES:
        op.create_index(op.f(f'ix_{table}_{column}'), table, [column], unique=False)

    # batch mode: SQLite cannot add a foreign key to an existing table otherwise
    with op.batch_alter_table('work_order_material', schema=None) as batch_op:
        batch_op.add_column(sa.Column('part_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('stock_location_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_work_order_material_part_id'), ['part_id'], unique=False)
        batch_op.create_foreign_key('fk_work_order_material_part', 'part', ['part_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key('fk_work_order_material_stock_location', 'stock_location', ['stock_location_id'], ['id'], ondelete='SET NULL')

    op.add_column('notification_preference', sa.Column('low_stock', sa.Boolean(), nullable=False, server_default=sa.true()))


def downgrade():
    op.drop_column('notification_preference', 'low_stock')
    with op.batch_alter_table('work_order_material', schema=None) as batch_op:
        batch_op.drop_constraint('fk_work_order_material_stock_location', type_='foreignkey')
        batch_op.drop_constraint('fk_work_order_material_part', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_work_order_material_part_id'))
        batch_op.drop_column('stock_location_id')
        batch_op.drop_column('part_id')
    for table, column in reversed(INDEXES):
        op.drop_index(op.f(f'ix_{table}_{column}'), table_name=table)
    for table in ('stock_movement', 'part_stock', 'part', 'stock_location'):
        op.drop_table(table)
