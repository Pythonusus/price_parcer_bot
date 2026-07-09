"""
Settings for the price_parser_bot backend.

Check the .env.example file in the root directory for more information.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


APP_TITLE = "provider_parser_bot_backend"

# Absolute path to project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Mode in which the application is running
# If DEVELOPMENT is not set, it defaults to false
DEVELOPMENT = os.getenv("DEVELOPMENT", "false").lower() == "true"

# If PORT is not set, it defaults to 8080
PORT = int(os.getenv("PORT", "8080"))

# Database URL [REQUIRED]
DATABASE_URL = os.getenv("DATABASE_URL")

# Max number of city pages fetched/parsed concurrently
FETCH_CONCURRENCY_LIMIT = int(os.getenv("FETCH_CONCURRENCY_LIMIT", "3"))

# Max number of latest posts parsed per page
MAX_PARSED_POSTS = int(os.getenv("MAX_PARSED_POSTS", "5"))
