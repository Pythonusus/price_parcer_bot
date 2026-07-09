"""Environment-backed configuration for Telegram bot process.

This module is imported early by runtime modules (`bot.py`, `notifier.py`).
At import time we load variables from `.env` via `python-dotenv`, then expose
typed constants used by the rest of the app.
"""

import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# Load .env into process environment (safe no-op if file is missing).
load_dotenv()

# Telegram bot token issued by @BotFather.
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
# Base URL for backend API; trailing slash is removed for safe URL joining.
BACKEND_API_BASE_URL = os.getenv(
    "BACKEND_API_BASE_URL", "http://localhost:8200"
).rstrip("/")
# Daily schedule for automatic checks (Moscow time by default).
TG_DAILY_CHECK_HOUR = int(os.getenv("TG_DAILY_CHECK_HOUR", "8"))
TG_DAILY_CHECK_MINUTE = int(os.getenv("TG_DAILY_CHECK_MINUTE", "0"))
TG_SCHEDULE_TIMEZONE = os.getenv("TG_SCHEDULE_TIMEZONE", "Europe/Moscow")
# Timeout for backend HTTP requests in seconds.
TG_REQUEST_TIMEOUT_SECONDS = int(
    os.getenv("TG_REQUEST_TIMEOUT_SECONDS", "30")
)
# Dedicated timeout for long-running update checks endpoint.
TG_UPDATES_REQUEST_TIMEOUT_SECONDS = int(
    os.getenv(
        "TG_UPDATES_REQUEST_TIMEOUT_SECONDS",
        "300",
    )
)
TG_AUTO_CHECK_STATUS_MESSAGES_ENABLED = (
    os.getenv("TG_AUTO_CHECK_STATUS_MESSAGES_ENABLED", "false").lower()
    == "true"
)


def _parse_chat_ids(raw_chat_ids: str) -> tuple[int, ...]:
    """Parse comma-separated chat IDs into immutable integer tuple.

    Example input:
        "123456789,-1009876543210"

    Returns:
        Tuple of integers usable for chat access control + notifications.
    """
    chat_ids: list[int] = []
    for raw_chat_id in raw_chat_ids.split(","):
        # Support optional spaces around commas.
        value = raw_chat_id.strip()
        if not value:
            continue
        try:
            chat_ids.append(int(value))
        except ValueError as exc:
            # Raise readable config error instead of cryptic int() traceback.
            raise RuntimeError(
                "TG_ALLOWED_CHAT_IDS must contain only integers separated by "
                "commas."
            ) from exc
    return tuple(chat_ids)


# Allowed recipient chats and command callers.
TG_ALLOWED_CHAT_IDS = _parse_chat_ids(os.getenv("TG_ALLOWED_CHAT_IDS", ""))


def validate_settings() -> None:
    """Validate required configuration before bot startup.

    Raises:
        RuntimeError: If required env values are missing or invalid.
    """
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not set. Configure it in .env file."
        )
    if not TG_ALLOWED_CHAT_IDS:
        raise RuntimeError(
            "TG_ALLOWED_CHAT_IDS is not set. Add comma-separated chat IDs "
            "in .env file."
        )
    if not (0 <= TG_DAILY_CHECK_HOUR <= 23):
        raise RuntimeError(
            "TG_DAILY_CHECK_HOUR must be between 0 and 23."
        )
    if not (0 <= TG_DAILY_CHECK_MINUTE <= 59):
        raise RuntimeError(
            "TG_DAILY_CHECK_MINUTE must be between 0 and 59."
        )
    if TG_REQUEST_TIMEOUT_SECONDS <= 0:
        raise RuntimeError(
            "TG_REQUEST_TIMEOUT_SECONDS must be greater than 0."
        )
    if TG_UPDATES_REQUEST_TIMEOUT_SECONDS <= 0:
        raise RuntimeError(
            "TG_UPDATES_REQUEST_TIMEOUT_SECONDS must be greater than 0."
        )
    try:
        ZoneInfo(TG_SCHEDULE_TIMEZONE)
    except Exception as exc:
        raise RuntimeError(
            "TG_SCHEDULE_TIMEZONE is invalid. Use an IANA timezone name, "
            "for example Europe/Moscow."
        ) from exc
