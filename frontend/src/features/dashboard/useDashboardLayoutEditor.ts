import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { updateSettings } from '../../api/settings'
import { QUERY_KEYS } from '../../constants/queryKeys'
import {
  DASHBOARD_CARD_DEFAULTS,
  moveDashboardCardDown,
  moveDashboardCardTo,
  moveDashboardCardUp,
  setDashboardCardHidden,
  setDashboardCardSpan,
  type DashboardLayoutCard,
} from './dashboardCardRegistry'

export type DashboardLayoutEditor = {
  isEditing: boolean
  cards: DashboardLayoutCard[]
  startEditing: () => void
  finishEditing: () => void
  resetToDefault: () => void
  moveUp: (id: string) => void
  moveDown: (id: string) => void
  toggleHidden: (id: string, currentHidden: boolean) => void
  changeSpan: (id: string, span: 1 | 2 | 3) => void
  beginDrag: (id: string) => void
  dropOn: (targetId: string) => void
}

/** ダッシュボードのカスタマイズ機能（表示順・幅・表示/非表示、仕様書1.1改87）の編集状態をまとめる。
 * 編集中はこのフックのローカルstateを真実源にして即座に再描画し、各操作のたびに裏で
 * `PATCH /settings`へ保存する（AutostartBannerと同じ「即時ローカル反映＋保存」方式）。保存
 * 成功後は`GET /dashboard`のキャッシュを無効化し、次回表示でサーバーの値と同期する。
 *
 * DashboardPage本体の行数を抑えるための切り出し（CODING_RULES.md「1関数100行以内」）も兼ねる。
 *
 * @param effectiveCards サーバーの保存値を登録表と突き合わせ済みの配置
 *   （`reconcileDashboardLayout`の結果、呼び出し側で算出する）
 */
export function useDashboardLayoutEditor(effectiveCards: DashboardLayoutCard[]): DashboardLayoutEditor {
  const [isEditing, setIsEditing] = useState(false)
  const [draftCards, setDraftCards] = useState<DashboardLayoutCard[] | null>(null)
  const [draggedCardId, setDraggedCardId] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const saveMutation = useMutation({
    mutationFn: (cards: DashboardLayoutCard[]) => updateSettings({ dashboard_layout: { cards } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.dashboard() }),
  })

  const cards = draftCards ?? effectiveCards

  function applyChange(next: DashboardLayoutCard[]) {
    setDraftCards(next)
    saveMutation.mutate(next)
  }

  return {
    isEditing,
    cards,
    // draftCardsは一度でも操作されたら以後ずっと真実源として扱い、編集モードを抜けても
    // クリアしない。PATCH /settings保存後のGET /dashboard再取得が完了する前に編集を終える
    // と、サーバー側がまだ古い値のままのeffectiveCardsへ一瞬戻ってしまう（保存した変更が
    // 消えたように見える）ため。2回目以降のstartEditingでも、既存の下書きがあれば
    // それを優先し、上書きしない（同じ理由）。
    startEditing: () => {
      setDraftCards((current) => current ?? effectiveCards)
      setIsEditing(true)
    },
    finishEditing: () => setIsEditing(false),
    resetToDefault: () => applyChange(DASHBOARD_CARD_DEFAULTS.map((card) => ({ ...card }))),
    moveUp: (id) => applyChange(moveDashboardCardUp(cards, id)),
    moveDown: (id) => applyChange(moveDashboardCardDown(cards, id)),
    toggleHidden: (id, currentHidden) => applyChange(setDashboardCardHidden(cards, id, !currentHidden)),
    changeSpan: (id, span) => applyChange(setDashboardCardSpan(cards, id, span)),
    beginDrag: (id) => setDraggedCardId(id),
    dropOn: (targetId) => {
      if (draggedCardId !== null) {
        applyChange(moveDashboardCardTo(cards, draggedCardId, targetId))
        setDraggedCardId(null)
      }
    },
  }
}
