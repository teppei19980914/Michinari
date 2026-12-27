"""Web版問題集（開発Todo_Web版問題集・ガント充実_v1.0 単位B）のリクエスト・レスポンス
スキーマ。

旧`app/schemas/quiz.py`（事前生成問題`QuizQuestionIn`・`QuizQuestionPreview`等）を
作り直したもの。本機能はカードをその場で出題するInstantQuiz方式（事前生成問題への
依存なし）のため、スキーマは「絞り込み済みカード一覧＋集計」と「1件分の回答」のみに
単純化する。

`VocabCardWithStats`は`VocabCardIn`を継承し、カード本体のフィールドをそのまま流用する
（CLAUDE.md①DRYの原則）。正解番号・解説に相当する秘匿情報はそもそも存在しない
（`term`/`meaning`自体が単語帳データとして元々閲覧可能なため、D-07で隠すべき情報は
選択肢の並び〈ビューア側でシャッフル〉のみ、`docs/開発Todo_Web版問題集・ガント充実_v1.0.md`
5章参照）。
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.vocab import VocabCardIn

#: 4択（InstantQuizのMAX_CHOICES）のため、選択肢インデックスは0〜3のみ許可する。
_MAX_CHOICE_INDEX = 3


class VocabCardWithStats(VocabCardIn):
    answered_count: int = 0
    correct_count: int = 0


class VocabCardsWithStatsResult(BaseModel):
    cards: list[VocabCardWithStats]


class VocabCardAnswerRequest(BaseModel):
    chosen_index: int = Field(ge=0, le=_MAX_CHOICE_INDEX)
    #: 正誤はビューア側で既に判定済みの値をそのまま送る（上記docstring参照、サーバ側で
    #: 再判定すべき秘匿の正解が無いため）。
    is_correct: bool
    #: 重複送信対策（冪等性）。クライアント側で生成したUUID等の一意な値。
    client_answer_uuid: str = Field(min_length=1, max_length=64)


class VocabCardAnswerResult(BaseModel):
    answered_count: int
    correct_count: int


class VocabAnswerOut(BaseModel):
    """Web回答履歴のローカル取込（D-7）の1件分。

    `local_deck_id`は、`local_card_id`がカードID再利用等で別デッキのカードと取り違えられ
    ないよう、ローカル側が取込前に照合するために含める（auth-reviewer指摘、2026-12-27）。
    """

    local_deck_id: int
    local_card_id: int
    is_correct: bool
    answered_at: datetime
    client_answer_uuid: str


class VocabAnswerListResult(BaseModel):
    entries: list[VocabAnswerOut]
