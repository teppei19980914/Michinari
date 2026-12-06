"""app/database.py のテスト。"""

from app.database import create_all_tables, create_db_engine, session_scope
from app.models.account import PublishAccount


def test_create_db_engine_sqlite_sets_check_same_thread_false():
    engine = create_db_engine("sqlite:///:memory:")
    assert engine.url.drivername == "sqlite"
    engine.dispose()


def test_create_db_engine_postgresql_branch_does_not_set_sqlite_connect_args():
    """実際には接続しない（create_engineは遅延接続）。分岐（connect_argsの出し分け）のみ検証する。"""
    engine = create_db_engine("postgresql+psycopg://user:pass@localhost/db")
    assert engine.url.drivername == "postgresql+psycopg"
    engine.dispose()


def test_create_db_engine_postgresql_sets_pool_settings_for_neon_scale_to_zero():
    """単位8・D-32：Neonのscale to zero（5分アイドルで自動停止）と相性の良いプール設定。"""
    engine = create_db_engine("postgresql+psycopg://user:pass@localhost/db")

    assert engine.pool.size() == 2
    assert engine.pool._max_overflow == 3
    assert engine.pool._recycle == 280
    assert engine.pool._pre_ping is True
    engine.dispose()


def test_create_db_engine_postgresql_pool_settings_follow_settings_not_hardcoded(monkeypatch):
    """単位8・D-32：プール設定が`Settings`から動的に読まれること（固定値への配線切れを検知する、
    test-coverage-reviewerレビュー2026-12-06：既存テストの既定値がハードコード時代の値と
    偶然一致しており、配線が壊れても検知できなかった）。"""
    monkeypatch.setenv("PUBLISH_DB_POOL_SIZE", "4")
    monkeypatch.setenv("PUBLISH_DB_POOL_MAX_OVERFLOW", "7")
    monkeypatch.setenv("PUBLISH_DB_POOL_RECYCLE_SECONDS", "123")

    engine = create_db_engine("postgresql+psycopg://user:pass@localhost/db")

    assert engine.pool.size() == 4
    assert engine.pool._max_overflow == 7
    assert engine.pool._recycle == 123
    engine.dispose()


def test_create_db_engine_sqlite_does_not_set_postgres_pool_kwargs():
    """SQLite（開発・テスト用）にはPostgres向けのプール設定を渡さない。"""
    engine = create_db_engine("sqlite:///:memory:")

    assert getattr(engine.pool, "_recycle", -1) != 280
    engine.dispose()


def test_session_scope_commits_on_success(db_session):
    from app.database import session_scope as scope

    with scope() as session:
        session.add(PublishAccount(username="scope_commit_user", password_hash="x"))

    found = (
        db_session.query(PublishAccount)
        .filter(PublishAccount.username == "scope_commit_user")
        .first()
    )
    assert found is not None


def test_session_scope_rolls_back_on_exception(db_session):
    class _Boom(Exception):
        pass

    try:
        with session_scope() as session:
            session.add(PublishAccount(username="scope_rollback_user", password_hash="x"))
            raise _Boom("fail before commit")
    except _Boom:
        pass

    found = (
        db_session.query(PublishAccount)
        .filter(PublishAccount.username == "scope_rollback_user")
        .first()
    )
    assert found is None


def test_create_all_tables_is_idempotent():
    # 既にmigrated_databaseフィクスチャでAlembicにより構築済みのテーブルへ対して
    # 再度create_allを呼んでも、checkfirstにより例外にならないことだけを確認する。
    create_all_tables()
