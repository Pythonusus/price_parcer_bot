"""HTTP client and DTOs for reading parser backend updates.

This module has one main job: hide backend JSON details from the rest of
the bot. Instead of passing raw dictionaries around the app, it converts API
responses into strongly-typed dataclasses (`ParsedPost` and `CityUpdate`).
"""

from dataclasses import dataclass
from datetime import datetime

import requests


@dataclass(slots=True)
class ParsedPost:
    """Single normalized post parsed by backend.

    Attributes:
        provider: Provider name (e.g., ISP brand) that published the post.
        city: City to which the post belongs.
        content: Text body of the parsed post.
        post_date: Optional source date from backend; may be missing.
        post_url: Optional source URL for opening the original post.
    """

    provider: str
    city: str
    content: str
    post_date: str | None
    post_url: str | None


@dataclass(slots=True)
class CityUpdate:
    """Normalized backend result for one city.

    Attributes:
        city: City key from backend response.
        provider: Provider serving this city.
        posts: Newly detected posts for this city.
        parse_status: Backend parser status string (e.g., "ok" / "error").
        errors: Raw parser errors as returned by backend.
    """

    city: str
    provider: str
    posts: list[ParsedPost]
    parse_status: str
    errors: list[dict]


class BackendClient:
    """Thin synchronous client for parser backend endpoints.

    The class intentionally uses `requests` and plain methods because the bot
    itself is synchronous (TeleBot long-polling + worker thread). Keeping the
    same sync model avoids async complexity for now.
    """

    def __init__(
        self,
        base_url: str,
        timeout_seconds: int,
        updates_timeout_seconds: int | None = None,
    ):
        """Store backend location and request timeout settings."""
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.updates_timeout_seconds = (
            updates_timeout_seconds or timeout_seconds
        )

    def fetch_updates(self) -> dict[str, CityUpdate]:
        """Fetch incremental updates used for periodic notifications."""
        payload = self._post_json(
            "/api/provider_page_updates",
            timeout_seconds=self.updates_timeout_seconds,
        )
        return self._normalize_updates(payload)

    def fetch_latest_posts(self) -> dict[str, CityUpdate]:
        """Fetch latest known posts snapshot (used by `/cities` command)."""
        payload = self._get_json("/api/latest_posts")
        return self._normalize_updates(payload)

    def get_city_providers(self) -> list[tuple[str, str]]:
        """Return sorted (city, provider) pairs from `/api/cities` endpoint."""
        payload = self._get_json("/api/cities")
        city_providers = [
            (str(city).strip(), str(provider).strip())
            for city, provider in payload.items()
        ]
        return sorted(
            city_providers, key=lambda city_provider: city_provider[0].lower()
        )

    def _get_json(
        self, path: str, timeout_seconds: int | None = None
    ) -> dict:
        """Perform GET request and return decoded JSON body.

        Raises:
            requests.HTTPError: If backend returns non-2xx status.
            requests.RequestException: For network/timeout/connection errors.
        """
        response = requests.get(
            f"{self.base_url}{path}",
            timeout=timeout_seconds or self.timeout_seconds,
        )
        response.raise_for_status()
        return response.json()

    def _post_json(
        self, path: str, timeout_seconds: int | None = None
    ) -> dict:
        """Perform POST request and return decoded JSON body.

        Raises:
            requests.HTTPError: If backend returns non-2xx status.
            requests.RequestException: For network/timeout/connection errors.
        """
        response = requests.post(
            f"{self.base_url}{path}",
            timeout=timeout_seconds or self.timeout_seconds,
        )
        response.raise_for_status()
        return response.json()

    def _normalize_updates(self, payload: dict) -> dict[str, CityUpdate]:
        """Convert raw backend response into typed city updates.

        Backend returns nested dict/list structures. Here we map those
        structures into dataclass instances so downstream code can rely on
        attributes and type hints instead of string-based dict access.
        """
        normalized: dict[str, CityUpdate] = {}
        for city, raw_value in payload.items():
            # Build strongly-typed post objects from backend "posts" list.
            posts = [
                ParsedPost(
                    provider=post["provider"],
                    city=post["city"],
                    content=post["content"],
                    post_date=post.get("post_date"),
                    post_url=post.get("post_url"),
                )
                for post in raw_value.get("posts", [])
            ]
            normalized[city] = CityUpdate(
                city=city,
                provider=str(raw_value.get("provider", "")).strip(),
                posts=posts,
                # If backend omitted status for some reason, treat as error.
                parse_status=raw_value.get("parse_status", "error"),
                errors=raw_value.get("errors", []),
            )
        return normalized


def format_post_message(post: ParsedPost) -> str:
    """Convert one `ParsedPost` into readable Telegram message text.

    Notes:
    - Telegram text messages have max length; we defensively truncate content.
    - If backend does not provide date, we show current date as fallback.
    """
    # Fall back to "today" if backend did not send explicit post date.
    date_part = post.post_date or datetime.now().strftime("%d-%m-%Y")
    message_lines = [
        f"Provider: {post.provider}",
        f"City: {post.city}",
        f"Date: {date_part}",
        # Keep message safe under Telegram limits and chat readability.
        f"Text: {post.content[:1000]}",
    ]
    if post.post_url:
        message_lines.append(f"URL: {post.post_url}")
    return "\n".join(message_lines)
