from alembic import command
from alembic.config import Config

from .config import root


def upgrade(engine):
    config = Config(str(root / 'alembic.ini'))
    config.attributes['engine'] = engine
    command.upgrade(config, 'head')
