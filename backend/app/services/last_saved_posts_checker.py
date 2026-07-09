"""Service for getting latest saved post per city from registry."""

from app.db.queries import get_latest_provider_page_posts_by_city
from app.db.session import SessionLocal
from app.page_registry import PROVIDER_PAGE_REGISTRY
from app.schemas.parse_entities import (
    AvailableCities,
    ProcessUpdatesResponse,
    ProviderPageParseResponse,
    ProviderPagePost,
)


def _to_provider_page_post(
    provider: str,
    city: AvailableCities,
    content: str,
    content_hash: str,
    post_date,
    post_url: str | None,
) -> ProviderPagePost:
    return ProviderPagePost(
        provider=provider,
        city=city,
        content=content,
        content_hash=content_hash,
        post_date=post_date,
        post_url=post_url,
    )


async def get_last_saved_posts() -> ProcessUpdatesResponse:
    """
    Return one latest saved post for each city from the registry.

    Cities with no saved posts are included with an empty posts list.
    """
    latest_posts_by_city: dict[str, ProviderPageParseResponse] = {}

    async with SessionLocal() as db:
        latest_posts = await get_latest_provider_page_posts_by_city(db=db)
        latest_posts_by_city_name = {
            latest_post.city: latest_post
            for latest_post in latest_posts
        }

        for city, provider_page in PROVIDER_PAGE_REGISTRY.items():
            latest_post = latest_posts_by_city_name.get(city.value)
            city_result = ProviderPageParseResponse(
                url=provider_page.url,
                provider=provider_page.provider,
                city=city,
                parse_date=None,
                parse_status="success",
                posts=[],
                errors=[],
            )
            if latest_post is None:
                latest_posts_by_city[city.value] = city_result
                continue

            city_result.posts = [
                _to_provider_page_post(
                    provider=latest_post.provider,
                    city=city,
                    content=latest_post.content,
                    content_hash=latest_post.content_hash,
                    post_date=latest_post.post_date,
                    post_url=latest_post.post_url,
                )
            ]
            latest_posts_by_city[city.value] = city_result

    return ProcessUpdatesResponse(root=latest_posts_by_city)
