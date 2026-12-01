"""問題公開API・閲覧API・回答APIのリクエスト・レスポンススキーマ（単位2）。

`QuizQuestionPreview`は回答前に返すスキーマで、`correct_choice_index`・`explanation`を
意図的に含めない（D-07必須）。回答後の結果は`QuizAnswerResult`で別途返す。

`QuizQuestionIn.local_card_id`は、D-03・STRIDE分析5章「ローカル→公開API」I:情報漏洩
「`theme_id`由来の問題や機微な学習記録が誤って送信される」への対策（「D-03のフィルタを
クライアントだけでなくサーバ側でも二重検証（`vocab_card_id`必須チェック）」）に使う。
ローカル側のフィルタ（`vocab_card_id IS NOT NULL`）はアップロード元の責務だが、サーバ側でも
`app/services/publish_service.py`の`replace_quiz_questions`がこの値を同じ単語帳デッキの
カード一覧（`published_vocab_deck.cards_json`）と照合し、一致しない場合は拒否する。
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.config import get_settings

_MAX_FIELD_CHARS = get_settings().max_field_chars
#: 4択（choice_1〜choice_4）のため、選択肢インデックスは0〜3のみ許可する。
_MAX_CHOICE_INDEX = 3


class QuizQuestionIn(BaseModel):
    #: ローカル側`quiz_question.id`（D-23により外部キー制約は張らない）。
    local_question_id: int
    #: ローカル側`quiz_question.vocab_card_id`（出所検証用、D-03・STRIDE対策。本モジュールの
    #: docstring参照）。
    local_card_id: int
    question_text: str = Field(max_length=_MAX_FIELD_CHARS)
    choice_1: str = Field(max_length=_MAX_FIELD_CHARS)
    choice_2: str = Field(max_length=_MAX_FIELD_CHARS)
    choice_3: str = Field(max_length=_MAX_FIELD_CHARS)
    choice_4: str = Field(max_length=_MAX_FIELD_CHARS)
    correct_choice_index: int = Field(ge=0, le=_MAX_CHOICE_INDEX)
    explanation: str = Field(max_length=_MAX_FIELD_CHARS)


class QuizQuestionUploadRequest(BaseModel):
    questions: list[QuizQuestionIn]


class QuizQuestionPreview(BaseModel):
    """D-07：回答前のレスポンス。正解番号・解説を含めない。

    `answered_count`・`correct_count`はローカル解答実績のWeb同期（単位4拡張）で追加。
    正解番号ではなく件数の集計のみのため、D-07には抵触しない。
    """

    id: int
    question_text: str
    choice_1: str
    choice_2: str
    choice_3: str
    choice_4: str
    answered_count: int = 0
    correct_count: int = 0


class QuizAnswerRequest(BaseModel):
    chosen_index: int = Field(ge=0, le=_MAX_CHOICE_INDEX)
    #: 重複送信対策（冪等性、STRIDE分析5章）。クライアント側で生成したUUID等の一意な値。
    client_answer_uuid: str = Field(min_length=1, max_length=64)


class QuizAnswerResult(BaseModel):
    is_correct: bool
    correct_choice_index: int
    explanation: str


class LocalAnswerIn(BaseModel):
    """ローカル解答実績のWeb同期（単位4拡張）の1件分。`chosen_index`はローカル側が
    正誤から再構成した値（`backend/app/services/publish_answer_sync_service.py`
    `_reconstruct_chosen_index`参照、ローカルは実際に選んだ選択肢を保存していないため）。
    """

    local_question_id: int
    chosen_index: int = Field(ge=0, le=_MAX_CHOICE_INDEX)
    is_correct: bool
    answered_at: datetime
    #: 重複送信対策（冪等性）。`QuizAnswerRequest`と同じ方式。
    client_answer_uuid: str = Field(min_length=1, max_length=64)


class LocalAnswerUploadRequest(BaseModel):
    entries: list[LocalAnswerIn]


class LocalAnswerUploadResult(BaseModel):
    accepted_count: int
    skipped_count: int


class RemoteAnswerOut(BaseModel):
    """Web回答履歴のローカル取込（単位5）の1件分。`question_id`が差し替えでSET NULLされても
    `local_question_id`は残るため、照合キーにはこちらを使う
    （`app/models/quiz_answer_record.py`参照）。
    """

    local_question_id: int
    is_correct: bool
    answered_at: datetime
    client_answer_uuid: str


class RemoteAnswerListResult(BaseModel):
    entries: list[RemoteAnswerOut]
