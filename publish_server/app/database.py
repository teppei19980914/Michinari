"""SQLAlchemy セッション管理（publish_server）。

本番はPostgreSQL（D-13・D-23、Neon。D-34で2026-12-06にSupabaseから移行）。
開発・テストではSQLiteの既定値で動作する
（app/config.py参照）。SQLiteはテスト実行時のみ使うため、backend/app/database.pyと同じく
外部キー制約を有効化する（D-23のON DELETE CASCADE設計をテストでも検証できるようにする）。
"""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models.base import Base


def create_db_engine(database_url: str | None = None) -> Engine:
    settings = get_settings()
    url = database_url or settings.database_url
    is_sqlite = url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    #: Neon（D-34）はアイドル5分でscale to zeroする（コンピュート自動停止）。アプリ側の
    #: コネクションプールがアイドル接続を保持し続けると、この停止の妨げになる懸念があるため
    #: （一次ソース未検証、Defragoの実績値に基づく経験的対策。開発Todo_Web公開_v1.0.md
    #: 単位8・D-32参照）、既定で5分より短い280秒でプール内の接続を定期的に切り直す
    #: （`PUBLISH_DB_POOL_RECYCLE_SECONDS`、app/config.py）。
    pool_kwargs = (
        {}
        if is_sqlite
        else {
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_pool_max_overflow,
            "pool_pre_ping": True,
            "pool_recycle": settings.db_pool_recycle_seconds,
        }
    )
    engine = create_engine(url, connect_args=connect_args, **pool_kwargs)

    if is_sqlite:  # pragma: no branch

        @event.listens_for(engine, "connect")
        def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.close()

    return engine


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """コミット/ロールバックまでを呼び出し側で意識させたくない短い処理向け（起動時シード等）。"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def create_all_tables(bind: Engine | None = None) -> None:
    """開発・テスト用途。本番相当の構築はAlembicマイグレーションで行う。"""
    Base.metadata.create_all(bind=bind or engine)
