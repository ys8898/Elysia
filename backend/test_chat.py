from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    main.metadata.create_all(engine)
    monkeypatch.setattr(main, 'engine', engine)
    monkeypatch.setattr(main, 'key', 'test-only')
    monkeypatch.setattr(main, 'model', 'test-model')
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
    with main.engine.connect() as connection:
        assert main.history(connection) == []
