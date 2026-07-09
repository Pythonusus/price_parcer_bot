"""Periodic notification service that bridges backend updates to Telegram.

This module does not know about TeleBot internals directly. Instead, it
receives a generic `send_message(chat_id, text)` callback. That keeps it
easy to test and reuse.

Responsibilities:
- periodically trigger backend checks in a worker thread,
- fan out new posts to all allowed Telegram chats,
- produce human-readable summary for manual `/check` command,
- prevent overlapping checks with a lock.
"""

from collections.abc import Callable
from datetime import datetime, timedelta
from threading import Event, Lock
from time import sleep
from zoneinfo import ZoneInfo

from requests import RequestException

from app.backend_client import BackendClient, CityUpdate, format_post_message

SendMessageFn = Callable[[int, str], None]
UPDATES_STARTED_MESSAGE = (
    "Проверка обновлений запущена. Это может занять 2-3 минуты."
)


class NotificationService:
    """Service object that sends backend updates to configured chats."""

    def __init__(
        self,
        backend_client: BackendClient,
        chat_ids: tuple[int, ...],
        send_message: SendMessageFn,
        daily_check_hour: int,
        daily_check_minute: int,
        schedule_timezone: str,
        auto_check_status_messages_enabled: bool = False,
    ):
        """Store dependencies and execution settings.

        Args:
            backend_client: Client used to fetch update payloads.
            chat_ids: Static list of Telegram chat IDs to notify.
            send_message: Callback used for actual message delivery.
            daily_check_hour: Hour for daily automatic check (0-23).
            daily_check_minute: Minute for daily automatic check (0-59).
            schedule_timezone: IANA timezone name for schedule calculations.
            auto_check_status_messages_enabled: If True, automatic checks send
                start and result status messages to all configured chats.
        """
        self.backend_client = backend_client
        self.chat_ids = chat_ids
        self.send_message = send_message
        self.daily_check_hour = daily_check_hour
        self.daily_check_minute = daily_check_minute
        self.schedule_timezone = ZoneInfo(schedule_timezone)
        self.auto_check_status_messages_enabled = (
            auto_check_status_messages_enabled
        )
        # Prevent two checks from running at the same time.
        self._check_lock = Lock()

    def run_periodic(self, stop_event: Event) -> None:
        """Run endless periodic checks until `stop_event` is set.

        This method is designed to run inside a background thread started by
        `bot.py`. It waits with `stop_event.wait(...)` so shutdown can happen
        immediately without sleeping the full interval.
        """
        while not stop_event.is_set():
            # Sleep until next 08:00 (or configured time) in schedule timezone.
            wait_seconds = self._seconds_until_next_run()
            if stop_event.wait(wait_seconds):
                break
            self.check_and_notify(is_automatic=True)

    def _seconds_until_next_run(self) -> float:
        """Return delay (seconds) until next configured daily run time."""
        now = datetime.now(self.schedule_timezone)
        next_run = now.replace(
            hour=self.daily_check_hour,
            minute=self.daily_check_minute,
            second=0,
            microsecond=0,
        )
        if next_run <= now:
            next_run += timedelta(days=1)
        return max((next_run - now).total_seconds(), 0.0)

    def check_and_notify(
        self,
        requester_chat_id: int | None = None,
        is_automatic: bool = False,
    ) -> str:
        """Fetch updates, notify target chats, and return summary text.

        Args:
            requester_chat_id: If set, summary (or backend error) is also sent
                to the chat that triggered manual `/check`.
            is_automatic: True when run by scheduler thread instead of manual
                command.

        Returns:
            Text summary string describing how many updates were processed.
        """
        # Non-blocking lock: fail fast when another check is already running.
        if not self._check_lock.acquire(blocking=False):
            return "Update check is already running."

        try:
            if is_automatic and self.auto_check_status_messages_enabled:
                self._broadcast_text(UPDATES_STARTED_MESSAGE)

            updates = self.backend_client.fetch_updates()
            notifications_sent = self._send_notifications(updates)
            summary = self._build_summary(updates, notifications_sent)

            if requester_chat_id is not None:
                self.send_message(requester_chat_id, summary)
            if is_automatic and self.auto_check_status_messages_enabled:
                self._broadcast_text(summary)
            return summary
        except RequestException as exc:
            # Network/backend errors are reported back to command caller.
            error_message = f"Backend request failed: {exc}"
            if requester_chat_id is not None:
                self.send_message(requester_chat_id, error_message)
            if is_automatic and self.auto_check_status_messages_enabled:
                self._broadcast_text(error_message)
            return error_message
        finally:
            # Always release lock, even if exceptions happen.
            self._check_lock.release()

    def _broadcast_text(self, text: str) -> None:
        """Send one text message to every configured chat."""
        for chat_id in self.chat_ids:
            self.send_message(chat_id, text)

    def _send_notifications(self, updates: dict[str, CityUpdate]) -> int:
        """Send each new post to each configured chat and count messages."""
        if not self.chat_ids:
            return 0

        sent_messages = 0

        for city, city_update in updates.items():
            if not city_update.posts:
                continue

            # Broadcast every post to every configured chat ID.
            for chat_id in self.chat_ids:
                for post in city_update.posts:
                    self.send_message(chat_id, format_post_message(post))
                    sent_messages += 1
                    # Tiny delay keeps delivery smoother and avoids bursts.
                    sleep(0.05)

        return sent_messages

    @staticmethod
    def _build_summary(
        updates: dict[str, CityUpdate], notifications_sent: int
    ) -> str:
        """Build short operational report for manual check command."""
        updated_cities = sum(1 for update in updates.values() if update.posts)
        new_posts = sum(len(update.posts) for update in updates.values())
        return (
            "Проверка обновлений завершена.\n"
            f"Города с обновлениями: {updated_cities}\n"
            f"Найдено новых постов: {new_posts}\n"
            f"Отправлено уведомлений: {notifications_sent}"
        )
