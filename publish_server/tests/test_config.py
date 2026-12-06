"""app/config.py のテスト。"""

from app.config import Settings, get_settings, resolve_migration_database_url


def test_get_settings_returns_settings_instance():
    settings = get_settings()
    assert isinstance(settings, Settings)


def test_database_url_accepts_postgresql_scheme():
    settings = Settings(database_url="postgresql+psycopg://user:pass@localhost/db")
    assert settings.database_url.startswith("postgresql+psycopg://")


def test_database_url_direct_defaults_to_none():
    """単位8・D-33：未設定時はdatabase_url_directを持たず、呼び出し側がdatabase_urlへ
    フォールバックする（alembic/env.py参照）。"""
    settings = Settings()
    assert settings.database_url_direct is None


def test_database_url_direct_accepts_explicit_value():
    settings = Settings(
        database_url_direct="postgresql+psycopg://user:pass@direct.example/db",
    )
    assert settings.database_url_direct == "postgresql+psycopg://user:pass@direct.example/db"


def test_db_pool_settings_have_neon_friendly_defaults():
    """単位8・D-32：Neonのscale to zero（5分アイドルで自動停止）を妨げない既定値。"""
    settings = Settings()
    assert settings.db_pool_size == 2
    assert settings.db_pool_max_overflow == 3
    assert settings.db_pool_recycle_seconds == 280


def test_resolve_migration_database_url_prefers_direct_when_set():
    """単位8・D-33：alembic/env.pyが使う分岐（直接接続が優先される側）を直接検証する。"""
    settings = Settings(
        database_url="postgresql+psycopg://pooled@host/db",
        database_url_direct="postgresql+psycopg://direct@host/db",
    )
    assert resolve_migration_database_url(settings) == "postgresql+psycopg://direct@host/db"


def test_resolve_migration_database_url_falls_back_when_direct_unset():
    """単位8・D-33：alembic/env.pyが使う分岐（database_urlへフォールバックする側）。"""
    settings = Settings(database_url="postgresql+psycopg://pooled@host/db")
    assert resolve_migration_database_url(settings) == "postgresql+psycopg://pooled@host/db"
