"""
Update checking pipeline for provider pages.

This module orchestrates the whole "check updates" flow:
1) Fetch provider pages HTML (concurrently, with a capped parallelism).
2) Parse rendered HTML into normalized post entities.
3) Compare parsed posts with existing DB records by content hash.
4) Persist only unseen posts and return them grouped by city.

Design notes:
- Network/browser work is concurrent because it is the slowest part.
- Database persistence is done in one shared async session afterward.
- Every city is isolated: failure in one city does not stop others.
"""
import asyncio
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

import app.settings as settings
from app.db.queries import (
    create_provider_page_posts,
    delete_provider_page_posts_exceeding_limit,
    get_latest_provider_page_post,
    get_provider_page_posts_by_hashes,
)
from app.db.session import SessionLocal
from app.page_parser.parse import parse_page_html_by_city
from app.page_registry import PROVIDER_PAGE_REGISTRY
from app.schemas.parse_entities import (
    ProviderPageError,
    ProviderPageErrorCode,
    ProviderPageParseResponse,
    ProviderPagePost,
)
from app.utils.fetch_page_html import FetchServiceError, fetch_page_html
from app.utils.hashing import hash_content

PARSED_POSTS_LIMIT = 5
RETAINED_POSTS_LIMIT = 10


async def _persist_new_posts(
    db: AsyncSession, parsed_posts: list[ProviderPagePost]
) -> list[ProviderPagePost]:
    """
    Filter parsed posts against DB hashes and persist only unseen items.

    Args:
        db: Active SQLAlchemy async session.
        parsed_posts: Parsed posts for one provider/city page.

    Returns:
        List of posts that were newly inserted into the database.
    """
    # Nothing parsed for this city/provider page.
    if not parsed_posts:
        return []

    # Recompute hash from content to keep dedupe logic deterministic even if
    # caller passed inconsistent hashes.
    posts_with_hashes = []
    for post in parsed_posts:
        posts_with_hashes.append(
            post.model_copy(
                update={"content_hash": hash_content(post.content)}
            )
        )

    # All posts in this list belong to one provider/city page, so first item
    # is enough to provide provider and city for DB filtering.
    sample_post = parsed_posts[0]
    latest_saved_post = await get_latest_provider_page_post(
        db=db,
        provider=sample_post.provider,
        city=sample_post.city.value,
    )
    db_has_posts = latest_saved_post is not None
    parsed_hashes = [post.content_hash for post in posts_with_hashes]
    saved_hashes: set[str] = set()
    if db_has_posts:
        saved_posts = await get_provider_page_posts_by_hashes(
            db=db,
            provider=sample_post.provider,
            city=sample_post.city.value,
            content_hashes=parsed_hashes,
        )
        saved_hashes = {post.content_hash for post in saved_posts}

    # Keep parser order, dedupe within a single parser run by hash, and:
    # - if DB is empty: return/save all parsed posts
    # - else: return/save only hashes absent in DB
    response_posts: list[ProviderPagePost] = []
    seen_new_hashes: set[str] = set()
    for post in posts_with_hashes:
        if post.content_hash in seen_new_hashes:
            continue
        seen_new_hashes.add(post.content_hash)
        if db_has_posts and post.content_hash in saved_hashes:
            continue
        response_posts.append(post)

    # Persist only when there is at least one new record.
    if response_posts:
        await create_provider_page_posts(
            db=db, provider_page_posts=response_posts
        )
        # Run retention cleanup only after successful insert commit:
        # keep only the latest N posts for this provider/city.
        await delete_provider_page_posts_exceeding_limit(
            db=db,
            provider=sample_post.provider,
            city=sample_post.city.value,
            keep_limit=RETAINED_POSTS_LIMIT,
        )

    return response_posts


def _city_error(
    code: ProviderPageErrorCode,
) -> ProviderPageError:
    messages = {
        ProviderPageErrorCode.TARGET_SITE_UNAVAILABLE: (
            "Запрашиваемый сайт недоступен. Попробуйте позже или "
            "обратитесь к разработчику данного сервиса."
        ),
        ProviderPageErrorCode.PARSING_FAILED: (
            "Ошибка при парсинге данных. Попробуйте позже или "
            "обратитесь к разработчику данного сервиса."
        ),
    }
    return ProviderPageError(code=code, message=messages[code])


async def check_updates() -> dict[str, ProviderPageParseResponse]:
    """
    Check every configured provider page and persist only new posts.

    Returns:
        Dict where key is city name and value is city parse result.
    """
    # Final response payload grouped by city display name.
    results: dict[str, ProviderPageParseResponse] = {}

    # Limits concurrent browser sessions and protects local resources.
    semaphore = asyncio.Semaphore(settings.FETCH_CONCURRENCY_LIMIT)

    async def fetch_and_parse(city, provider_page):
        """Fetch one city page and parse it into normalized posts."""
        city_name = city.value

        try:
            # Semaphore is scoped to slow I/O + browser execution block.
            async with semaphore:
                html = await fetch_page_html(str(provider_page.url))
                parse_response = parse_page_html_by_city(provider_page, html)
                parsed_posts = (parse_response.posts or [])[
                    :PARSED_POSTS_LIMIT
                ]
                print(f"Parsed {city_name}: {len(parsed_posts)} posts")
                return city_name, parsed_posts, []
        except FetchServiceError:
            return city_name, [], [
                _city_error(ProviderPageErrorCode.TARGET_SITE_UNAVAILABLE)
            ]
        except Exception:
            return city_name, [], [
                _city_error(ProviderPageErrorCode.PARSING_FAILED)
            ]

    # Materialize registry items once to preserve deterministic iteration order
    # and allow zipped result mapping after gather().
    city_pages = list(PROVIDER_PAGE_REGISTRY.items())

    # Run fetch+parse tasks concurrently.
    parsed_results = await asyncio.gather(
        *[
            fetch_and_parse(city, provider_page)
            for city, provider_page in city_pages
        ],
        return_exceptions=True,
    )

    # Persist phase: sequential DB writes in one session.
    async with SessionLocal() as db:
        for (city, provider_page), parse_result in zip(
            city_pages, parsed_results, strict=False
        ):
            city_name = city.value

            # Defensive fallback in case coroutine crashes unexpectedly.
            if isinstance(parse_result, Exception):
                print(
                    f"Update check failed for {city_name}: {parse_result}"
                )
                results[city_name] = ProviderPageParseResponse(
                    url=provider_page.url,
                    provider=provider_page.provider,
                    city=city,
                    parse_date=datetime.now(),
                    parse_status="error",
                    posts=[],
                    errors=[_city_error(ProviderPageErrorCode.PARSING_FAILED)]
                )
                continue

            # Successful fetch+parse result payload.
            _city_name, parsed_posts, errors = parse_result
            if errors:
                results[city_name] = ProviderPageParseResponse(
                    url=provider_page.url,
                    provider=provider_page.provider,
                    city=city,
                    parse_date=datetime.now(),
                    parse_status="error",
                    posts=[],
                    errors=errors,
                )
                continue

            try:
                new_posts = await _persist_new_posts(
                    db=db, parsed_posts=parsed_posts
                )
                results[city_name] = ProviderPageParseResponse(
                    url=provider_page.url,
                    provider=provider_page.provider,
                    city=city,
                    parse_date=datetime.now(),
                    parse_status="success",
                    posts=new_posts,
                    errors=[],
                )
            except Exception as exc:
                print(f"Persist failed for {city_name}: {exc}")
                results[city_name] = ProviderPageParseResponse(
                    url=provider_page.url,
                    provider=provider_page.provider,
                    city=city,
                    parse_date=datetime.now(),
                    parse_status="error",
                    posts=[],
                    errors=[_city_error(ProviderPageErrorCode.PARSING_FAILED)]
                )

    return results
