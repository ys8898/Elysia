from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy.exc import IntegrityError

from . import memory_store, retrieval

router = APIRouter(tags=['记忆'])
Category = Literal['personal', 'shared']
MemoryId = Annotated[int, Path(gt=0, le=2**63-1)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Profile(BaseModel, extra='forbid'):
    nickname: Label | None = None
    interests: list[Label] = Field(default_factory=list)
    preferences: list[Label] = Field(default_factory=list)


class Memory(BaseModel, extra='forbid'):
    category: Category
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    importance: int = Field(default=3, ge=1, le=5, strict=True)
    source_message_id: int | None = Field(default=None, gt=0, le=2**63-1)


@router.get('/profile')
def read_profile():
    return memory_store.read_profile()


@router.put('/profile')
def replace_profile(profile: Profile):
    return memory_store.replace_profile(profile.model_dump())


@router.delete('/profile', status_code=204)
def delete_profile():
    memory_store.delete_profile()


@router.get('/memories')
def list_memories(category: Category | None = None):
    return memory_store.list_memories(category)


def save(memory, memory_id=None):
    try:
        result = memory_store.save_memory(memory.model_dump(), memory_id)
    except IntegrityError as exc:
        raise HTTPException(422, '请检查来源消息是否存在') from exc
    if result is None:
        raise HTTPException(404, '记忆不存在')
    return result


@router.post('/memories', status_code=201)
def create_memory(memory: Memory):
    return save(memory)


@router.put('/memories/{memory_id}')
def replace_memory(memory_id: MemoryId, memory: Memory):
    return save(memory, memory_id)


@router.delete('/memories/{memory_id}', status_code=204)
def delete_memory(memory_id: MemoryId):
    memory_store.delete_memory(memory_id)


class Search(BaseModel, extra='forbid'):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    limit: int = Field(default=5, ge=1, le=20)


@router.post('/memories/search')
def search_memories(request: Search):
    """预览匹配结果和评分，查询不计入使用次数。"""
    return retrieval.search(request.query, request.limit)


@router.post('/memories/{memory_id}/use', status_code=204)
def mark_used(memory_id: MemoryId):
    """记录一次实际引用，降低近期重复提及的权重。"""
    if not retrieval.record_use(memory_id):
        raise HTTPException(404, '记忆不存在')
