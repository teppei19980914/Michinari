"""SQLAlchemy 宣言的ベースと共通Mixin。"""

from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """UTCのdatetimeをtz-aware に揃える。

    `utcnow()`はtz-aware値を設定するが、SQLiteのDateTime列は再読込時にtzinfoを失う
    （naiveに戻る）。同じ行でもflush直後に読むか、commit後の再クエリ（同一セッションでも
    expire_on_commitにより再読込される）で読むかでtzinfoの有無が変わるため、異なる経路の
    値を比較・直列化する前にここで統一する（保存しているUTC値自体は変わらない。
    `daily_message_service.py`・Web公開機能・単位5で共通に必要になったため集約した）。
    """
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


class Base(DeclarativeBase):
    pass


class CreatedAtMixin:
    """created_at のみを持つテーブル用（技術選定書: DATETIME は UTC 保存）。"""

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class UpdatedAtMixin:
    """updated_at のみを持つテーブル用（app_setting、prompt_template）。"""

    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class TimestampMixin(CreatedAtMixin, UpdatedAtMixin):
    """created_at / updated_at の両方を持つテーブル用。"""
