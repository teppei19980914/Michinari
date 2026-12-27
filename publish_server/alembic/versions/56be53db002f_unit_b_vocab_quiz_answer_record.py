"""unit_b_vocab_quiz_answer_record: 開発Todo_Web版問題集・ガント充実_v1.0 単位B。

事前生成問題（`published_quiz_question`）・その回答記録（`quiz_answer_record`）を削除し、
単語帳カードへの回答記録（`published_vocab_answer_record`）を新設する。本機能は
カードをその場で出題するInstantQuiz方式（事前生成問題への依存なし）のため、旧テーブルは
2026-12-05以降ビューアから一切呼ばれていない（設計書7章でRenderの実データが0件であることを
確認済み）。

`published_vocab_deck`へ`weak_accuracy_percent`・`mastery_streak`列を追加する（D-5、
ワードノートの絞り込み閾値を公開時点の値で同梱するため）。CODING_RULES.md「DBマイグレー
ションのテスト」の対象（既存行への列追加のため）。

Revision ID: 56be53db002f
Revises: c47a9e21d8f3
Create Date: 2026-12-27 12:21:32.316540

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "56be53db002f"
down_revision: Union[str, Sequence[str], None] = "c47a9e21d8f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("quiz_answer_record", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_quiz_answer_record_question_id"))
        batch_op.drop_index(batch_op.f("ix_quiz_answer_record_client_answer_uuid"))
        batch_op.drop_index(batch_op.f("ix_quiz_answer_record_account_id"))
    op.drop_table("quiz_answer_record")

    with op.batch_alter_table("published_quiz_question", schema=None) as batch_op:
        batch_op.drop_index("ix_published_quiz_question_deck")
        batch_op.drop_index(batch_op.f("ix_published_quiz_question_account_id"))
    op.drop_table("published_quiz_question")

    with op.batch_alter_table("published_vocab_deck", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("weak_accuracy_percent", sa.Integer(), nullable=False, server_default="70")
        )
        batch_op.add_column(
            sa.Column("mastery_streak", sa.Integer(), nullable=False, server_default="3")
        )

    op.create_table(
        "published_vocab_answer_record",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("vocab_deck_snapshot_id", sa.Integer(), nullable=False),
        sa.Column("local_card_id", sa.Integer(), nullable=False),
        sa.Column("chosen_index", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("answered_at", sa.DateTime(), nullable=False),
        sa.Column("client_answer_uuid", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["publish_account.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["vocab_deck_snapshot_id"], ["published_vocab_deck.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("published_vocab_answer_record", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_published_vocab_answer_record_account_id"),
            ["account_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_published_vocab_answer_record_vocab_deck_snapshot_id"),
            ["vocab_deck_snapshot_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_published_vocab_answer_record_local_card_id"),
            ["local_card_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_published_vocab_answer_record_client_answer_uuid"),
            ["client_answer_uuid"],
            unique=True,
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("published_vocab_answer_record", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_published_vocab_answer_record_client_answer_uuid"))
        batch_op.drop_index(batch_op.f("ix_published_vocab_answer_record_local_card_id"))
        batch_op.drop_index(batch_op.f("ix_published_vocab_answer_record_vocab_deck_snapshot_id"))
        batch_op.drop_index(batch_op.f("ix_published_vocab_answer_record_account_id"))
    op.drop_table("published_vocab_answer_record")

    with op.batch_alter_table("published_vocab_deck", schema=None) as batch_op:
        batch_op.drop_column("mastery_streak")
        batch_op.drop_column("weak_accuracy_percent")

    op.create_table(
        "published_quiz_question",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("vocab_deck_snapshot_id", sa.Integer(), nullable=False),
        sa.Column("local_question_id", sa.Integer(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("choices_json", sa.Text(), nullable=False),
        sa.Column("correct_choice_index", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["publish_account.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["vocab_deck_snapshot_id"], ["published_vocab_deck.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sqlite_autoincrement=True,
    )
    with op.batch_alter_table("published_quiz_question", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_published_quiz_question_account_id"), ["account_id"], unique=False
        )
        batch_op.create_index(
            "ix_published_quiz_question_deck", ["vocab_deck_snapshot_id"], unique=False
        )

    op.create_table(
        "quiz_answer_record",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=True),
        sa.Column("local_question_id", sa.Integer(), nullable=False),
        sa.Column("chosen_index", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("answered_at", sa.DateTime(), nullable=False),
        sa.Column("client_answer_uuid", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["publish_account.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["question_id"], ["published_quiz_question.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("quiz_answer_record", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_quiz_answer_record_account_id"), ["account_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_quiz_answer_record_client_answer_uuid"),
            ["client_answer_uuid"],
            unique=True,
        )
        batch_op.create_index(
            batch_op.f("ix_quiz_answer_record_question_id"), ["question_id"], unique=False
        )
