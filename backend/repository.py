import sqlite3

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy import create_engine, select
from sqlalchemy.dialects.sqlite import insert

from .config import database_url
from .models import messages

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


def save_turn(user, assistant):
    with engine.begin() as connection:
        connection.execute(messages.insert(), [user, assistant])
        return history(connection)
