"""AI連携系モデル（設計書 データ構造編 5.5）。

認証情報（PAT等）は本テーブル群に保存しない。開発キットの仕組みに委ねる（5.8）。
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, Index, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants.enums import AiPurpose, ConversationScope
from app.models.base import Base, CreatedAtMixin

if TYPE_CHECKING:  # pragma: no cover (型チェック専用、実行時には到達しない)
    from app.models.goal import Goal


class AiConversation(CreatedAtMixin, Base):
    """会話識別子。一覧取得APIを毎回呼ばないためローカルに保持する。"""

    __tablename__ = "ai_conversation"
    __table_args__ = (
        UniqueConstraint("goal_id", "scope", "scope_key", name="uq_ai_conversation_goal_scope_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    goal_id: Mapped[int | None] = mapped_column(
        ForeignKey("goal.id", ondelete="CASCADE"), nullable=True
    )
    scope: Mapped[ConversationScope] = mapped_column(
        Enum(ConversationScope, native_enum=False, validate_strings=True), nullable=False
    )
    scope_key: Mapped[str] = mapped_column(Text, nullable=False)
    conversation_uid: Mapped[str] = mapped_column(Text, nullable=False)
    folder_uid: Mapped[str | None] = mapped_column(Text, nullable=True)
    # v0.10.5では文脈維持に使用できない（ソースコード確認済み）。将来改修時の記録として保持。
    last_parent_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # 会話作成時点のアシスタントUID。NewtonX側がアシスタントを廃止するとこの会話は
    # 以後ずっと403で送信に失敗し続けるため（2026-12-27実機確認）、ensure_conversationが
    # 現在のapp_setting設定と比較し、変わっていれば会話を作り直す判定に使う。既存行は
    # 不明なためNULL（NULLは「現在の設定と一致しない」扱いにする、9317d4ac69d3参照）。
    assistant_uid: Mapped[str | None] = mapped_column(Text, nullable=True)

    goal: Mapped["Goal | None"] = relationship(back_populates="ai_conversations")


class AiLog(CreatedAtMixin, Base):
    """AI通信ログ。送信文字数・縮退有無を記録し入力上限の実測に用いる。"""

    __tablename__ = "ai_log"
    __table_args__ = (Index("ix_ai_log_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    purpose: Mapped[AiPurpose] = mapped_column(
        Enum(AiPurpose, native_enum=False, validate_strings=True), nullable=False
    )
    conversation_uid: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_body: Mapped[str] = mapped_column(Text, nullable=False)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_chars: Mapped[int | None] = mapped_column(Integer, nullable=True)
    was_truncated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class AiForbiddenTerm(CreatedAtMixin, Base):
    """ヘルプAIアシスタントの禁止語（Phase43、仕様書8.1 AI-14）。

    質問に含まれる禁止語は、AIへ送信せず固定文言で返す。語の照合は正規化（NFKC・小文字化・
    空白除去）後に行うため、全角・空白挿入による回避を防ぐ。運用者が `enabled` で一時的に
    無効化できる（誤検出の対処）。語そのものはソースコードに書かず、このテーブルで管理する。
    """

    __tablename__ = "ai_forbidden_term"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    term: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
