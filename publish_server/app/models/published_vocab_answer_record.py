"""Web版問題集での回答記録（データモデル 開発Todo_Web版問題集・ガント充実_v1.0 D-2）。

旧`quiz_answer_record`（`published_quiz_question`への`question_id`を`ondelete="SET NULL"`で
参照し、差し替えで出所不明になっていた設計、`app/models/quiz_answer_record.py`の旧docstring
参照）を作り直したもの。本機能はカードをその場で出題するInstantQuiz方式（事前生成問題への
依存なし）のため、出所は`vocab_deck_snapshot_id`をFK（CASCADE）で直接保持する（D-2）。

`local_card_id`はローカル側`vocab_card.id`（D-23により外部キー制約は張らない）。
`chosen_index`は実際に選んだ選択肢のindexをそのまま保存する（D-3、旧`quiz_answer_record`に
あった「正解/不正解から逆算した架空値」の簡略化は廃止）。

`client_answer_uuid`は冪等性制御（同じ回答の再送で重複記録しない）に使うため一意制約を持つ
（旧`quiz_answer_record`と同じ方式）。
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin


class PublishedVocabAnswerRecord(CreatedAtMixin, Base):
    __tablename__ = "published_vocab_answer_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("publish_account.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vocab_deck_snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("published_vocab_deck.id", ondelete="CASCADE"), nullable=False, index=True
    )
    local_card_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    chosen_index: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    client_answer_uuid: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
