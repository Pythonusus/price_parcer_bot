# Install pre-commit hooks
pre-commit-install:
	cd backend && uv run pre-commit install

# Run pre-commit hooks
pre-commit:
	cd backend && uv run pre-commit run --all-files

# ===== BACKEND =====

# Install prod and dev dependencies using uv package manager
install-backend-dev:
	cd backend && uv sync

# Install prod dependencies using uv package manager
install-backend-prod:
	cd backend && uv sync --no-dev

# Install playwright chromium headless browser
install-playwright:
	cd backend && uv run playwright install chromium --only-shell --with-deps --force

# Run ruff linter on backend app with config from pyproject.toml
lint-backend:
	cd backend && uv run ruff check --config pyproject.toml .

# Format backend app with config from pyproject.toml
format-backend:
	cd backend && uv run ruff check --config pyproject.toml --fix .

# Run tests with verbose test output and showing all prints.
test-backend:
	cd backend && uv run pytest -v -s

# Run tests with coverage report. Generate html and xml reports.
# Also shows terminal report. No report is generated if tests fail.
test-coverage-backend:
	cd backend && uv run pytest -s \
		--cov=app \
		--cov-config=pyproject.toml \
		--cov-report=html \
		--cov-report=xml \
		--cov-report=term \
		--no-cov-on-fail

# Create a new migration
# Usage: make create-migration m="Add new column to table"
create-migration:
	cd backend && uv run alembic revision --autogenerate -m "$(m)"

# Apply all pending migrations
migrate:
	cd backend && uv run alembic upgrade head

# Start backend in development mode
start-backend-dev:
	cd backend && uv run fastapi dev app/api.py

# Start backend
start-backend:
	cd backend && uv run main.py

# ===== TG BOT =====

# Run ruff linter on backend app with config from pyproject.toml
lint-bot:
	cd tg_bot && uv run ruff check --config pyproject.toml .

# Format backend app with config from pyproject.toml
format-bot:
	cd tg_bot && uv run ruff check --config pyproject.toml --fix .

# Install telegram bot dependencies using uv
install-bot-dev:
	cd tg_bot && uv sync

# Install telegram bot dependencies using uv
install-bot-prod:
	cd tg_bot && uv sync --no-dev

# Start telegram bot
start-bot:
	cd tg_bot && uv run main.py

.PHONY: pre-commit-install pre-commit \
        install-backend-dev install-backend-prod \
        install-bot-dev install-bot-prod \
        install-playwright \
        lint-backend format-backend \
        test-backend test-coverage-backend \
        start-backend-dev start-backend \
        start-bot
