import json
from unittest.mock import Mock

from backend import provider, repository, summary_jobs
from backend.relationship import read_in


def digest(text):
    return json.dumps({
        'summary': text, 'nickname': '小蓝', 'interests': ['吉他'], 'preferences': [],
        'memories': [{'category': 'shared', 'content': '约定弹琴', 'importance': 5, 'turn': 2}]
    })


def test_rolling_summary(client, monkeypatch, growth_rules):
    growth_rules.first_turn_bonus = 0
    growth_rules.tiers[0].points = 0
    monkeypatch.setattr(provider, 'reply', lambda context: provider.Reply(answer='好'))
    complete = Mock(side_effect=[digest('第一批'), digest('第二批')])
    monkeypatch.setattr(provider, 'complete', complete)
    client.put('/api/profile', json={'nickname': '阿青'})
    client.post('/api/open?day=2026-12-29')
    for i in range(12):
        assert client.post('/api/chat', json={'text': str(i)}).is_success
        assert complete.call_count == (i + 1) // 6
    summary_jobs.process_pending()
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
    with repository.engine.connect() as db:
        assert read_in(db)["familiarity"] == 5


def test_invalid_batch_keeps_progress(client, monkeypatch):
    monkeypatch.setattr(provider, 'reply', lambda context: provider.Reply(answer='好'))
    invalid = json.loads(digest('错误'))
    invalid['memories'][0]['turn'] = 7
    monkeypatch.setattr(provider, 'complete', Mock(side_effect=[json.dumps(invalid), digest('成功')]))
    for i in range(6):
        assert client.post('/api/chat', json={'text': str(i)}).is_success
    assert client.get('/api/summary').json()['pending_turns'] == 6
    assert client.get('/api/profile').json() is None
    assert client.get('/api/memories').json() == []
    job = client.get("/api/summary").json()["job"]
    assert job["state"] == "retry"
    monkeypatch.setattr(summary_jobs, "time", lambda: job["due_at"])
    summary_jobs.process_pending()
    assert client.get("/api/summary").json()["pending_turns"] == 0
    client.post('/api/chat', json={'text': '继续'})
    assert client.get('/api/summary').json()['pending_turns'] == 1


def seed_batch():
    for i in range(6):
        repository.save_turn({'role': 'user', 'content': str(i)}, {'role': 'assistant', 'content': '好'})


def test_stale_owner(client, monkeypatch):
    seed_batch()
    clock = 1000
    monkeypatch.setattr(summary_jobs, 'time', lambda: clock)

    def compete(*args, **kwargs):
        nonlocal clock
        assert summary_jobs.claim() is None
        clock += summary_jobs.LEASE_SECONDS
        monkeypatch.setattr(provider, 'complete', Mock(return_value=digest('新结果')))
        summary_jobs.process_pending()
        return digest('超时旧结果')

    monkeypatch.setattr(provider, 'complete', compete)
    summary_jobs.process_pending()
    state = summary_jobs.status()
    assert state['latest']['summary'] == '新结果'
    assert state['job']['attempts'] == 2
    assert state['job']['state'] == 'done'


def test_retry_limit_and_manual_restart(client, monkeypatch):
    seed_batch()
    clock = 1000
    monkeypatch.setattr(summary_jobs, 'time', lambda: clock)
    complete = Mock(side_effect=['{}'] * 4 + [digest('恢复')])
    monkeypatch.setattr(provider, 'complete', complete)
    for delay in summary_jobs.DELAYS:
        summary_jobs.process_pending()
        assert summary_jobs.status()['job']['due_at'] == clock + delay
        summary_jobs.process_pending()
        clock += delay
    summary_jobs.process_pending()
    assert summary_jobs.status()['job']['state'] == 'failed'
    assert complete.call_count == 4
    assert client.post('/api/summary/12/retry').status_code == 202
    assert client.post('/api/summary/12/retry').status_code == 409
    assert summary_jobs.status()['job']['state'] == 'done'
