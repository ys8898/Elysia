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

