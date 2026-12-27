"""`alembic upgrade head` でスキーマが構築されることの明示的な検証（単位1 完了条件）。

conftest.pyの`_migrated_database`（autouse）が既に実行しているが、ここでは結果
（テーブル・インデックスの存在）自体を明示的に固定する。
"""

from sqlalchemy import inspect

from app.database import engine


def test_all_unit1_tables_exist():
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())

    assert {"publish_account", "publish_api_token", "publish_session", "share_link"} <= table_names


def test_publish_account_username_is_unique_indexed():
    inspector = inspect(engine)
    indexes = inspector.get_indexes("publish_account")
    username_indexes = [idx for idx in indexes if idx["column_names"] == ["username"]]

    assert any(idx["unique"] for idx in username_indexes)


def test_foreign_keys_cascade_on_delete():
    inspector = inspect(engine)
    for table_name in ("publish_api_token", "publish_session", "share_link"):
        fks = inspector.get_foreign_keys(table_name)
        assert any(fk["options"].get("ondelete") == "CASCADE" for fk in fks), table_name


def test_all_unit2_tables_exist():
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())

    assert {"published_gantt_snapshot", "published_vocab_deck"} <= table_names


def test_unit2_foreign_keys_cascade_on_delete():
    inspector = inspect(engine)
    for table_name in ("published_gantt_snapshot", "published_vocab_deck"):
        fks = inspector.get_foreign_keys(table_name)
        assert any(fk["options"].get("ondelete") == "CASCADE" for fk in fks), table_name


def test_published_vocab_deck_has_filter_threshold_columns():
    """開発Todo_Web版問題集・ガント充実_v1.0 D-5。"""
    inspector = inspect(engine)
    column_names = {col["name"] for col in inspector.get_columns("published_vocab_deck")}
    assert {"weak_accuracy_percent", "mastery_streak"} <= column_names


def test_published_vocab_answer_record_table_exists():
    """開発Todo_Web版問題集・ガント充実_v1.0 D-2（`quiz_answer_record`を作り直し）。"""
    inspector = inspect(engine)
    assert "published_vocab_answer_record" in set(inspector.get_table_names())


def test_published_vocab_answer_record_foreign_keys_cascade_on_delete():
    inspector = inspect(engine)
    fks = inspector.get_foreign_keys("published_vocab_answer_record")
    assert {fk["referred_table"] for fk in fks} == {"publish_account", "published_vocab_deck"}
    assert all(fk["options"].get("ondelete") == "CASCADE" for fk in fks)


def test_published_vocab_answer_record_client_answer_uuid_is_unique_indexed():
    inspector = inspect(engine)
    indexes = inspector.get_indexes("published_vocab_answer_record")
    uuid_indexes = [idx for idx in indexes if idx["column_names"] == ["client_answer_uuid"]]
    assert any(idx["unique"] for idx in uuid_indexes)


def test_published_quiz_question_and_quiz_answer_record_no_longer_exist():
    """開発Todo_Web版問題集・ガント充実_v1.0 D-1：事前生成問題の仕組みは廃止した。"""
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    assert "published_quiz_question" not in table_names
    assert "quiz_answer_record" not in table_names
