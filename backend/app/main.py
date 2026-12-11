"""FastAPI application assembly."""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import documents, health, pages
from app.core.config import APP_TITLE, APP_VERSION, FRONTEND_DIR

app = FastAPI(title=APP_TITLE, version=APP_VERSION)


app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

app.include_router(pages.router)
app.include_router(health.router)
app.include_router(documents.router)

from app.api.routes import account
app.include_router(account.router)
