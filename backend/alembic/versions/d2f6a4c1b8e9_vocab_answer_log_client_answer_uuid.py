"""vocab_answer_log_client_answer_uuid: Web版問題集機能でのWeb回答取込の重複防止キーを
vocab_answer_logへ追加する（開発Todo_Web版問題集・ガント充実_v1.0 単位A）。

Revision ID: d2f6a4c1b8e9
Revises: 73b3951f3ded
Create Date: 2026-12-25 00:00:00.000000

既存`vocab_answer_log`へ`client_answer_uuid`（nullable、unique index）を追加する。
CODING_RULES.md「DBマイグレーションのテスト」の対象（create_table限定の対象外規定には
当たらないadd_column）であり、既存データがある状態への適用を検証する専用テスト
（`backend/tests/test_migration_data.py`
`test_vocab_answer_log_migration_preserves_existing_rows`）を追加済み。
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d2f6a4c1b8e9"
down_revision: Union[str, Sequence[str], None] = "73b3951f3ded"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("vocab_answer_log", schema=None) as batch_op:
        batch_op.add_column(sa.Column("client_answer_uuid", sa.String(length=64), nullable=True))
        batch_op.create_index(
            "ix_vocab_answer_log_client_answer_uuid", ["client_answer_uuid"], unique=True
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("vocab_answer_log", schema=None) as batch_op:
        batch_op.drop_index("ix_vocab_answer_log_client_answer_uuid")
        batch_op.drop_column("client_answer_uuid")
