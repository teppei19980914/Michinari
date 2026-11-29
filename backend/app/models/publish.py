"""Web公開機能・ローカルアプリ側のモデル（開発Todo_Web公開_v1.0 単位4）。

PublishTarget: 公開対象（目標のガント or 単語帳デッキ）ごとの選択・最終公開状態。
    `target_type`=GANTTは`local_id`=goal.id、VOCABは`local_id`=vocab_deck.id（単語帳由来の
    問題〈D-03〉も同じ対象として一緒に公開するため、問題専用のtargetは作らない）。
    `last_published_snapshot_json`は実際にpublish_serverへ送った本文をそのまま保存する
    （再構築せず1箇所で作って2箇所〈送信・差分判定〉で使う、CLAUDE.md DRYの原則）。
PublishUnpublishHistory: 公開停止の軽量な履行ログ（`ScheduleItemHistory`と同じ流儀、
    relationshipを持たずDB側のON DELETE CASCADEに委ねる）。物理削除（`delete_goal`）は
    履歴を残さない仕様（D-27の利用者確認結果）のため、`reason`にその値は現れない。
    `goal_id`はgoal.idへCASCADEのため、目標が後から物理削除されると履歴も消える
    （「物理削除で全部消える」という利用者の想定どおり）。
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.constants.enums import PublishTargetType, PublishUnpublishReason
from app.models.base import Base, TimestampMixin


class PublishTarget(TimestampMixin, Base):
    __tablename__ = "publish_target"
    __table_args__ = (UniqueConstraint("target_type", "local_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_type: Mapped[PublishTargetType] = mapped_column(
        Enum(PublishTargetType, native_enum=False, validate_strings=True), nullable=False
    )
    #: GANTTはgoal.id、VOCABはvocab_deck.id（種別によって参照先が異なるためFK制約は付けない）。
    local_id: Mapped[int] = mapped_column(Integer, nullable=False)
    #: 所有目標（VOCABでも非正規化して持つ。目標削除時にtargetを一括で見つけるため）。
    goal_id: Mapped[int] = mapped_column(ForeignKey("goal.id", ondelete="CASCADE"), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_published_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class PublishUnpublishHistory(Base):
    __tablename__ = "publish_unpublish_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_type: Mapped[PublishTargetType] = mapped_column(
        Enum(PublishTargetType, native_enum=False, validate_strings=True), nullable=False
    )
    local_id: Mapped[int] = mapped_column(Integer, nullable=False)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goal.id", ondelete="CASCADE"), nullable=False)
    #: 非正規化（目標名・対象名）。削除後も表示できるよう、停止時点の名前を複写する。
    goal_name: Mapped[str] = mapped_column(Text, nullable=False)
    #: VOCABはデッキ名、GANTTは空文字。
    target_label: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reason: Mapped[PublishUnpublishReason] = mapped_column(
        Enum(PublishUnpublishReason, native_enum=False, validate_strings=True), nullable=False
    )
    changed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
