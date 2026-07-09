"""
HTML parse strategies for provider pages.

This module converts provider-specific HTML blocks into normalized
`ProviderPagePost` entities used by the update checker pipeline.
"""

from abc import ABC
from datetime import datetime
from urllib.parse import urljoin

import dateparser
from bs4 import BeautifulSoup
from bs4.element import Tag
from normality import collapse_spaces

import app.settings as settings
from app.page_registry import get_provider_by_city
from app.schemas.parse_entities import AvailableCities, ProviderPagePost
from app.utils.hashing import hash_content
from app.utils.urls import convert_to_pydantic_url

# Selectors for data extraction from Rostelecom page
ROSTELECOM_SELECTORS = {
    "article": "article.rtk-event-b2b__wrapper",
    "date": ".rtk-event-b2b__created",
    "content": "a.rtk-event-b2b__title-link",
    "url": "a.rtk-event-b2b__title-link",
}

# Selectors for data extraction from Rostelecom page
TELPLUS_SELECTORS = {
    "article": "main.news-page .row > div[id^='bx_']",
    "date": "a.news-card .news-card__foo-item:first-child > span",
    "content": "a.news-card .news-card__info-title > span",
    "url": "a.news-card[href]",
}

# Selectors for data extraction from Insis page
INSIS_SELECTORS = {
    "article": "section div:has(> div > a[href^='/news/'])",
    "date": None,
    "content": "a[href^='/news/'] > span",
    "url": "a[href^='/news/']",
}


class BaseParseStrategy(ABC):
    """
    Base parser for provider page articles.

    Subclasses define provider metadata and CSS selectors. Shared parsing
    logic (date/content/url extraction and post assembly) lives here.
    """

    provider: str
    article_selector: str
    date_selector: str
    content_selector: str
    url_selector: str

    def __init__(self, city: str, html: str, base_url: str):
        """Store parse context for a single provider city page."""
        self.city = city
        self.html = html
        self.base_url = base_url

    def parse_posts(
        self,
    ):
        """
        Parse provider page HTML and return normalized posts.

        Returns:
            List of parsed posts, capped by `settings.MAX_PARSED_POSTS`.
        """
        soup = BeautifulSoup(self.html, "html.parser")
        posts = []

        # Parse only the latest N entries from page order.
        for article in soup.select(self.article_selector)[
            : settings.MAX_PARSED_POSTS
        ]:
            content = self.parse_content(article)
            # Skip entries without meaningful text content.
            if not content:
                continue

            posts.append(
                ProviderPagePost(
                    provider=self.provider,
                    city=self.city,
                    content=content,
                    content_hash=hash_content(content),
                    post_date=self.parse_date(article),
                    post_url=self.parse_url(article),
                )
            )

        return posts

    def parse_date(self, article: Tag) -> datetime | None:
        """Extract and normalize post date."""
        if self.date_selector is None:
            return None
        date_selector = article.select_one(self.date_selector)
        if date_selector is None:
            return None
        raw_date = date_selector.get_text(" ", strip=True)
        return dateparser.parse(raw_date, languages=["ru"])

    def parse_content(self, article: Tag) -> str | None:
        """Extract and normalize post content."""
        if self.content_selector is None:
            return None
        content_selector = article.select_one(self.content_selector)
        if content_selector is None:
            return None

        raw_content = content_selector.get_text(" ", strip=True)
        content = collapse_spaces(raw_content)
        if not content:
            return None
        return content

    def parse_url(self, article: Tag) -> str | None:
        """Extract post url."""
        if self.url_selector is None:
            return None
        url_selector = article.select_one(self.url_selector)
        if url_selector is None:
            return None
        href = url_selector.get("href")
        if not href:
            return None
        return convert_to_pydantic_url(urljoin(self.base_url, href))


class RostelecomParseStrategy(BaseParseStrategy):
    """Rostelecom-specific selector mapping."""

    provider = "Ростелеком"
    article_selector = ROSTELECOM_SELECTORS["article"]
    date_selector = ROSTELECOM_SELECTORS["date"]
    content_selector = ROSTELECOM_SELECTORS["content"]
    url_selector = ROSTELECOM_SELECTORS["url"]


class TelplusParseStrategy(BaseParseStrategy):
    """Telplus-specific selector mapping."""

    provider = "Телплюс"
    article_selector = TELPLUS_SELECTORS["article"]
    date_selector = TELPLUS_SELECTORS["date"]
    content_selector = TELPLUS_SELECTORS["content"]
    url_selector = TELPLUS_SELECTORS["url"]


class InsisParseStrategy(BaseParseStrategy):
    """Insis-specific selector mapping."""

    provider = "Инсис"
    article_selector = INSIS_SELECTORS["article"]
    date_selector = INSIS_SELECTORS["date"]
    content_selector = INSIS_SELECTORS["content"]
    url_selector = INSIS_SELECTORS["url"]


PARSE_STRATEGIES = {
    "Ростелеком": RostelecomParseStrategy,
    "Телплюс": TelplusParseStrategy,
    "Инсис": InsisParseStrategy,
}


def get_parse_strategy_by_city(city: AvailableCities):
    """Resolve parsing strategy class by city provider."""
    return PARSE_STRATEGIES.get(get_provider_by_city(city))
