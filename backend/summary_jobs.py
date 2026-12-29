"""Unprocessed message pairs form the queue. Only the oldest batch can run."""
import logging
from time import time
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import SQLAlchemyError

from . import config, provider, repository, summary
from .models import messages, summary_jobs as jobs

DELAYS = (10, 60, 300)
LEASE_SECONDS = 180
logger = logging.getLogger(__name__)


def status():
    with repository.engine.connect() as db:
        job = db.execute(select(
            jobs.c.last_message_id, jobs.c.state, jobs.c.attempts, jobs.c.due_at, jobs.c.error
        ).order_by(jobs.c.last_message_id.desc()).limit(1)).mappings().first()
    return {**summary.status(), 'job': job, 'demo': config.demo_mode()}


def claim():
    with repository.engine.begin() as db:
        # Serialize the checkpoint read and lease acquisition across processes.
        db.exec_driver_sql('BEGIN IMMEDIATE')
        previous = summary.latest(db)
        size = 2 * summary.BATCH_SIZE
        rows = db.execute(summary.pending_query(previous).order_by(messages.c.id).limit(size)).all()
        if len(rows) < size:
            return None
        now = int(time())
        batch = rows[-1].id
        condition = jobs.c.last_message_id == batch
        job = db.execute(select(jobs).where(condition)).first()
        if job and (job.state == 'failed' or job.due_at is None or job.due_at > now):
            return None
        if job and job.attempts > len(DELAYS):
            db.execute(jobs.update().where(condition).values(
                state='failed', owner=None, due_at=None, error='任务多次中断'))
            return None
        token = uuid4().hex
        attempts = job.attempts + 1 if job else 1
        values = dict(state='running', attempts=attempts, owner=token, due_at=now + LEASE_SECONDS)
        db.execute(insert(jobs).values(last_message_id=batch, **values)
                   .on_conflict_do_update(index_elements=['last_message_id'], set_=values))
        return previous, rows, token, attempts


def process_pending():
    if config.demo_mode():
        return
    try:
        while batch := claim():
            previous, rows, token, attempts = batch
            owned = jobs.update().where(jobs.c.last_message_id == rows[-1].id, jobs.c.owner == token)
            try:
                if [row.role for row in rows] != ['user', 'assistant'] * summary.BATCH_SIZE:
                    raise ValueError('Unexpected message order')
                digest = summary.extract(previous, rows)
                with repository.engine.begin() as db:
                    done = owned.values(state='done', due_at=None, error=None, owner=None)
                    if db.execute(done).rowcount:
                        summary.persist(db, rows, digest)
            except (provider.ModelError, ValueError, SQLAlchemyError) as exc:
                if isinstance(exc, provider.ModelError):
                    reason = str(exc)
                elif isinstance(exc, ValidationError):
                    reason = '摘要格式校验失败'
                else:
                    reason = '数据库写入失败' if isinstance(exc, SQLAlchemyError) else '消息顺序异常'
                retry = attempts <= len(DELAYS)
                with repository.engine.begin() as db:
                    db.execute(owned.values(
                        state='retry' if retry else 'failed', owner=None, error=reason,
                        due_at=int(time()) + DELAYS[attempts - 1] if retry else None))
                return
    except Exception as exc:
        # Keep the monitor alive. An abandoned lease expires on its own.
        logger.warning('Summary queue unavailable: %s', type(exc).__name__)


def retry_failed(batch):
    with repository.engine.begin() as db:
        result = db.execute(jobs.update().where(
            jobs.c.last_message_id == batch, jobs.c.state == 'failed'
        ).values(state='retry', attempts=0, due_at=0))
        return bool(result.rowcount)
