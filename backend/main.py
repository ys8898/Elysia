from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import repository
from .api import router
from .config import root
from .models import metadata

metadata.create_all(repository.engine)
app = FastAPI()
app.include_router(router)

if (root / 'dist').exists():
    app.mount('/', StaticFiles(directory=root / 'dist', html=True))
