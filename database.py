import os

from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from models import Base


def build_database_url() -> str | URL:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    return URL.create(
        "mysql+pymysql",
        username=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "sprintguard"),
        query={"charset": "utf8mb4"},
    )


engine = create_engine(build_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    global engine, SessionLocal

    try:
        Base.metadata.create_all(bind=engine)
    except SQLAlchemyError:
        mysql_was_configured = bool(
            os.getenv("DATABASE_URL")
            or os.getenv("MYSQL_HOST")
            or os.getenv("MYSQL_USER")
            or os.getenv("MYSQL_PASSWORD")
            or os.getenv("MYSQL_DATABASE")
        )
        if mysql_was_configured:
            raise

        engine = create_engine("sqlite:///demo.db", pool_pre_ping=True)
        SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        Base.metadata.create_all(bind=engine)
