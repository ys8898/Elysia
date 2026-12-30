from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException
from pydantic import BaseModel, StringConstraints

from . import config, greetings, service
from . import memory_api, summary_jobs
from .provider import ModelError


def check_character(x_character_id: str | None = Header(None)):
    if x_character_id is not None and x_character_id != config.character_id:
        raise HTTPException(409, '角色已切换，请刷新页面。')


router = APIRouter(prefix='/api', dependencies=[Depends(check_character)])
router.include_router(memory_api.router)


class Turn(BaseModel):
    character_id: str | None = None
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


@router.post('/open')
def open_chat(day: date):
    return {
        'messages': greetings.open_chat(day), 'demo': config.demo_mode(),
        'character': {'id': config.character_id, **config.character.model_dump(
            include={'name', 'alias', 'portrait'})},
    }


@router.post('/chat')
def chat(turn: Turn, tasks: BackgroundTasks):
    if turn.character_id is not None and turn.character_id != config.character_id:
        raise HTTPException(409, '角色已切换，请刷新页面后再发送。')
    try:
        result = service.chat(turn.text)
        tasks.add_task(summary_jobs.process_pending)
        return result
    except ModelError as exc:
        raise HTTPException(exc.status, str(exc)) from None


@router.get('/summary', tags=['记忆'])
def summary_status():
    return summary_jobs.status()


@router.post('/summary/{batch}/retry', tags=['记忆'], status_code=202)
def retry_summary(batch: int, tasks: BackgroundTasks):
    if not summary_jobs.retry_failed(batch):
        raise HTTPException(409, '仅可重新启动已失败的批次')
    tasks.add_task(summary_jobs.process_pending)
    return {'queued': batch}
