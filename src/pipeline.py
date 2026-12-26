import os

import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Load local environment variables from .env
load_dotenv()


# ============================================================
# DATABASE CONFIGURATION
# Supports Streamlit Cloud secrets and local .env
# ============================================================

def get_setting(key, default=None):
    """
    Read credentials from Streamlit Cloud secrets first.
    If unavailable, fall back to local environment variables.
    """
    try:
        value = st.secrets.get(key)

        if value is not None and str(value).strip():
            return str(value)

    except Exception:
        # Streamlit secrets may not exist during local execution.
        pass

    return os.getenv(key, default)


db_user = get_setting("DB_USER")
db_password = get_setting("DB_PASSWORD")
db_host = get_setting("DB_HOST")
db_port = int(get_setting("DB_PORT", "5432"))
db_name = get_setting("DB_NAME")

# Validate required configuration
required_settings = {
    "DB_USER": db_user,
    "DB_PASSWORD": db_password,
    "DB_HOST": db_host,
    "DB_NAME": db_name,
}

missing_settings = [
    key for key, value in required_settings.items()
    if not value
]

if missing_settings:
    raise RuntimeError(
        "Missing database configuration: "
        + ", ".join(missing_settings)
        + ". Configure Streamlit Cloud Secrets or your local .env file."
    )


# ============================================================
# CREATE DATABASE ENGINE
# ============================================================

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=db_user,
    password=db_password,
    host=db_host,
    port=db_port,
    database=db_name,
    query={"sslmode": "require"} if (
        "neon.tech" in db_host
    ) else {},
)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    pool_recycle=300,
)


def get_engine():
    """Return the shared SQLAlchemy engine."""
    return engine


# ============================================================
# OPTIONAL DATABASE CONNECTION TEST
# Run this file directly to test the connection.
# ============================================================

if __name__ == "__main__":
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user;")
            )

            database, user = result.fetchone()

            print("Database connection successful!")
            print(f"Database: {database}")
            print(f"User: {user}")

    except Exception as error:
        print("Database connection failed.")
        print(f"Error: {error}")

    finally:
        engine.dispose()