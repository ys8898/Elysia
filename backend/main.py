import os
from datetime import date
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints
from typing import Annotated
from sqlalchemy import Column, Integer, MetaData, Table, Text, create_engine, select
from sqlalchemy.dialects.sqlite import insert

root = Path(__file__).resolve().parents[1]
persona = (root / 'backend/elysia.md').read_text(encoding='utf-8').strip()
load_dotenv(root / 'backend/.env')
key = os.getenv('SILICONFLOW_API_KEY')
model = os.getenv('SILICONFLOW_MODEL')
engine = create_engine(os.getenv('DATABASE_URL') or f"sqlite:///{root / 'chat.db'}")
metadata = MetaData()
messages = Table('messages', metadata,
                 Column('id', Integer, primary_key=True),
                 Column('role', Text, nullable=False),
                 Column('content', Text, nullable=False),
                 Column('greeting_day', Text, unique=True))
metadata.create_all(engine)
app = FastAPI()


class Turn(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def history(connection):
    query = select(messages.c.role, messages.c.content).order_by(messages.c.id)
    return [dict(row) for row in connection.execute(query).mappings()]


@app.post('/api/open')
def open_chat(day: date):
    with engine.begin() as connection:
        greeting = '嗨，你来啦♪ 今天，有什么想和我分享的小秘密吗？'
        if connection.scalar(select(messages.c.id).limit(1)):
            greeting = '又见面啦♪ 今天有没有哪一刻，让你特别想说给我听？'
        statement = insert(messages).values(role='assistant', content=greeting, greeting_day=day.isoformat())
        connection.execute(statement.on_conflict_do_nothing(index_elements=['greeting_day']))
        return {'messages': history(connection), 'demo': not (key and model)}


def reply(context):
    if not (key and model):
        if any(word in context[-1]['content'] for word in ('难过', '累', '烦')):
            return '那就先在我身边坐一会儿吧。想说的时候，我会听的。'
        return '嗯哼，我在听呢♪ 再多告诉我一点，好吗？'
    try:
        response = httpx.post('https://api.siliconflow.cn/v1/chat/completions',
                              headers={'Authorization': f'Bearer {key}'},
                              json={'model': model, 'messages': [
                                  {'role': 'system', 'content': persona}, *context]},
                              timeout=60)
        response.raise_for_status()
        answer = response.json()['choices'][0]['message']['content']
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError()
        return answer
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise HTTPException(502, f'硅基流动返回 HTTP {status}，请稍后重试。') from None
    except httpx.TimeoutException:
        raise HTTPException(504, '等待模型回复超时，请重试。') from None
    except httpx.RequestError:
        raise HTTPException(502, '服务器无法连接硅基流动，请检查网络代理和证书。') from None
    except (KeyError, IndexError, TypeError, ValueError):
        raise HTTPException(502, '模型暂时无法回复，请检查配置或重试。') from None


@app.post('/api/chat')
def chat(turn: Turn):
    with engine.connect() as connection:
        recent = history(connection)[-12:]
    user = {'role': 'user', 'content': turn.text}
    assistant = {'role': 'assistant', 'content': reply([*recent, user])}
    with engine.begin() as connection:
        connection.execute(messages.insert(), [user, assistant])
        return history(connection)


if (root / 'dist').exists():
    app.mount('/', StaticFiles(directory=root / 'dist', html=True))
