def test_profile_and_shared_memory(client):
    profile = '/api/profile'
    assert client.get(profile).json() is None
    client.put(profile, json={'nickname': '小白'})
    client.put(profile, json={'nickname': '小蓝', 'interests': ['吉他']})
    assert client.get(profile).json()['nickname'] == '小蓝'
    client.post('/api/open?day=2026-12-30')
    memory = {'category': 'shared', 'content': '预约演奏会', 'source_message_id': 1}
    response = client.post('/api/memories', json=memory)
    assert response.status_code == 201
    assert client.delete(profile).status_code == 204
    assert client.get(profile).json() is None
    assert client.get('/api/memories?category=shared').json() == [response.json()]
    assert client.get('/api/memories?category=personal').json() == []


def test_memory_lifecycle(client):
    data = {'category': 'personal', 'content': '学吉他'}
    for invalid in [{'content': ' '}, {'importance': 6}, {'source_message_id': 42}]:
        assert client.post('/api/memories', json=data | invalid).status_code == 422
    assert client.get('/api/memories').json() == []
    entry = client.post('/api/memories', json=data).json()
    url = f"/api/memories/{entry['id']}"
    assert client.put(url, json=data | {'importance': 5}).json()['importance'] == 5
    for _ in range(2):
        assert client.delete(url).status_code == 204
    assert client.put(url, json=data).status_code == 404
    assert client.get('/api/memories').json() == []


def test_stale_panel_cannot_change_current_character(client):
    from backend import config

    current = {'X-Character-Id': config.character_id}
    stale = {'X-Character-Id': config.character_id + '-old'}
    data = {'category': 'personal', 'content': '喜欢雨天'}
    entry = client.post('/api/memories', json=data, headers=current).json()
    url = f"/api/memories/{entry['id']}"
    assert client.get('/api/memories', headers=stale).status_code == 409
    assert client.delete(url, headers=stale).status_code == 409
    assert client.put('/api/profile', json={'nickname': '旧角色'}, headers=stale).status_code == 409
    assert client.get('/api/profile', headers=current).json() is None
    assert client.get('/api/memories', headers=current).json() == [entry]
    assert client.delete(url, headers=current).status_code == 204
