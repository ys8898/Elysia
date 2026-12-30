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



@pytest.fixture
def growth_rules(monkeypatch):
    """Keep growth expectations independent of local TOML tuning."""
    from backend import growth

    rules = growth.Rules(
        stages=growth.Stages(initial=0, familiar=40, close=120, attuned=300),
        utc_offset_hours=8, daily_cap=24, first_turn_bonus=4,
        cooldown_seconds=20, shared_bonus=5, min_importance=4,
        tiers=[growth.Tier(threshold=0, points=3)])
    monkeypatch.setattr(growth, 'rules', rules)
    return rules
