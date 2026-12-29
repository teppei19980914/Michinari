"""閲覧API（ガント・単語帳・問題集カード一覧）。セッションCookie必須、account_idで常に
フィルタ（開発Todo_Web公開_v1.0 単位2、D-21。開発Todo_Web版問題集・ガント充実_v1.0 単位Bで
問題集まわりを作り直し。単語帳の分割保存統合表示はD-42）。

カード一覧（`/vocab/{local_deck_id}/cards-with-stats`）は正解番号に相当する秘匿情報を含めない
設計を維持する（D-07の精神、`app/schemas/vocab_quiz.py`のdocstring参照）。

単語帳関連のパスパラメータは`local_deck_id`（D-42）：単語帳は分割保存されうるため、
`view_service.VocabDeckGroup`が同一`local_deck_id`の全チャンクを束ねて1つの論理デッキとして
返す（`app/schemas/vocab.py`の`VocabDeckListItem`/`VocabDeckDetail`のdocstring参照）。
"""

import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_account, get_db
from app.models.account import PublishAccount
from app.schemas.gantt import GanttSnapshotDetail, GanttSnapshotListItem
from app.schemas.vocab import VocabDeckDetail, VocabDeckListItem
from app.schemas.vocab_quiz import VocabCardsWithStatsResult, VocabCardWithStats
from app.services import view_service

router = APIRouter(prefix="/view", tags=["view"])


@router.get("/goals", response_model=list[GanttSnapshotListItem])
def list_goals(
    account: PublishAccount = Depends(get_current_account), db: Session = Depends(get_db)
) -> list:
    return view_service.list_gantt_snapshots(db, account)


@router.get("/gantt/{snapshot_id}", response_model=GanttSnapshotDetail)
def get_gantt(
    snapshot_id: int,
    account: PublishAccount = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> GanttSnapshotDetail:
    snapshot = view_service.get_gantt_snapshot(db, account, snapshot_id)
    return GanttSnapshotDetail(
        id=snapshot.id,
        local_goal_id=snapshot.local_goal_id,
        goal_name=snapshot.goal_name,
        items=json.loads(snapshot.items_json),
        columns=json.loads(snapshot.columns_json),
        cells=json.loads(snapshot.cells_json),
        holidays=view_service.decode_holidays(snapshot.holidays_json),
        updated_at=snapshot.updated_at,
    )


@router.get("/vocab-decks", response_model=list[VocabDeckListItem])
def list_vocab_decks(
    account: PublishAccount = Depends(get_current_account), db: Session = Depends(get_db)
) -> list[VocabDeckListItem]:
    groups = view_service.list_vocab_decks(db, account)
    return [
        VocabDeckListItem(
            id=group.local_deck_id,
            local_deck_id=group.local_deck_id,
            deck_name=group.deck_name,
            card_count=group.card_count,
            updated_at=group.updated_at,
        )
        for group in groups
    ]


@router.get("/vocab/{local_deck_id}", response_model=VocabDeckDetail)
def get_vocab(
    local_deck_id: int,
    account: PublishAccount = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> VocabDeckDetail:
    group = view_service.get_vocab_deck_group(db, account, local_deck_id)
    return VocabDeckDetail(
        id=group.local_deck_id,
        local_deck_id=group.local_deck_id,
        deck_name=group.deck_name,
        cards=[card for chunk in group.chunks for card in json.loads(chunk.cards_json)],
        updated_at=group.updated_at,
    )


@router.get("/vocab/{local_deck_id}/cards-with-stats", response_model=VocabCardsWithStatsResult)
def get_vocab_cards_with_stats(
    local_deck_id: int,
    filter_key: str = Query(default="ALL", alias="filter"),
    card_type: str = Query(default="ALL"),
    account: PublishAccount = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> VocabCardsWithStatsResult:
    """絞り込み済みのカード一覧＋正誤件数の集計（開発Todo_Web版問題集・ガント充実_v1.0
    D-4）。`filter`はワードノートと同じ7値（`vocab_card_filter_service`参照）、`card_type`は
    `ALL`/`TERM`/`SITUATION`。
    """
    _group, cards, stats_by_card = view_service.list_filtered_vocab_cards(
        db, account, local_deck_id, filter_key=filter_key, card_type_filter=card_type
    )
    return VocabCardsWithStatsResult(
        cards=[
            VocabCardWithStats(
                **card,
                answered_count=(
                    stats_by_card[card["local_card_id"]].correct_count
                    + stats_by_card[card["local_card_id"]].incorrect_count
                ),
                correct_count=stats_by_card[card["local_card_id"]].correct_count,
            )
            for card in cards
        ]
    )
