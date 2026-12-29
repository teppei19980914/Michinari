"""d42_vocab_deck_chunk_index: 開発Todo_Web公開_v1.0 D-42。

単語帳カードが`max_vocab_cards`件（D-20）を超える場合に、サーバ側で複数チャンク行へ
分割保存できるようにするため、`published_vocab_deck`へ`chunk_index`列を追加する。
既存行は`chunk_index=0`（単一チャンク）として扱う。一意制約を
`(account_id, local_deck_id)`から`(account_id, local_deck_id, chunk_index)`へ変更する。

Revision ID: 098d784ceb85
Revises: 56be53db002f
Create Date: 2026-12-29 15:55:03.538080

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "098d784ceb85"
down_revision: Union[str, Sequence[str], None] = "56be53db002f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("published_vocab_deck", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.drop_constraint("uq_published_vocab_account_deck", type_="unique")
        batch_op.create_unique_constraint(
            "uq_published_vocab_account_deck",
            ["account_id", "local_deck_id", "chunk_index"],
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("published_vocab_deck", schema=None) as batch_op:
        batch_op.drop_constraint("uq_published_vocab_account_deck", type_="unique")
        batch_op.create_unique_constraint(
            "uq_published_vocab_account_deck", ["account_id", "local_deck_id"]
        )
        batch_op.drop_column("chunk_index")
