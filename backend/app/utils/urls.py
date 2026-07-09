"""
URL helpers.
"""

from pydantic import HttpUrl, TypeAdapter

_HTTP_URL_ADAPTER = TypeAdapter(HttpUrl)


def convert_to_pydantic_url(url: str) -> HttpUrl:
    """Validate and convert string URLs to HttpUrl using Pydantic."""
    return _HTTP_URL_ADAPTER.validate_python(url)
