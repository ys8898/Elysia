from unittest.mock import Mock

from backend import config, provider, repository
from backend.models import memory_usage, summaries


def test_context_and_usage(client, monkeypatch):
    info = client.post('/api/open?day=2026-12-29').json()
    assert info['character']['name'] == config.character.name
    assert 'persona' not in info['character']
    client.put('/api/profile', json={'nickname': '阿林', 'interests': ['摄影']})
    for text in ['约定吉他演奏', '吉他琴弦', '公园赏花']:
        client.post('/api/memories', json={'category': 'shared', 'content': text})
    with repository.engine.begin() as db:
        db.execute(summaries.insert().values(last_message_id=1, summary='准备音乐节'))
    complete = Mock(return_value='{"answer":"阿林，演奏会见！","used_ids":[1,1,3,999]}')
    monkeypatch.setattr(provider, 'complete', complete)
    response = client.post('/api/chat', json={'text': '吉他'})
    assert response.json()[-1]['content'] == '阿林，演奏会见！'
    system, history = complete.call_args.args
    assert config.character.persona in system
    background = history[0]['content']
    for value in ('阿林', '摄影', '准备音乐节', '约定吉他演奏', '吉他琴弦'):
        assert value in background
    assert '公园赏花' not in background
    assert history[-1] == {'role': 'user', 'content': '吉他'}
    with repository.engine.connect() as db:
        rows = db.execute(memory_usage.select()).all()
        assert [(r.memory_id, r.recent_uses) for r in rows] == [(1, 1)]


def test_invalid_reply_has_no_side_effects(client, monkeypatch):
    client.post('/api/memories', json={'category': 'personal', 'content': '摄影'})
    monkeypatch.setattr(provider, 'complete', Mock(return_value='{}'))
    assert client.post('/api/chat', json={'text': '摄影'}).status_code == 502
    with repository.engine.connect() as db:
        assert not repository.history(db)
        assert not db.execute(memory_usage.select()).first()


def test_character_switch_guard(client):
    assert client.post('/api/chat', json={'text': '你好', 'character_id': 'stale'}).status_code == 409
    url = 'sqlite:///chat.db'
    assert config.character_database('elysia', url) == url
    assert str(config.character_database('other', url)) == 'sqlite:///chat.db.other.db'


def test_friendship_boundaries(client, growth_rules, monkeypatch):
    from backend import context
    from backend.models import relationship

    character = config.load_character('elysia')
    monkeypatch.setattr(config, 'character', character)
    styles = character.friendship.model_dump()
    for score, expected in [(0, 'initial'), (39, 'initial'), (40, 'familiar'),
                            (119, 'familiar'), (120, 'close'), (299, 'close'),
                            (300, 'attuned'), (9999, 'attuned')]:
        with repository.engine.begin() as db:
            db.execute(relationship.update().values(familiarity=score))
        system = context.build('你好').system
        assert [key for key, text in styles.items() if text in system] == [expected]
        assert character.persona in system
        assert '9999' not in system
    assert 'friendship' not in client.post('/api/open?day=2026-01-01').json()['character']


def test_next_turn_and_custom_character(client, growth_rules, monkeypatch):
    from backend import context

    character = config.load_character('elysia')
    growth_rules.stages.familiar = 7
    character.friendship.familiar = '角色专属语气'
    monkeypatch.setattr(config, 'character', character)
    complete = Mock(return_value='好呀')
    monkeypatch.setattr(provider, 'complete', complete)
    for expected in [character.friendship.initial, '角色专属语气']:
        assert client.post('/api/chat', json={'text': '你好'}).is_success
        assert expected in complete.call_args.args[0]

    legacy = config.Character.model_validate(character.model_dump(exclude={'friendship'}))
    monkeypatch.setattr(config, 'character', legacy)
    assert context.build('你好').system == legacy.persona + context.RULES


def test_invalid_stages(growth_rules):
    import pytest
    from backend.growth import Stages

    for changes in [dict(initial=1), dict(close=40), dict(attuned=100)]:
        with pytest.raises(ValueError):
            Stages.model_validate(growth_rules.stages.model_dump() | changes)
