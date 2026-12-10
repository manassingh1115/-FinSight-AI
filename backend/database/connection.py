
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker
)


# Load environment variables from project root.
BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "finsight_ai")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")


if not DB_PASSWORD:
    raise RuntimeError(
        "DB_PASSWORD is missing from the .env file"
    )


# URL.create safely handles special characters
# in database passwords.
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)


# Create SQLAlchemy database engine.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,
    connect_args={
        "connect_timeout": 10
    },
    echo=False
)


# Create database session factory.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# Base class for all database models.
Base = declarative_base()


# FastAPI database dependency.
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# Test database connection.
def test_database_connection():

    try:

        with engine.connect() as connection:

            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar()

            version = connection.execute(
                text("SELECT version()")
            ).scalar()

        return {
            "status": "connected",
            "database": database_name,
            "host": DB_HOST,
            "port": DB_PORT,
            "version": version
        }

    except Exception:

        return {
            "status": "disconnected",
            "database": DB_NAME,
            "error": (
                "Database connection failed. "
                "Check PostgreSQL and .env settings."
            )
        }
