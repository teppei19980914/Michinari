import type { DashboardRead } from '../../api/dashboard'

export type DashboardLayoutCard = DashboardRead['layout_cards'][number]

/** ダッシュボードのカスタマイズ機能（表示順・幅・表示/非表示）で動かせるカードのid一覧
 * （仕様書1.1改87）。バックエンド（`app_setting`の`dashboard.layout_cards`）はこのidの意味づけを
 * 持たない単純なストアのため、カードの種類はここだけが知っている（CLAUDE.md
 * 「サービス層でのビジネスロジック」と同じ発想で、意味づけをAPI境界の手前に閉じ込める）。
 *
 * 本日の状態（報告ボタン）・各種バナー・GoalTabBarは常に固定表示する対象外のカードであり、
 * ここには含めない（報告ボタンを誤って隠せると致命的なため）。 */
export const DASHBOARD_CARD_IDS = [
  'todayMessage',
  'todaySchedule',
  'stats',
  'goalCards',
  'weeklyRecap',
  'calendar',
  'quiz',
  'onThisDay',
] as const

export type DashboardCardId = (typeof DASHBOARD_CARD_IDS)[number]

/** 3カラムグリッド中の占有幅（1〜3）の既定値。既定順はこの並びのまま
 * （「本日の一言」「目標カード」は全幅、残りは2幅・1幅のペアが自然にbento状に並ぶ）。 */
export const DASHBOARD_CARD_DEFAULTS: readonly DashboardLayoutCard[] = [
  { id: 'todayMessage', span: 3, hidden: false },
  { id: 'todaySchedule', span: 2, hidden: false },
  { id: 'stats', span: 1, hidden: false },
  { id: 'goalCards', span: 3, hidden: false },
  { id: 'weeklyRecap', span: 2, hidden: false },
  { id: 'calendar', span: 1, hidden: false },
  { id: 'quiz', span: 2, hidden: false },
  { id: 'onThisDay', span: 1, hidden: false },
]

function isKnownCardId(id: string): id is DashboardCardId {
  return (DASHBOARD_CARD_IDS as readonly string[]).includes(id)
}

function defaultFor(id: DashboardCardId): DashboardLayoutCard {
  return DASHBOARD_CARD_DEFAULTS.find((card) => card.id === id) as DashboardLayoutCard
}

/** サーバーに保存済みの配置と、現在の登録表（`DASHBOARD_CARD_IDS`）を突き合わせる
 * （将来のカード追加・削除に強くするため、仕様書1.1改87設計メモ）。
 *
 * - `saved`に登場する既知idは、その順序・span・hiddenをそのまま尊重する
 * - 登録表にあって`saved`に無いid（アプリ更新で新しく増えたカード）は末尾へ既定値で補う
 * - `saved`にあるが登録表に無いid（アプリ更新で無くなったカード）は無視する
 *
 * 純粋関数（APIへのアクセスを持たない）のため、サーバーに古い設定が残っていても・
 * 新しいカードが増えても画面が壊れないことをユニットテストだけで確認できる。 */
export function reconcileDashboardLayout(
  saved: readonly DashboardLayoutCard[],
): DashboardLayoutCard[] {
  const knownSaved = saved.filter((card) => isKnownCardId(card.id))
  const savedIds = new Set(knownSaved.map((card) => card.id))
  const missing = DASHBOARD_CARD_IDS.filter((id) => !savedIds.has(id)).map(defaultFor)
  return [...knownSaved, ...missing]
}

/** 編集モードの各操作（並び替え・幅変更・表示/非表示）を適用した新しい配列を返す。
 * いずれも対象idが配列に無ければ何もしない（配列を変えずそのまま返す、呼び出し側が
 * 都度存在確認をしなくて済むようにするため）。元の配列は変更しない（イミュータブル、
 * TanStack Queryのキャッシュを直接書き換えない）。 */
function swapWithNeighbor(
  cards: readonly DashboardLayoutCard[],
  id: string,
  direction: -1 | 1,
): DashboardLayoutCard[] {
  const index = cards.findIndex((card) => card.id === id)
  const neighborIndex = index + direction
  if (index === -1 || neighborIndex < 0 || neighborIndex >= cards.length) {
    return [...cards]
  }
  const next = [...cards]
  ;[next[index], next[neighborIndex]] = [next[neighborIndex], next[index]]
  return next
}

export function moveDashboardCardUp(
  cards: readonly DashboardLayoutCard[],
  id: string,
): DashboardLayoutCard[] {
  return swapWithNeighbor(cards, id, -1)
}

export function moveDashboardCardDown(
  cards: readonly DashboardLayoutCard[],
  id: string,
): DashboardLayoutCard[] {
  return swapWithNeighbor(cards, id, 1)
}

/** ドラッグ&ドロップ: `draggedId`のカードを`targetId`の位置へ移動する。 */
export function moveDashboardCardTo(
  cards: readonly DashboardLayoutCard[],
  draggedId: string,
  targetId: string,
): DashboardLayoutCard[] {
  const from = cards.findIndex((card) => card.id === draggedId)
  const to = cards.findIndex((card) => card.id === targetId)
  if (from === -1 || to === -1 || from === to) {
    return [...cards]
  }
  const next = [...cards]
  const [moved] = next.splice(from, 1)
  next.splice(to, 0, moved)
  return next
}

export function setDashboardCardHidden(
  cards: readonly DashboardLayoutCard[],
  id: string,
  hidden: boolean,
): DashboardLayoutCard[] {
  return cards.map((card) => (card.id === id ? { ...card, hidden } : card))
}

export function setDashboardCardSpan(
  cards: readonly DashboardLayoutCard[],
  id: string,
  span: number,
): DashboardLayoutCard[] {
  return cards.map((card) => (card.id === id ? { ...card, span } : card))
}
