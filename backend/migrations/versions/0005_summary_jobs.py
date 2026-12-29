"""Track attempts and lease ownership for each six-turn batch."""
from alembic import op
import sqlalchemy as sa

revision = '0005'
down_revision = '0004'


def upgrade():
    op.create_table(
        'summary_jobs',
        sa.Column('last_message_id', sa.Integer, primary_key=True),
        sa.Column('state', sa.Text, nullable=False),
        sa.Column('attempts', sa.Integer, nullable=False),
        sa.Column('due_at', sa.Integer),
        sa.Column('error', sa.Text),
        sa.Column('owner', sa.Text),
    )


def downgrade():
    op.drop_table('summary_jobs')
