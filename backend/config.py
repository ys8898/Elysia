import os
import re
import tomllib

from pydantic import BaseModel, Field
from sqlalchemy.engine import make_url
from pathlib import Path

from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
load_dotenv(root / 'backend/.env')
key = os.getenv('SILICONFLOW_API_KEY')
model = os.getenv('SILICONFLOW_MODEL')


class Friendship(BaseModel, extra='forbid', str_strip_whitespace=True, str_min_length=1):
    initial: str
    familiar: str
    close: str
    attuned: str


class Character(BaseModel, extra='forbid', str_min_length=1):
    name: str
    alias: str
    portrait: str = Field(pattern=r'^/[a-zA-Z0-9_./-]+$')
    first: str
    returning: str
    demo: str
    comfort: str
    persona: str
    friendship: Friendship | None = None


def load_character(identifier):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', identifier):
        raise ValueError('角色 ID 仅支持小写字母、数字、下划线和连字符')
    with (root / 'backend/characters' / f'{identifier}.toml').open('rb') as file:
        return Character.model_validate(tomllib.load(file))


def character_database(identifier, url):
    parsed = make_url(url)
    if identifier == 'elysia' or parsed.database in (None, '', ':memory:'):
        return url
    path = Path(parsed.database)
    return parsed.set(database=str(path.with_name(f'{path.name}.{identifier}.db')))


character_id = os.getenv('CHARACTER_ID', 'elysia')
character = load_character(character_id)
database_url = character_database(
    character_id, os.getenv('DATABASE_URL') or f"sqlite:///{root / 'chat.db'}"
)


def demo_mode():
    return not (key and model)
