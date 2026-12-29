"""Store UTC timestamps for new messages. Historical times are unknown."""
import sqlalchemy as sa
from alembic import op

revision = '0002'
down_revision = '0001'


def upgrade():
    op.add_column('messages', sa.Column('created_at', sa.DateTime, nullable=True))


def downgrade():
    op.drop_column('messages', 'created_at')
