from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert

from . import repository
from .models import memories, profiles


def read_profile():
    with repository.engine.connect() as db:
        return db.execute(select(profiles)).mappings().first()


def replace_profile(values):
    statement = insert(profiles).values(id=1, **values)
    statement = statement.on_conflict_do_update(
        index_elements=['id'], set_={**values, 'updated_at': func.current_timestamp()}
    )
    with repository.engine.begin() as db:
        return db.execute(statement.returning(profiles)).mappings().one()


def delete_profile():
    with repository.engine.begin() as db:
        db.execute(profiles.delete().where(profiles.c.id == 1))


def list_memories(category=None):
    query = select(memories).order_by(memories.c.id.desc())
    if category:
        query = query.where(memories.c.category == category)
    with repository.engine.connect() as db:
        return db.execute(query).mappings().all()


def save_memory(values, memory_id=None):
    if memory_id is None:
        statement = memories.insert().values(**values)
    else:
        statement = memories.update().where(memories.c.id == memory_id).values(
            **values, updated_at=func.current_timestamp()
        )
    with repository.engine.begin() as db:
        return db.execute(statement.returning(memories)).mappings().first()


def delete_memory(memory_id):
    with repository.engine.begin() as db:
        db.execute(memories.delete().where(memories.c.id == memory_id))
