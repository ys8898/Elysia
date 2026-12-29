"""Store each rolling summary with its processing checkpoint."""
from alembic import op
import sqlalchemy as sa

revision = '0004'
down_revision = '0003'


def upgrade():
    op.create_table(
        'conversation_summaries',
        sa.Column('last_message_id', sa.Integer, primary_key=True),
        sa.Column('summary', sa.Text, nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.current_timestamp()),
    )


def downgrade():
    op.drop_table('conversation_summaries')
