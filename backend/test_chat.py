from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import config, main, repository


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setattr(repository, 'engine', engine)
    monkeypatch.setattr(config, 'key', 'test-only')
    monkeypatch.setattr(config, 'model', 'test-model')
    with TestClient(main.app) as app:
        yield app
    engine.dispose()


def test_payload_and_reply(client, monkeypatch):
    post = Mock(return_value=httpx.Response(
        200, request=httpx.Request('POST', 'https://example.org'),
        json={'choices': [{'message': {'content': '晚上好'}}]}))
    monkeypatch.setattr(httpx, 'post', post)
    result = client.post('/api/chat', json={'text': '你好'})
    assert result.status_code == 200
    assert result.json()[-1]['content'] == '晚上好'
    args = post.call_args.kwargs
    assert args['headers']['Authorization'] == 'Bearer test-only'
    assert args['json']['messages'][-1] == {'role': 'user', 'content': '你好'}


@pytest.mark.parametrize('failure', [httpx.ReadTimeout('timeout'), httpx.Response(
    401, request=httpx.Request('POST', 'https://example.org'))])
def test_failed_turn_is_not_saved(client, monkeypatch, failure):
    post = Mock(side_effect=[failure])
    monkeypatch.setattr(httpx, 'post', post)
    expected_status = 504 if isinstance(failure, httpx.ReadTimeout) else 502
    assert client.post('/api/chat', json={'text': '你好'}).status_code == expected_status
    with repository.engine.connect() as connection:
        assert repository.history(connection) == []


def test_daily_greeting(client):
    first = client.post('/api/open?day=2026-12-30').json()
    assert len(first['messages']) == 1
    assert client.post('/api/open?day=2026-12-30').json() == first
    tomorrow = client.post('/api/open?day=2026-12-31').json()
    assert len(tomorrow['messages']) == 2
    assert tomorrow['messages'][0] == first['messages'][0]


def test_recent_context_keeps_chronological_order(client, monkeypatch):
    from backend import provider

    reply = Mock(return_value='收到')
    monkeypatch.setattr(provider, 'reply', reply)
    for number in range(8):
        response = client.post('/api/chat', json={'text': str(number)})
    history = response.json()
    assert len(history) == 16
    assert history[2]['content'] == '1'
    reply.assert_called_with(history[2:15])


def test_legacy_database_upgrade(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    monkeypatch.setattr(repository, 'engine', engine)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            'CREATE TABLE messages (id INTEGER PRIMARY KEY, role TEXT NOT NULL, '
            'content TEXT NOT NULL, greeting_day TEXT UNIQUE)'
        )
        connection.exec_driver_sql(
            "INSERT INTO messages VALUES (7, 'assistant', '你好', '2026-12-30')"
        )
    for _ in range(2):
        with TestClient(main.app) as app:
            assert len(app.post('/api/open?day=2026-12-30').json()['messages']) == 1
    repository.save_turn({'role': 'user', 'content': '嗨'}, {'role': 'assistant', 'content': '嗨'})
    with engine.connect() as connection:
        rows = connection.exec_driver_sql('SELECT id, content, created_at FROM messages ORDER BY id').all()
        assert rows[0] == (7, '你好', None)
        assert len(rows) == 3
        assert all(row.created_at for row in rows[1:])
    engine.dispose()
