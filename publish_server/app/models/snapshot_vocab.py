"""公開単語帳デッキスナップショット（データモデル3章 published_vocab_deck、D-01・D-23）。

`cards_json`はローカルの`vocab_card`相当の内容（カード種類別フィールド流用規則を踏襲）を
JSON化したスナップショット。アップロード（`PUT /publish/vocab/{local_deck_id}`）は
`(account_id, local_deck_id)`単位のupsert（単位2設計、published_gantt_snapshotと同じ方式）。

`weak_accuracy_percent`・`mastery_streak`は、開発Todo_Web版問題集・ガント充実_v1.0 D-5で
追加。ワードノートの絞り込み（WEAK・UNMASTERED）をWeb側でも再現するための閾値で、
祝日データ（D-05の前例）と同じく公開（再公開含む）のたびにローカルの`app_setting`の値を
スナップショットへ同梱する。次回の再公開まではWeb側に反映されない。

`chunk_index`は、カード数が`max_vocab_cards`（D-20）を超える単語帳を複数行へ分割保存する
ためのキー（D-42、開発Todo_Web公開_v1.0）。1つの論理デッキ（同一`local_deck_id`）が
`chunk_index`昇順で複数行に分かれうる。`local_deck_id`単独ではなく
`(account_id, local_deck_id, chunk_index)`で一意（`publish_service.upsert_vocab_deck`参照）。
クライアント（ローカルアプリ）は`chunk_index`を指定せず、サーバ側が受信したカード配列の
順序から機械的に採番する（D-42脅威分析「T 改ざん」対策）。
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, utcnow


class PublishedVocabDeck(Base):
    __tablename__ = "published_vocab_deck"
    __table_args__ = (
        UniqueConstraint(
            "account_id", "local_deck_id", "chunk_index", name="uq_published_vocab_account_deck"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("publish_account.id", ondelete="CASCADE"), nullable=False, index=True
    )
    #: ローカル側`vocab_deck.id`（D-23により外部キー制約は張らない）。
    local_deck_id: Mapped[int] = mapped_column(Integer, nullable=False)
    #: 分割保存のチャンク番号（D-42）。0始まり、同一`local_deck_id`内で連番。
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    deck_name: Mapped[str] = mapped_column(String(2000), nullable=False)
    cards_json: Mapped[str] = mapped_column(Text, nullable=False)
    #: D-5：ワードノートの絞り込み閾値（公開時点の`app_setting`の値をそのまま複写）。
    weak_accuracy_percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default="70")
    mastery_streak: Mapped[int] = mapped_column(Integer, nullable=False, server_default="3")
    published_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )
