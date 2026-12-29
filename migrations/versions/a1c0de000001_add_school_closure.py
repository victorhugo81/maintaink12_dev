"""add school closures for the calendar

Revision ID: a1c0de000001
Revises: 9ac19aab71d8
Create Date: 2026-12-29 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1c0de000001'
down_revision = '9ac19aab71d8'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('school_closure',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('site_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['created_by_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.CheckConstraint('end_date >= start_date', name='ck_school_closure_dates'),
    )
    for column in ('start_date', 'end_date', 'site_id'):
        op.create_index(op.f(f'ix_school_closure_{column}'), 'school_closure', [column], unique=False)


def downgrade():
    for column in ('site_id', 'end_date', 'start_date'):
        op.drop_index(op.f(f'ix_school_closure_{column}'), table_name='school_closure')
    op.drop_table('school_closure')
