import pytest
from sqlalchemy import create_engine, update
from sqlalchemy.exc import IntegrityError
from alembic import command
from alembic.config import Config

from backend import config, database, repository
from backend.models import messages, relationship
from backend.relationship import read_in


def test_history_and_restart(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    migration = Config(str(config.root / 'alembic.ini'))
    migration.attributes['engine'] = engine
    command.upgrade(migration, '0006')
    with engine.begin() as db:
        for role in ['assistant', 'user', 'assistant']:
            db.execute(messages.insert().values(role=role, content='旧消息', created_at=None))
    database.upgrade(engine)
    database.upgrade(engine)
    with engine.connect() as db:
        assert len(repository.history(db)) == 3
        assert read_in(db) == dict(id=1, turn_count=1, first_turn_at=None,
                                   last_turn_at=None, familiarity=0)
    engine.dispose()


def test_greeting_and_turn(client):
    client.post('/api/open?day=2026-01-01')
    with repository.engine.connect() as db:
        assert read_in(db)['turn_count'] == 0
    for _ in range(2):
        repository.save_turn(dict(role='user', content='你好'), dict(role='assistant', content='嗨'))
    with repository.engine.connect() as db:
        state = read_in(db)
        assert state['turn_count'] == 2
        assert state['first_turn_at'] <= state['last_turn_at']
        assert state['familiarity'] == 0


def test_familiarity_cannot_decrease(client):
    with repository.engine.begin() as db:
        db.execute(update(relationship).values(familiarity=3))
        with pytest.raises(IntegrityError):
            db.execute(update(relationship).values(familiarity=2))
        assert read_in(db)['familiarity'] == 3


def test_atomic_turn(client, monkeypatch):
    def fail(db):
        raise RuntimeError('write failed')

    monkeypatch.setattr(repository, 'record_turn_in', fail)
    with pytest.raises(RuntimeError, match='write failed'):
        repository.save_turn(dict(role='user', content='你好'), dict(role='assistant', content='嗨'))
    with repository.engine.connect() as db:
        assert repository.history(db) == []
        assert read_in(db)['turn_count'] == 0
