import os
from pathlib import Path

from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
persona = (root / 'backend/elysia.md').read_text(encoding='utf-8').strip()
load_dotenv(root / 'backend/.env')
key = os.getenv('SILICONFLOW_API_KEY')
model = os.getenv('SILICONFLOW_MODEL')
database_url = os.getenv('DATABASE_URL') or f"sqlite:///{root / 'chat.db'}"


def demo_mode():
    return not (key and model)
