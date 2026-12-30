"""Friendship is fixed. Familiarity can grow independently of memory decay."""
from sqlalchemy import func, select, update

from . import growth
from .models import messages, relationship


def read_in(connection):
    return connection.execute(select(relationship)).mappings().one()


def record_turn_in(connection):
    fields = relationship.c
    now = connection.scalar(select(messages.c.created_at).where(
        messages.c.role == "user").order_by(messages.c.id.desc()).limit(1))
    result = connection.execute(update(relationship).where(fields.id == 1).values(
        turn_count=fields.turn_count + 1,
        first_turn_at=func.coalesce(fields.first_turn_at, now),
        last_turn_at=now,
    ))
    if result.rowcount != 1:
        raise RuntimeError('Missing relationship state')
    growth.award_in(connection, now)
