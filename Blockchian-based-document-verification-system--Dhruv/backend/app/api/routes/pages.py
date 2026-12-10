"""Routes serving the frontend HTML pages."""
from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core.config import FRONTEND_DIR

router = APIRouter(tags=["pages"])


@router.get("/")
def home_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@router.get("/upload")
def upload_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "upload.html")


@router.get("/result")
def result_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "result.html")


@router.get("/details")
def details_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "details.html")
