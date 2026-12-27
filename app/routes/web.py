from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


router = APIRouter()

BASE_DIR = Path(__file__).resolve().parents[2]


@router.get("/", include_in_schema=False)
async def home():

    return FileResponse(
        BASE_DIR / "templates" / "index.html"
    )