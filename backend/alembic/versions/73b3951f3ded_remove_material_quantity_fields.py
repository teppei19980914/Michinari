"""remove_material_quantity_fields: 教材分量エンジン（周回・ノルマ・計画基準値）を廃止し、
進捗・ノルマ・リプラン履歴の算出をスケジュール機能（ScheduleItem・ScheduleRevisionProposal）側へ
一本化する（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-02・D-04・D-08）。

Revision ID: 73b3951f3ded
Revises: bb1557fb1c78
Create Date: 2026-12-18 08:20:10.760214

1. material.unit_label / total_amount / planned_cycles を削除する（D-02、教材は名前・期間・
   必要ブロック時間・必要環境・品質指標種別のみを持つ）。
2. plan_baseline テーブルを削除する（D-08、リプラン履歴は承認済みのScheduleRevisionProposalItem
   から直接算出する）。
3. study_log.amount_completed / cycle_number と、cycle_numberに依存していた
   ix_study_log_material_cycle インデックスを削除する（D-04、実績は投下時間
   〈minutes_spent〉・品質指標〈quality_value〉のみを持つ）。

破壊的変更（D-05）: 既存データの移行・保存は行わない。downgradeは列・テーブルを空の構造として
再作成するのみで、削除したデータ（分量・周回・計画基準値の実績値）は復元できない。
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "73b3951f3ded"
down_revision: Union[str, Sequence[str], None] = "bb1557fb1c78"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("study_log", schema=None) as batch_op:
        batch_op.drop_index("ix_study_log_material_cycle")
        batch_op.drop_column("amount_completed")
        batch_op.drop_column("cycle_number")

    op.drop_table("plan_baseline")

    with op.batch_alter_table("material", schema=None) as batch_op:
        batch_op.drop_column("planned_cycles")
        batch_op.drop_column("total_amount")
        batch_op.drop_column("unit_label")


def downgrade() -> None:
    """Downgrade schema.

    削除した列・テーブルを空の構造として再作成するのみ（D-05）。unit_label・total_amount・
    cycle_numberはNOT NULL制約のため、既存行には暫定値（空文字列・0）を補う。
    """
    with op.batch_alter_table("material", schema=None) as batch_op:
        batch_op.add_column(sa.Column("unit_label", sa.String(), nullable=False, server_default=""))
        batch_op.add_column(
            sa.Column("total_amount", sa.Float(), nullable=False, server_default="0")
        )
        batch_op.add_column(
            sa.Column("planned_cycles", sa.Integer(), nullable=False, server_default="1")
        )

    op.create_table(
        "plan_baseline",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("material_id", sa.Integer(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("baseline_daily_quota", sa.Float(), nullable=False),
        sa.Column("remaining_at_baseline", sa.Float(), nullable=False),
        sa.Column("plan_days_at_baseline", sa.Integer(), nullable=False),
        sa.Column("planned_cycles_at_baseline", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["material_id"], ["material.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("plan_baseline", schema=None) as batch_op:
        batch_op.create_index(
            "ix_plan_baseline_material_effective", ["material_id", "effective_from"], unique=False
        )

    with op.batch_alter_table("study_log", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("amount_completed", sa.Float(), nullable=False, server_default="0")
        )
        batch_op.add_column(
            sa.Column("cycle_number", sa.Integer(), nullable=False, server_default="1")
        )
        batch_op.create_index(
            "ix_study_log_material_cycle", ["material_id", "cycle_number"], unique=False
        )
