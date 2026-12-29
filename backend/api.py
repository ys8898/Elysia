from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, StringConstraints

from . import config, greetings, service
from . import memory_api, summary
from .provider import ModelError

router = APIRouter(prefix='/api')
router.include_router(memory_api.router)


class Turn(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


@router.post('/open')
def open_chat(day: date):
    return {'messages': greetings.open_chat(day), 'demo': config.demo_mode()}


@router.post('/chat')
def chat(turn: Turn, tasks: BackgroundTasks):
    try:
        result = service.chat(turn.text)
        tasks.add_task(summary.process_pending)
        return result
    except ModelError as exc:
        raise HTTPException(exc.status, str(exc)) from None


@router.get('/summary', tags=['记忆'])
def summary_status():
    return summary.status()
