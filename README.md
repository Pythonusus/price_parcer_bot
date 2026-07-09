# [provider-parser.pythonusus.ru](http://provider-parser.pythonusus.ru)

Parses internet providers pages for updates for my gf's job tasks

## Apps

- `backend` - FastAPI service that parses provider pages and stores posts.
- `tg_bot` - Telegram bot (`pytelegrambotapi`) that sends update notifications
  to subscribed users.

## Telegram bot quick start

1. Fill `TELEGRAM_BOT_TOKEN` in `.env`.
2. Start backend: `make start-backend-dev`.
3. Install bot dependencies: `make install-tg-bot-dev`.
4. Start bot: `make start-tg-bot`.

## Author
- https://github.com/Pythonusus
- https://t.me/Petr_Malafeev
- malafeev.pa@gmail.com
