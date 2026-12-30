"""remove_reading_resource_allocation: 読書（READING）目標をリソース配分・時間スロットの
対象外にし、日次報告の投下時間入力を書籍ごとの合計分数の直接入力（単一欄）へ簡素化する
（開発Todo_読書目標スロット撤廃_v1.0）。

Revision ID: 3b598c8df0a6
Revises: e7cebdebadbd
Create Date: 2026-12-30 00:00:00.000000

資格試験（EXAM）は2026-12-17（bb1557fb1c78）に先行してスロット配分を撤廃済みで、以降
goal_slot_allocationの対象はREADINGのみだった。読書についても時間枠（スロット）を単位に
配分・記録する運用が実質行われておらず、スロットという概念自体を道のりマップの外へ
移すため、時間スロット機構そのもの（resource_slot・resource_slot_weekday・
goal_slot_allocation・reading_log_slot_time）を撤廃する。

reading_log.minutes_spent 列自体は変更しない（内訳の合計から直接入力値へ、列の意味だけが
変わる）。曜日別の日種別既定値（day_type_default）・1日の境界時刻（app_setting の
calendar.day_boundary_hour）はスロットとは独立した設定であり、本マイグレーションの対象外
（資格試験のバッファ消費率・日次ノルマ算出・道のりマップ・論理日判定の基盤として存続する）。

AIプロンプト（DAILY_FEEDBACK_READING等）はスロットに関する変数を元々持たないため、
prompt_templateの書き換えは不要（bb1557fb1c78と異なる点）。
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "3b598c8df0a6"
down_revision: Union[str, Sequence[str], None] = "e7cebdebadbd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    FK制約の都合で子テーブル（reading_log_slot_time・goal_slot_allocation・
    resource_slot_weekday）から先に削除し、最後に親の resource_slot を削除する。
    """
    op.drop_table("reading_log_slot_time")
    op.drop_table("goal_slot_allocation")
    op.drop_table("resource_slot_weekday")
    op.drop_table("resource_slot")


def downgrade() -> None:
    """Downgrade schema.

    テーブル構造のみを復元する（削除したスロット・配分・時間枠別内訳のデータ自体は
    復元できない）。
    """
    op.create_table(
        "resource_slot",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column(
            "environment",
            sa.Enum("ANY", "PC", "MOBILE", name="environment", native_enum=False),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "resource_slot_weekday",
        sa.Column("slot_id", sa.Integer(), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["slot_id"], ["resource_slot.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("slot_id", "weekday"),
    )
    op.create_table(
        "goal_slot_allocation",
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("slot_id", sa.Integer(), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["goal_id"], ["goal.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["slot_id"], ["resource_slot.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("goal_id", "slot_id"),
    )
    op.create_table(
        "reading_log_slot_time",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reading_log_id", sa.Integer(), nullable=False),
        sa.Column("slot_id", sa.Integer(), nullable=True),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["reading_log_id"], ["reading_log.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["slot_id"], ["resource_slot.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reading_log_id", "slot_id", name="uq_reading_log_slot_time"),
    )
    with op.batch_alter_table("reading_log_slot_time", schema=None) as batch_op:
        batch_op.create_index(
            "ix_reading_log_slot_time_reading_log_id", ["reading_log_id"], unique=False
        )
