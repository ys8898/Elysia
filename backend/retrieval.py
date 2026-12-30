"""Rank a personal SQLite collection using lexical overlap and time decay."""
import re
from datetime import datetime, timezone
from unicodedata import normalize

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from . import repository
from .models import memories, memory_usage, messages

STOP = set('我 你 啊 呀 吗 了 的 今天 最近 我们 你们 上次 之前 记得 还记 得吗 怎么 什么 那个 这个 喜欢 想起 想要 一起 用户 说过 还在 可以 关于'.split())


def terms(text):
    tokens = set()
    for word in re.findall(r'[一-鿿]+|[a-z0-9]+', normalize('NFKC', text).casefold()):
        if word.isascii() or len(word) == 1:
            tokens.add(word)
        else:
            tokens.update(word[i:i+2] for i in range(len(word) - 1))
    return tokens - STOP


def decay(now, timestamp, half_life_days):
    days = max(0, (now - timestamp).total_seconds()) / 86400
    return 2 ** (-days / half_life_days)


def rank(row, query, now):
    words = terms(row.content)
    matches = query & words
    if not matches:
        return None
    relevance = len(matches) / (len(query) * len(words)) ** 0.5
    promise = row.category == 'shared' and any(
        marker in row.content for marker in ('约定', '约好', '答应', '承诺'))
    protected = row.importance >= 4 or promise
    age_factor = 1 if protected else decay(now, row.source_time or row.created_at, 30)
    recent = 0 if not row.last_used_at else row.recent_uses * decay(now, row.last_used_at, 1)
    cooldown = 1 / (1 + 0.25 * recent)
    base = 0.75 * relevance + 0.20 * row.importance / 5 + 0.05 * promise
    return {
        'id': row.id, 'content': row.content, 'category': row.category,
        'importance': row.importance, 'matched': sorted(matches), 'promise': promise,
        'age_factor': age_factor, 'cooldown': cooldown,
        'score': base * age_factor * cooldown,
    }


def search(query, limit=5):
    keywords = terms(query)
    if not keywords:
        return []
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    statement = select(
        memories, messages.c.created_at.label('source_time'),
        memory_usage.c.last_used_at, memory_usage.c.recent_uses
    ).select_from(memories.outerjoin(messages).outerjoin(memory_usage))
    with repository.engine.connect() as db:
        results = [hit for row in db.execute(statement) if (hit := rank(row, keywords, now))]
    results.sort(key=lambda hit: (hit['score'], hit['id']), reverse=True)
    return results[:limit]


def record_use(memory_id):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with repository.engine.begin() as db:
        db.exec_driver_sql('BEGIN IMMEDIATE')
        return record_use_in(db, memory_id, now)


def record_use_in(db, memory_id, now):
    if not db.scalar(select(memories.c.id).where(memories.c.id == memory_id)):
        return False
    row = db.execute(select(memory_usage).where(memory_usage.c.memory_id == memory_id)).first()
    recent = row.recent_uses * decay(now, row.last_used_at, 1) if row else 0
    values = dict(last_used_at=now, recent_uses=recent + 1)
    db.execute(insert(memory_usage).values(memory_id=memory_id, **values)
               .on_conflict_do_update(index_elements=['memory_id'], set_=values))
    return True
