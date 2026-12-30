"""Keep daily limits across restarts and delayed summaries."""
from alembic import op
import sqlalchemy as sa

revision = '0008'
down_revision = '0007'


def upgrade():
    op.create_table(
        'daily_growth',
        sa.Column('day', sa.Text, primary_key=True),
        sa.Column('points', sa.Integer, nullable=False),
        sa.Column('last_counted_turn', sa.DateTime),
        sa.CheckConstraint('points >= 0', name='nonnegative_growth'),
    )


def downgrade():
    op.drop_table('daily_growth')
