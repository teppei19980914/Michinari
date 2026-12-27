"""公開API（アップロード・差し替え・公開停止）。APIトークン必須（開発Todo_Web公開_v1.0
単位2、D-19・D-20・D-21）。

ローカルアプリ（単位4）がこれらのエンドポイントを呼ぶ。ブラウザ閲覧・回答API
（`app/api/view.py`・`app/api/vocab_answer.py`）とは別の認証方式（Bearerトークン）のため、
CSRF対策は不要（Cookieのようなambient credentialではなく、呼び出し元が明示的に付与する
ヘッダのため。STRIDE分析5章でCSRF対策が必須なのは「ブラウザ→閲覧・回答API」行のみで、
「ローカル→公開API」行には無い）。
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_account_from_api_token, get_db
from app.models.account import PublishAccount
from app.schemas.gantt import GanttSnapshotUploadRequest
from app.schemas.vocab import VocabDeckUploadRequest
from app.schemas.vocab_quiz import VocabAnswerListResult, VocabAnswerOut
from app.services import publish_service

router = APIRouter(prefix="/publish", tags=["publish"])


@router.put("/gantt/{local_goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def put_gantt(
    local_goal_id: int,
    body: GanttSnapshotUploadRequest,
    account: PublishAccount = Depends(get_account_from_api_token),
    db: Session = Depends(get_db),
) -> None:
    publish_service.upsert_gantt_snapshot(db, account, local_goal_id, body)


@router.delete("/gantt/{local_goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_gantt(
    local_goal_id: int,
    account: PublishAccount = Depends(get_account_from_api_token),
    db: Session = Depends(get_db),
) -> None:
    publish_service.delete_gantt_snapshot(db, account, local_goal_id)


@router.put("/vocab/{local_deck_id}", status_code=status.HTTP_204_NO_CONTENT)
def put_vocab(
    local_deck_id: int,
    body: VocabDeckUploadRequest,
    account: PublishAccount = Depends(get_account_from_api_token),
    db: Session = Depends(get_db),
) -> None:
    publish_service.upsert_vocab_deck(db, account, local_deck_id, body)


@router.delete("/vocab/{local_deck_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vocab(
    local_deck_id: int,
    account: PublishAccount = Depends(get_account_from_api_token),
    db: Session = Depends(get_db),
) -> None:
    publish_service.delete_vocab_deck(db, account, local_deck_id)


@router.get("/vocab-answers", response_model=VocabAnswerListResult)
def get_vocab_answers(
    account: PublishAccount = Depends(get_account_from_api_token),
    db: Session = Depends(get_db),
) -> VocabAnswerListResult:
    """Web回答履歴のローカル取込（開発Todo_Web版問題集・ガント充実_v1.0 D-7）。アカウント
    単位で全件返す（`publish_service.list_account_vocab_answer_records`のdocstring参照）。
    どの行が未取込かはローカル側が`client_answer_uuid`で判定する。
    """
    records = publish_service.list_account_vocab_answer_records(db, account)
    return VocabAnswerListResult(
        entries=[
            VocabAnswerOut(
                local_deck_id=local_deck_id,
                local_card_id=record.local_card_id,
                is_correct=record.is_correct,
                answered_at=record.answered_at,
                client_answer_uuid=record.client_answer_uuid,
            )
            for record, local_deck_id in records
        ]
    )
