"""Adopt the original chat database or initialize a fresh installation."""
import sqlalchemy as sa
from alembic import op

revision = '0001'
down_revision = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table('messages'):
        columns = {column['name'] for column in inspector.get_columns('messages')}
        unique = inspector.get_unique_constraints('messages')
        if columns != {'id', 'role', 'content', 'greeting_day'} or not any(
            constraint['column_names'] == ['greeting_day'] for constraint in unique
        ):
            raise RuntimeError('无法识别旧版 messages 表，请检查数据库结构。')
        return
    op.create_table(
        'messages',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('role', sa.Text, nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('greeting_day', sa.Text, unique=True),
    )


def downgrade():
    raise RuntimeError('0001 是原有聊天记录的基线，请保留该表。')
