from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import repository
from .api import router
from .config import root
from .database import upgrade


@asynccontextmanager
async def lifespan(app: FastAPI):
    upgrade(repository.engine)
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(router)

if (root / 'dist').exists():
    app.mount('/', StaticFiles(directory=root / 'dist', html=True))
