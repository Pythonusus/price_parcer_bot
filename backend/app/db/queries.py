from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ProviderPagePostModel
from app.schemas.parse_entities import ProviderPagePost


async def create_provider_page_posts(
    db: AsyncSession, provider_page_posts: list[ProviderPagePost]
) -> None:
    """Create a batch of provider page posts in a single transaction.

    Args:
        db: Active SQLAlchemy async session.
        provider_page_posts: Parsed posts to insert.

    Raises:
        Exception: Re-raises any database/validation exception after rollback.
    """
    try:
        # Stage all posts in the current session/transaction.
        for post in provider_page_posts:
            db_post = ProviderPagePostModel(
                provider=post.provider,
                city=post.city,
                content=post.content,
                content_hash=post.content_hash,
                post_date=post.post_date,
                post_url=str(post.post_url) if post.post_url else None,
            )
            db.add(db_post)

        # Commit once after all posts are added.
        await db.commit()
    except Exception:
        # Rolls back the transaction if any error occurs.
        await db.rollback()
        print("Error creating provider page posts")
        raise


async def get_provider_page_posts(
    db: AsyncSession, provider: str, city: str, limit: int = 10
) -> list[ProviderPagePostModel]:
    """Get the latest provider page posts for a given provider and city.

        Args:
            db: Active SQLAlchemy async session.
            provider: Provider name.
            city: City name.
            limit: Maximum number of posts to return.
        """
    stmt = (
        select(ProviderPagePostModel)
        .where(
            ProviderPagePostModel.provider == provider,
            ProviderPagePostModel.city == city,
        )
        .order_by(ProviderPagePostModel.id.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_latest_provider_page_post(
    db: AsyncSession, provider: str, city: str
) -> ProviderPagePostModel | None:
    """Get the most recently stored provider page post for a provider/city."""
    stmt = (
        select(ProviderPagePostModel)
        .where(
            ProviderPagePostModel.provider == provider,
            ProviderPagePostModel.city == city,
        )
        .order_by(ProviderPagePostModel.id.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    return result.scalars().first()


async def get_latest_provider_page_posts_by_city(
    db: AsyncSession,
) -> list[ProviderPagePostModel]:
    """Get one most recently stored post for each city in DB."""
    latest_ids_subquery = (
        select(
            ProviderPagePostModel.city.label("city"),
            func.max(ProviderPagePostModel.id).label("max_id"),
        )
        .group_by(ProviderPagePostModel.city)
        .subquery()
    )
    stmt = (
        select(ProviderPagePostModel)
        .join(
            latest_ids_subquery,
            ProviderPagePostModel.id == latest_ids_subquery.c.max_id,
        )
        .order_by(ProviderPagePostModel.city.asc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_provider_page_posts_by_hashes(
    db: AsyncSession, provider: str, city: str, content_hashes: list[str]
) -> list[ProviderPagePostModel]:
    """Get provider page posts by provider/city/content hash values.

    Args:
        db: Active SQLAlchemy async session.
        provider: Provider name.
        city: City name.
        content_hashes: Post content hash values to match.
    """
    if not content_hashes:
        return []

    stmt = select(ProviderPagePostModel).where(
        ProviderPagePostModel.provider == provider,
        ProviderPagePostModel.city == city,
        ProviderPagePostModel.content_hash.in_(content_hashes),
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def delete_provider_page_posts_exceeding_limit(
    db: AsyncSession, provider: str, city: str, keep_limit: int
) -> int:
    """Delete oldest provider page posts, keeping only latest N records.

    Args:
        db: Active SQLAlchemy async session.
        provider: Provider name.
        city: City name.
        keep_limit: Number of newest posts to keep.

    Returns:
        Number of deleted rows.
    """
    if keep_limit < 0:
        raise ValueError("keep_limit must be non-negative")

    try:
        ids_to_delete_subquery = (
            select(ProviderPagePostModel.id)
            .where(
                ProviderPagePostModel.provider == provider,
                ProviderPagePostModel.city == city,
            )
            .order_by(ProviderPagePostModel.id.desc())
            .offset(keep_limit)
            .subquery()
        )
        stmt = delete(ProviderPagePostModel).where(
            ProviderPagePostModel.id.in_(
                select(ids_to_delete_subquery.c.id)
            )
        )
        result = await db.execute(stmt)
        await db.commit()
        return result.rowcount or 0
    except Exception:
        await db.rollback()
        print("Error deleting exceeded provider page posts")
        raise


async def delete_all_provider_page_posts(db: AsyncSession) -> int:
    """Delete all provider page posts from DB.

    Returns:
        Number of deleted rows.
    """
    try:
        stmt = delete(ProviderPagePostModel)
        result = await db.execute(stmt)
        await db.commit()
        return result.rowcount or 0
    except Exception:
        await db.rollback()
        print("Error deleting all provider page posts")
        raise
