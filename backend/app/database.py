import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# ---------------- DATABASE CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:

    # Support PostgreSQL connection URLs.
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )

    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True
    )

else:

    # Local development uses SQLite.
    DATABASE_URL = f"sqlite:///{BASE_DIR / 'twiggy.db'}"

    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        pool_pre_ping=True
    )


# ---------------- DATABASE SESSIONS ----------------

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ---------------- BASE MODEL ----------------

class Base(DeclarativeBase):
    pass


# ---------------- DATABASE DEPENDENCY ----------------

def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()