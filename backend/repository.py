from datetime import datetime, timezone
import sqlite3

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy import create_engine, select
from sqlalchemy.dialects.sqlite import insert

from .config import database_url
from .models import messages
from .relationship import record_turn_in

@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, record):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")


engine = create_engine(database_url)


def history(connection):
    query = select(messages.c.role, messages.c.content).order_by(messages.c.id)
    return [dict(row) for row in connection.execute(query).mappings()]



def recent_messages(limit: int):
    query = select(messages.c.role, messages.c.content).order_by(messages.c.id.desc()).limit(limit)
    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()
        return [dict(row) for row in reversed(rows)]


def save_greeting(day, greeting):
    statement = insert(messages).values(
        role='assistant', content=greeting, greeting_day=day.isoformat()
    )
    with engine.begin() as connection:
        connection.execute(statement.on_conflict_do_nothing(index_elements=['greeting_day']))
        return history(connection)


def recent_dialogue():
    # Six complete pairs, plus the current greeting if it opened this turn.
    query = select(messages.c.role, messages.c.content).order_by(messages.c.id.desc())
    with engine.connect() as db:
        rows = db.execute(query.where(messages.c.greeting_day.is_(None)).limit(12)).mappings().all()
        last = db.execute(select(messages).order_by(messages.c.id.desc()).limit(1)).first()
    history = [dict(row) for row in reversed(rows)]
    if last and last.greeting_day:
        history.append({'role': last.role, 'content': last.content})
    return history


def save_turn(user, assistant, used_ids=()):
    with engine.begin() as connection:
        connection.execute(messages.insert(), [user, assistant])
        record_turn_in(connection)
        if used_ids:
            from .retrieval import record_use_in
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            for memory_id in used_ids:
                record_use_in(connection, memory_id, now)
        return history(connection)
