"""Opens the connection to the database."""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()  # reads the .env file


def get_engine():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is missing. Copy .env.example to .env and fill it in.")
    return create_engine(url)
