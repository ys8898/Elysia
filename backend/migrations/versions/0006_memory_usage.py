"""Store decaying recall frequency separately from memory content."""
from alembic import op
import sqlalchemy as sa

revision = '0006'
down_revision = '0005'


def upgrade():
    op.create_table(
        'memory_usage',
        sa.Column('memory_id', sa.Integer, sa.ForeignKey('memories.id', ondelete='CASCADE'),
                  primary_key=True),
        sa.Column('last_used_at', sa.DateTime, nullable=False),
        sa.Column('recent_uses', sa.Float, nullable=False),
    )


def downgrade():
    op.drop_table('memory_usage')
