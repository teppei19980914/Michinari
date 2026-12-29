"""単語帳カードへの回答API（開発Todo_Web版問題集・ガント充実_v1.0 単位B、D-2・D-3・D-7・
D-18・D-21。単語帳の分割保存統合表示はD-42）。旧`app/api/quiz_answer.py`を作り直したもの。

状態変更リクエストのためCSRFトークン必須（D-18、`require_csrf`）。正誤はビューア側で
既に判定済みの値をそのまま受け取る（`app/schemas/vocab_quiz.py`のdocstring参照）。

パスパラメータは`local_deck_id`（D-42）：`answer_service.record_vocab_card_answer`が
`local_card_id`の属するチャンク行（`vocab_deck_snapshot_id`）を内部で解決する。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_account, get_db, require_csrf
from app.models.account import PublishAccount
from app.schemas.vocab_quiz import VocabCardAnswerRequest, VocabCardAnswerResult
from app.services import answer_service

router = APIRouter(prefix="/view", tags=["vocab-answer"])


@router.post(
    "/vocab/{local_deck_id}/cards/{local_card_id}/answer", response_model=VocabCardAnswerResult
)
def answer(
    local_deck_id: int,
    local_card_id: int,
    body: VocabCardAnswerRequest,
    account: PublishAccount = Depends(get_current_account),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> VocabCardAnswerResult:
    answered_count, correct_count = answer_service.record_vocab_card_answer(
        db,
        account,
        local_deck_id,
        local_card_id,
        body.chosen_index,
        body.is_correct,
        body.client_answer_uuid,
    )
    return VocabCardAnswerResult(answered_count=answered_count, correct_count=correct_count)
