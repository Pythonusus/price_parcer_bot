import asyncio

from app.utils.fetch_page_html import fetch_page_html


def test_fetch_page_html_live_pages():
    url = "https://archangelsk.rt.ru/b2b/events"

    html = asyncio.run(fetch_page_html(url))

    normalized_html = html.lower()
    print(normalized_html)

    assert html.strip()
    assert "<html" in normalized_html
