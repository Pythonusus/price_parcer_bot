import asyncio
from contextlib import suppress

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright
from undetected_playwright import stealth_async


class FetchServiceError(Exception):
    """Raised when page HTML fetching fails."""


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


async def fetch_page_html(
    url: str,
    timeout_ms: int = 300_000,
) -> str:
    """
    Fetch and return fully rendered HTML for any valid URL.

    Args:
        url: Absolute URL to fetch.
        timeout_ms: Navigation timeout in milliseconds.

    Returns:
        The rendered HTML source of the page.

    Raises:
        FetchServiceError: If fetching times out or fails.
    """
    browser = None
    context = None
    page = None

    try:
        async with async_playwright() as pw:
            # Launch browser with anti-detection settings
            browser = await pw.chromium.launch(
                headless=True,
                channel="chromium",
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-accelerated-2d-canvas",
                    "--disable-gpu",
                ],
            )

            # Create context with realistic settings
            context = await browser.new_context(
                user_agent=DEFAULT_USER_AGENT,
                viewport={"width": 1920, "height": 1080},
                locale="ru-RU",
                timezone_id="Europe/Moscow",
                device_scale_factor=1,
                has_touch=False,
                is_mobile=False,
            )

            # Apply stealth to context
            await stealth_async(context)

            # Create page
            page = await context.new_page()

            # Wait a bit for page to initialize
            await asyncio.sleep(1)

            # Navigate with longer timeout
            response = await page.goto(
                url,
                wait_until="networkidle",
                timeout=timeout_ms,
            )

            if response and response.status >= 400:
                raise FetchServiceError(f"HTTP {response.status} for {url}")

            # Wait for any challenge to resolve (with progressive waiting)
            await asyncio.sleep(5)  # Initial wait

            # Return rendered HTML
            return await page.content()

    except PlaywrightError as exc:
        raise FetchServiceError(f"Playwright error for {url}: {exc}") from exc
    except Exception as exc:
        raise FetchServiceError(f"Error fetching {url}: {exc}") from exc
    finally:
        # Proper cleanup order: page -> context -> browser
        if page is not None:
            with suppress(Exception):
                await page.close()

        if context is not None:
            with suppress(Exception):
                # Don't try to close if already closed
                try:
                    await context.close()
                except Exception:
                    pass

        if browser is not None:
            with suppress(Exception):
                try:
                    await browser.close()
                except Exception:
                    pass
