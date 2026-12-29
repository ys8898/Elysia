import json
from unittest.mock import Mock

from backend import provider, summary


def digest(text):
    return json.dumps({
        'summary': text, 'nickname': '小蓝', 'interests': ['吉他'], 'preferences': [],
        'memories': [{'category': 'shared', 'content': '约定弹琴', 'importance': 5, 'turn': 2}]
    })


def test_rolling_summary(client, monkeypatch):
    monkeypatch.setattr(provider, 'reply', lambda context: '好')
    complete = Mock(side_effect=[digest('第一批'), digest('第二批')])
    monkeypatch.setattr(provider, 'complete', complete)
    client.put('/api/profile', json={'nickname': '阿青'})
    client.post('/api/open?day=2026-12-29')
    for i in range(12):
        assert client.post('/api/chat', json={'text': str(i)}).is_success
        assert complete.call_count == (i + 1) // 6
    summary.process_pending()
    assert complete.call_count == 2
    data = json.loads(complete.call_args.args[1][0]['content'])
    assert data['previous'] == '第一批'
    assert data['turns'][0]['user'] == '6'
    assert client.get('/api/summary').json()['latest']['summary'] == '第二批'
    profile = client.get('/api/profile').json()
    assert profile['nickname'] == '阿青'
    assert profile['interests'] == ['吉他']
    saved = client.get('/api/memories').json()
    assert len(saved) == 1
    assert saved[0]['source_message_id'] == 4


def test_invalid_batch_keeps_progress(client, monkeypatch):
    monkeypatch.setattr(provider, 'reply', lambda context: '好')
    invalid = json.loads(digest('错误'))
    invalid['memories'][0]['turn'] = 7
    monkeypatch.setattr(provider, 'complete', Mock(side_effect=[json.dumps(invalid), digest('成功')]))
    for i in range(6):
        assert client.post('/api/chat', json={'text': str(i)}).is_success
    assert client.get('/api/summary').json()['pending_turns'] == 6
    assert client.get('/api/profile').json() is None
    assert client.get('/api/memories').json() == []
    client.post('/api/chat', json={'text': '继续'})
    assert client.get('/api/summary').json()['pending_turns'] == 1
