from datetime import datetime, timedelta
from types import SimpleNamespace

from backend import retrieval, repository
from backend.models import memory_usage


def test_decay_and_protected_memories():
    now = datetime(2026, 12, 1)
    row = SimpleNamespace(id=1, content='吉他约定', importance=3, category='personal',
                          created_at=now, source_time=now - timedelta(days=30), last_used_at=None)
    query = retrieval.terms('吉他')
    assert retrieval.rank(row, query, now)['age_factor'] == 0.5
    row.importance = 4
    assert retrieval.rank(row, query, now)['age_factor'] == 1
    row.importance = 3
    row.category = 'shared'
    result = retrieval.rank(row, query, now)
    assert result['promise'] and result['age_factor'] == 1
    row.last_used_at = now - timedelta(days=1)
    row.recent_uses = 2
    assert retrieval.rank(row, query, now)['cooldown'] == 0.8


def test_search_and_use(client):
    url = '/api/memories'
    for text, importance in [('练习吉他', 3), ('吉他', 4), ('摄影', 5)]:
        assert client.post(url, json=dict(content=text, category='personal', importance=importance)).is_success
    payload = {'query': '今天练习吉他', 'limit': 1}
    first = client.post(url + '/search', json=payload).json()
    assert len(first) == 1 and first[0]['content'] == '练习吉他'
    assert first[0]['cooldown'] == 1
    assert client.post(url + '/search', json={'query': '今天游泳'}).json() == []
    assert client.post(url + '/search', json={'query': '   '}).status_code == 422
    for _ in range(4):
        assert client.post(url + '/1/use').status_code == 204
    assert client.post(url + '/search', json=payload).json()[0]['content'] == '吉他'
    assert client.delete(url + '/1').is_success
    assert client.post(url + '/1/use').status_code == 404
    with repository.engine.connect() as db:
        assert db.execute(memory_usage.select()).first() is None


def test_english_terms():
    assert retrieval.terms('学习Ｐｙｔｈｏｎ') == {'学习', 'python'}
