"""Telegram bot wiring: startup, command handlers, and polling loop.

This file is the runtime "composition root":
- it creates `telebot.TeleBot` instance with your bot token,
- it connects helper services (`BackendClient`, `NotificationService`),
- it registers command handlers via decorators,
- and starts long polling (`infinity_polling`) to receive Telegram updates.

High-level execution order:
1. `main.py` calls `run_bot()`.
2. Settings are validated to fail fast on missing env vars.
3. Bot + services are constructed.
4. A background thread starts periodic backend checks.
5. Command handlers are registered.
6. Main thread enters polling loop and processes incoming messages.
"""

from threading import Event, Thread
from typing import Callable

import telebot
from telebot import apihelper
from telebot.types import Message

from app.backend_client import BackendClient, format_post_message
from app.notifier import (
    UPDATES_STARTED_MESSAGE,
    NotificationService,
)
from app.settings import (
    BACKEND_API_BASE_URL,
    TELEGRAM_BOT_TOKEN,
    TG_ALLOWED_CHAT_IDS,
    TG_AUTO_CHECK_STATUS_MESSAGES_ENABLED,
    TG_DAILY_CHECK_HOUR,
    TG_DAILY_CHECK_MINUTE,
    TG_REQUEST_TIMEOUT_SECONDS,
    TG_SCHEDULE_TIMEZONE,
    TG_UPDATES_REQUEST_TIMEOUT_SECONDS,
    validate_settings,
)

HELP_TEXT = (
    "Доступные команды:\n"
    "/start - начать работу с ботом\n"
    "/cities - показать какие города есть в базе\n"
    "/check_updates - запустить проверку обновлений\n"
    "/check_latest_posts - показать последние сохраненные новости\n"
    "/help - показать эту подсказку"
)
TG_MESSAGE_LIMIT = 4096


def run_bot() -> None:
    """Create dependencies, start worker thread, then start TeleBot polling.

    TeleBot model in this project:
    - Main thread: receives user commands from Telegram and runs handlers.
    - Worker thread: periodically asks backend for updates and pushes messages.

    `stop_event` is used to ask the worker thread to stop when polling exits.
    """
    # Validate required env configuration before touching Telegram API.
    validate_settings()
    # Central TeleBot object; all send/reply operations go through it.
    bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)

    # Backend client performs HTTP calls to parser service endpoints.
    backend_client = BackendClient(
        base_url=BACKEND_API_BASE_URL,
        timeout_seconds=TG_REQUEST_TIMEOUT_SECONDS,
        updates_timeout_seconds=TG_UPDATES_REQUEST_TIMEOUT_SECONDS,
    )
    # Notification service contains periodic checking + message fan-out logic.
    notifier = NotificationService(
        backend_client=backend_client,
        chat_ids=TG_ALLOWED_CHAT_IDS,
        # We pass bot.send_message as callback to decouple service from TeleBot.
        send_message=lambda chat_id, text: bot.send_message(chat_id, text),
        daily_check_hour=TG_DAILY_CHECK_HOUR,
        daily_check_minute=TG_DAILY_CHECK_MINUTE,
        schedule_timezone=TG_SCHEDULE_TIMEZONE,
        auto_check_status_messages_enabled=(
            TG_AUTO_CHECK_STATUS_MESSAGES_ENABLED
        ),
    )

    # Make Telegram API calls more resilient to transient network hiccups.
    # This reduces noisy ReadTimeout exceptions during long polling.
    apihelper.RETRY_ON_ERROR = True
    apihelper.RETRY_TIMEOUT = 2
    apihelper.MAX_RETRIES = 5

    # Event flag shared with worker thread for graceful shutdown.
    stop_event = Event()
    # Worker thread performs autonomous periodic checks in background.
    worker = Thread(
        target=notifier.run_periodic, args=(stop_event,), daemon=True
    )
    worker.start()
    # Register all /command handlers after dependencies are ready.
    _register_handlers(
        bot=bot,
        backend_client=backend_client,
        notifier=notifier,
    )

    try:
        # Long polling keeps connection to Telegram and dispatches updates.
        # `skip_pending=True` ignores old queued updates from bot downtime.
        bot.infinity_polling(
            skip_pending=True,
            timeout=30,
            long_polling_timeout=20,
        )
    finally:
        # Ensure periodic worker exits even if polling loop stops with error.
        stop_event.set()


def _register_handlers(
    bot: telebot.TeleBot,
    backend_client: BackendClient,
    notifier: NotificationService,
) -> None:
    """Register all Telegram command handlers on provided bot instance.

    TeleBot handler registration works via decorators:
    - `@bot.message_handler(commands=["help"])` means:
      "run this function whenever message starts with /help".
    - Handler functions receive a `Message` object with metadata (chat id,
      sender, text, etc).
    """
    # Convert tuple to set once for O(1) membership checks.
    allowed_chat_ids = set(TG_ALLOWED_CHAT_IDS)

    def _is_allowed(chat_id: int) -> bool:
        """Return True if chat is explicitly allowed in env config."""
        return chat_id in allowed_chat_ids

    _register_start_handler(bot)
    _register_cities_handler(bot, backend_client, is_allowed=_is_allowed)
    _register_check_updates_handler(bot, notifier, is_allowed=_is_allowed)
    _register_check_latest_posts_handler(
        bot,
        backend_client,
        is_allowed=_is_allowed,
    )
    _register_help_handler(bot)


def _ensure_allowed_chat(
    bot: telebot.TeleBot,
    message: Message,
    is_allowed: Callable[[int], bool],
) -> bool:
    """Return True when current chat can use bot commands."""
    if not is_allowed(message.chat.id):
        bot.reply_to(message, "This chat is not allowed.")
        return False
    return True


def _register_start_handler(bot: telebot.TeleBot) -> None:
    @bot.message_handler(commands=["start"])
    def handle_start(message: Message) -> None:
        """Send onboarding text explaining available commands."""
        bot.send_message(
            message.chat.id,
            text=(
                "Привет! Я твой бот-помощник для сбора новостей от "
                "провайдеров. Напиши /help, чтобы увидеть команды."
            ),
        )


def _register_cities_handler(
    bot: telebot.TeleBot,
    backend_client: BackendClient,
    is_allowed: Callable[[int], bool],
) -> None:
    @bot.message_handler(commands=["cities"])
    def handle_cities(message: Message) -> None:
        """Show list of known city/provider pairs from backend snapshot."""
        if not _ensure_allowed_chat(bot, message, is_allowed):
            return

        try:
            # Calls backend `/api/cities` and returns city/provider pairs.
            city_providers = backend_client.get_city_providers()
        except Exception:
            # Keep error visible to user who triggered command.
            bot.reply_to(message, "Не удалось загрузить города")
            return

        if not city_providers:
            bot.reply_to(message, "В базе нет доступных городов.")
            return

        bot.reply_to(
            message,
            "Города и провайдеры для проверки новостей:\n"
            + "\n".join(
                f"- {city} — {provider}"
                for city, provider in city_providers
            ),
        )


def _register_check_updates_handler(
    bot: telebot.TeleBot,
    notifier: NotificationService,
    is_allowed: Callable[[int], bool],
) -> None:
    @bot.message_handler(commands=["check_updates"])
    def handle_check_updates(message: Message) -> None:
        """Manually trigger update check and return summary to requester."""
        if not _ensure_allowed_chat(bot, message, is_allowed):
            return

        bot.reply_to(
            message,
            UPDATES_STARTED_MESSAGE,
        )

        # This call is lock-protected; concurrent runs are prevented.
        summary = notifier.check_and_notify(requester_chat_id=message.chat.id)
        if summary == "Update check is already running.":
            bot.reply_to(message, summary)


def _compose_latest_posts_report(latest_posts_by_city: dict) -> str | None:
    """Compose one reply body constrained by Telegram message length."""
    report_chunks: list[str] = []
    for city in sorted(latest_posts_by_city.keys()):
        city_update = latest_posts_by_city[city]
        if city_update.posts:
            for post in city_update.posts:
                report_chunks.append(format_post_message(post))
            continue

        provider = city_update.provider or "неизвестный провайдер"
        report_chunks.append(f"{city} - {provider}: нет последних постов")

    if not report_chunks:
        return None

    report_header = "Последние новости по каждому городу:\n\n"
    report_body_parts: list[str] = []
    omitted_posts = 0
    for report_chunk in report_chunks:
        next_body = "\n\n".join([*report_body_parts, report_chunk])
        if len(report_header) + len(next_body) > TG_MESSAGE_LIMIT:
            omitted_posts += 1
            continue
        report_body_parts.append(report_chunk)

    if omitted_posts > 0:
        report_body_parts.append(
            f"... и еще {omitted_posts} пост(ов), которые не поместились в "
            "одно сообщение."
        )
    return report_header + "\n\n".join(report_body_parts)


def _register_check_latest_posts_handler(
    bot: telebot.TeleBot,
    backend_client: BackendClient,
    is_allowed: Callable[[int], bool],
) -> None:
    @bot.message_handler(commands=["check_latest_posts"])
    def handle_check_latest_posts(message: Message) -> None:
        """Fetch latest posts already saved in backend DB and show them."""
        if not _ensure_allowed_chat(bot, message, is_allowed):
            return

        try:
            latest_posts_by_city = backend_client.fetch_latest_posts()
        except Exception:
            bot.reply_to(message, "Не удалось загрузить новости из базы данных")
            return

        report_message = _compose_latest_posts_report(latest_posts_by_city)
        if report_message is None:
            bot.reply_to(message, "В базе нет сохраненных новостей.")
            return

        bot.reply_to(message, report_message)


def _register_help_handler(bot: telebot.TeleBot) -> None:
    @bot.message_handler(commands=["help"])
    def handle_help(message: Message) -> None:
        """Send compact command reference."""
        bot.reply_to(message, HELP_TEXT)
