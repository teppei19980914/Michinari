"""app/config.py のテスト。"""

from app.config import Settings, get_settings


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
