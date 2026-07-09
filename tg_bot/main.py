"""Process entrypoint for running Telegram bot as a script."""

from app.bot import run_bot

if __name__ == "__main__":
    # Start long-running bot process (polling + periodic worker thread).
    run_bot()
