from threading import Event, Thread
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import repository, summary_jobs
from .api import router
from .config import root
from .database import upgrade


@asynccontextmanager
async def lifespan(app: FastAPI):
    upgrade(repository.engine)
    stop = Event()

    def monitor():
        while not stop.is_set():
            summary_jobs.process_pending()
            stop.wait(5)

    thread = Thread(target=monitor, daemon=True, name="summary-monitor")
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=1)


app = FastAPI(lifespan=lifespan)
app.include_router(router)

if (root / 'dist').exists():
    app.mount('/', StaticFiles(directory=root / 'dist', html=True))
