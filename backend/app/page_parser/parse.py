"""
Parse posts from HTML using BeautifulSoup.
"""

from datetime import datetime

from app.page_parser.parse_strategies import PARSE_STRATEGIES
from app.schemas.parse_entities import ProviderPage, ProviderPageParseResponse


def parse_page_html_by_city(
    page: ProviderPage, html: str
) -> ProviderPageParseResponse:
    # Get parse strategy
    parse_strategy = PARSE_STRATEGIES.get(page.provider)
    # Init parser
    parser = parse_strategy(page.city, html, str(page.base_url))
    # Parse posts
    posts = parser.parse_posts()
    # Return response
    return ProviderPageParseResponse(
        url=page.url,
        provider=page.provider,
        city=page.city,
        parse_date=datetime.now(),
        parse_status="success",
        posts=posts,
    )
