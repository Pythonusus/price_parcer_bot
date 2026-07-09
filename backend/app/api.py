"""
This module contains the API endpoints for the
price_parser_bot backend.
"""

from time import perf_counter

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

import app.settings as settings
from app.db.queries import delete_all_provider_page_posts
from app.db.session import get_db
from app.page_registry import PROVIDER_PAGE_REGISTRY
from app.schemas.parse_entities import ProcessUpdatesResponse
from app.services.last_saved_posts_checker import (
    get_last_saved_posts as get_last_saved_posts_by_city,
)
from app.services.provider_page_checker import check_updates

app = FastAPI(title=settings.APP_TITLE)


@app.middleware("http")
async def log_request_duration(request: Request, call_next):
    started_at = perf_counter()
    response = await call_next(request)
    elapsed_ms = (perf_counter() - started_at) * 1000
    print(
        f"{request.method} {request.url.path} completed in {elapsed_ms:.2f} ms"
    )
    return response


@app.post("/api/provider_page_updates", response_model=ProcessUpdatesResponse)
async def check_provider_page_updates():
    return await check_updates()


@app.get("/api/latest_posts", response_model=ProcessUpdatesResponse)
async def get_last_saved_posts():
    return await get_last_saved_posts_by_city()


@app.get("/api/cities")
def get_cities():
    return {
        city: provider_page.provider
        for city, provider_page in PROVIDER_PAGE_REGISTRY.items()
    }


@app.get("/api/health")
def health():
    return {
        "status_code": 200,
        "message": f"{settings.APP_TITLE} is up and running",
    }


@app.delete("/api/posts")
async def delete_all_posts(db: AsyncSession = Depends(get_db)):
    deleted_count = await delete_all_provider_page_posts(db)
    return {
        "status_code": 200,
        "message": "All posts deleted",
        "deleted_count": deleted_count,
    }
