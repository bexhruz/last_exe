from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('hashed_password', sa.String(), nullable=False),
        sa.Column('full_name', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    
    op.create_table(
        'currencies',
        sa.Column('code', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=True),
        sa.Column('rate_to_base', sa.Numeric(precision=20, scale=10), nullable=True),
        sa.PrimaryKeyConstraint('code')
    )
    
    op.execute("""
        INSERT INTO currencies (code, name, symbol) VALUES
        ('UZS', 'Uzbekistan Som', 'soʻm'),
        ('USD', 'US Dollar', '$'),
        ('EUR', 'Euro', '€')
    """)
    
    op.create_table(
        'persons',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('full_name', sa.String(), nullable=False),
        sa.Column('phone', sa.String(), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_persons_user_id'), 'persons', ['user_id'], unique=False)
    
    op.create_table(
        'settings',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('base_currency', sa.String(), nullable=False),
        sa.Column('reminder_default_minutes_before_due', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['base_currency'], ['currencies.code']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_settings_user_id'), 'settings', ['user_id'], unique=True)
    
    op.create_table(
        'debts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('person_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('debt_type', sa.Enum('owed_to', 'owed_by', name='debttype'), nullable=False),
        sa.Column('amount', sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column('currency', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('borrowed_at', sa.DateTime(), nullable=False),
        sa.Column('due_at', sa.DateTime(), nullable=False),
        sa.Column('returned', sa.Boolean(), nullable=False),
        sa.Column('returned_at', sa.DateTime(), nullable=True),
        sa.Column('reminder_at', sa.DateTime(), nullable=True),
        sa.Column('reminded_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['person_id'], ['persons.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['currency'], ['currencies.code']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_debts_user_id'), 'debts', ['user_id'], unique=False)
    op.create_index(op.f('ix_debts_person_id'), 'debts', ['person_id'], unique=False)
    op.create_index(op.f('ix_debts_debt_type'), 'debts', ['debt_type'], unique=False)
    op.create_index(op.f('ix_debts_created_at'), 'debts', ['created_at'], unique=False)
    op.create_index(op.f('ix_debts_due_at'), 'debts', ['due_at'], unique=False)
    op.create_index(op.f('ix_debts_returned'), 'debts', ['returned'], unique=False)
    op.create_index(op.f('ix_debts_reminder_at'), 'debts', ['reminder_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_debts_reminder_at'), table_name='debts')
    op.drop_index(op.f('ix_debts_returned'), table_name='debts')
    op.drop_index(op.f('ix_debts_due_at'), table_name='debts')
    op.drop_index(op.f('ix_debts_created_at'), table_name='debts')
    op.drop_index(op.f('ix_debts_debt_type'), table_name='debts')
    op.drop_index(op.f('ix_debts_person_id'), table_name='debts')
    op.drop_index(op.f('ix_debts_user_id'), table_name='debts')
    op.drop_table('debts')
    op.drop_index(op.f('ix_settings_user_id'), table_name='settings')
    op.drop_table('settings')
    op.drop_index(op.f('ix_persons_user_id'), table_name='persons')
    op.drop_table('persons')
    op.drop_table('currencies')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
