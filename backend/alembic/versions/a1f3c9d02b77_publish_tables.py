"""publish_tables: Web公開機能ローカル側の新規2テーブル（開発Todo_Web公開_v1.0 単位4）

Revision ID: a1f3c9d02b77
Revises: f9acb1463cf0
Create Date: 2026-11-29 00:00:00.000000

publish_target（公開対象の選択・最終公開状態）・publish_unpublish_history（公開停止の
履行ログ）を新設する。いずれも新規create_tableのみで既存テーブルへの変更は伴わない
（CODING_RULES.md「DBマイグレーションのテスト」の判断の目安により、既存データ保持の
確認テストは対象外）。両テーブルともgoal.idへON DELETE CASCADE（目標の物理削除時に
一緒に消える。publish_unpublish_historyが履歴を残さない仕様〈D-27〉と一致する）。
APIトークンはこのテーブル群には含まれない（DPAPI暗号化した別ファイルで保管、D-19）。
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1f3c9d02b77"
down_revision: Union[str, Sequence[str], None] = "f9acb1463cf0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "publish_target",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "target_type",
            sa.Enum("GANTT", "VOCAB", name="publishtargettype", native_enum=False),
            nullable=False,
        ),
        sa.Column("local_id", sa.Integer(), nullable=False),
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("last_published_at", sa.DateTime(), nullable=True),
        sa.Column("last_published_snapshot_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["goal_id"], ["goal.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("target_type", "local_id"),
    )
    with op.batch_alter_table("publish_target", schema=None) as batch_op:
        batch_op.create_index("ix_publish_target_goal_id", ["goal_id"], unique=False)

    op.create_table(
        "publish_unpublish_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "target_type",
            sa.Enum("GANTT", "VOCAB", name="publishtargettype", native_enum=False),
            nullable=False,
        ),
        sa.Column("local_id", sa.Integer(), nullable=False),
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("goal_name", sa.Text(), nullable=False),
        sa.Column("target_label", sa.Text(), nullable=False),
        sa.Column(
            "reason",
            sa.Enum(
                "MANUAL_UNPUBLISH",
                "GOAL_COMPLETED",
                "GOAL_ABANDONED",
                name="publishunpublishreason",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("changed_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["goal_id"], ["goal.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("publish_unpublish_history", schema=None) as batch_op:
        batch_op.create_index("ix_publish_unpublish_history_goal_id", ["goal_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("publish_unpublish_history", schema=None) as batch_op:
        batch_op.drop_index("ix_publish_unpublish_history_goal_id")
    op.drop_table("publish_unpublish_history")

    with op.batch_alter_table("publish_target", schema=None) as batch_op:
        batch_op.drop_index("ix_publish_target_goal_id")
    op.drop_table("publish_target")
