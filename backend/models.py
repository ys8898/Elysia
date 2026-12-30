from sqlalchemy import Float, Index, CheckConstraint, ForeignKey, JSON, Column, DateTime, Integer, func, MetaData, Table, Text

metadata = MetaData()
messages = Table('messages', metadata,
                 Column('id', Integer, primary_key=True),
                 Column('role', Text, nullable=False),
                 Column('content', Text, nullable=False),
                 Column('greeting_day', Text, unique=True),
                 Column('created_at', DateTime, default=func.current_timestamp()))

profiles = Table(
    'user_profiles', metadata,
    Column('id', Integer, primary_key=True),
    Column('nickname', Text),
    Column('interests', JSON, nullable=False),
    Column('preferences', JSON, nullable=False),
    Column('updated_at', DateTime, nullable=False, server_default=func.current_timestamp()),
    CheckConstraint('id = 1', name='single_profile'),
)

memories = Table(
    'memories', metadata,
    Column('id', Integer, primary_key=True),
    Column('category', Text, nullable=False),
    Column('content', Text, nullable=False),
    Column('importance', Integer, nullable=False),
    Column('source_message_id', Integer, ForeignKey('messages.id', ondelete='SET NULL')),
    Column('created_at', DateTime, nullable=False, server_default=func.current_timestamp()),
    Column('updated_at', DateTime, nullable=False, server_default=func.current_timestamp()),
    CheckConstraint("category IN ('personal', 'shared')", name='valid_category'),
    CheckConstraint('importance BETWEEN 1 AND 5', name='valid_importance'),
    CheckConstraint('length(trim(content)) > 0', name='nonempty_memory'),
    sqlite_autoincrement=True,
)
Index('ix_memories_category_id', memories.c.category, memories.c.id)

summaries = Table(
    'conversation_summaries', metadata,
    Column('last_message_id', Integer, primary_key=True),
    Column('summary', Text, nullable=False),
    Column('created_at', DateTime, nullable=False, server_default=func.current_timestamp()),
)

summary_jobs = Table(
    'summary_jobs', metadata,
    Column('last_message_id', Integer, primary_key=True),
    Column('state', Text, nullable=False),
    Column('attempts', Integer, nullable=False),
    Column('due_at', Integer),
    Column('error', Text),
    Column('owner', Text),
)

memory_usage = Table(
    'memory_usage', metadata,
    Column('memory_id', Integer, ForeignKey('memories.id', ondelete='CASCADE'), primary_key=True),
    Column('last_used_at', DateTime, nullable=False),
    Column('recent_uses', Float, nullable=False),
)

relationship = Table(
    'relationship', metadata,
    Column('id', Integer, primary_key=True),
    Column('turn_count', Integer, nullable=False, server_default='0'),
    Column('first_turn_at', DateTime),
    Column('last_turn_at', DateTime),
    Column('familiarity', Integer, nullable=False, server_default='0'),
    CheckConstraint('id = 1', name='single_relationship'),
    CheckConstraint('turn_count >= 0', name='valid_turn_count'),
    CheckConstraint("typeof(familiarity) = 'integer' AND familiarity >= 0", name='valid_familiarity'),
)

daily_growth = Table(
    'daily_growth', metadata,
    Column('day', Text, primary_key=True),
    Column('points', Integer, nullable=False),
    Column('last_counted_turn', DateTime),
    CheckConstraint('points >= 0', name='nonnegative_growth'),
)
