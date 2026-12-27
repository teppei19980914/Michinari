"""ai_conversation: add assistant_uid column (NewtonX側のアシスタント廃止対策)

Revision ID: 9317d4ac69d3
Revises: d2f6a4c1b8e9
Create Date: 2026-12-27 17:06:41.541259

NewtonX側がAPIで提供するアシスタント（モデル）を予告なく変更・廃止することがあり、
期間・テーマ単位で会話（chat_uid）を使い回す機能（月次報告・振り返り・単語帳クイズ等）は、
会話作成時点のアシスタントに紐づいたまま変わらないため、そのアシスタントが廃止されると
以後ずっと403で送信に失敗し続ける（2026-12-27 実機確認、ai_logで作成から2週間程度
経過した会話のみ失敗が続くことを確認済み）。この列へ会話作成時のassistant_uidを記録し、
`app/ai/conversation.py`のensure_conversationで現在のapp_setting設定と比較することで、
アシスタントが切り替わった会話を自動的に作り直せるようにする。

既存行はassistant_uidが不明なためNULLのままとする。ensure_conversation側はNULLを
「現在の設定と一致しない」扱いにするため、マイグレーション適用後の次回利用時に
既存の全会話が現在の設定で自動的に作り直される（廃止済みアシスタントに紐づいたまま
残っている会話も、ここで解消される）。
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9317d4ac69d3"
down_revision: Union[str, Sequence[str], None] = "d2f6a4c1b8e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("ai_conversation", schema=None) as batch_op:
        batch_op.add_column(sa.Column("assistant_uid", sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("ai_conversation", schema=None) as batch_op:
        batch_op.drop_column("assistant_uid")
