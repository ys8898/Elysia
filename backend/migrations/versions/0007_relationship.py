"""Initialize one relationship per character database."""
from alembic import op
import sqlalchemy as sa

revision = '0007'
down_revision = '0006'


def upgrade():
    op.create_table(
        'relationship',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('turn_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('first_turn_at', sa.DateTime),
        sa.Column('last_turn_at', sa.DateTime),
        sa.Column('familiarity', sa.Integer, nullable=False, server_default='0'),
        sa.CheckConstraint('id = 1', name='single_relationship'),
        sa.CheckConstraint('turn_count >= 0', name='valid_turn_count'),
        sa.CheckConstraint("typeof(familiarity) = 'integer' AND familiarity >= 0", name='valid_familiarity'),
    )
    # Each successful turn writes one user message. Legacy timestamps can be NULL.
    op.execute("""
        INSERT INTO relationship (id, turn_count, first_turn_at, last_turn_at)
        SELECT 1, count(*), min(created_at), max(created_at)
        FROM messages WHERE role = 'user'
    """)
    op.execute("""
        CREATE TRIGGER prevent_familiarity_loss BEFORE UPDATE OF familiarity ON relationship
        WHEN NEW.familiarity < OLD.familiarity
        BEGIN SELECT RAISE(ABORT, 'familiarity cannot decrease'); END
    """)


def downgrade():
    op.drop_table('relationship')
