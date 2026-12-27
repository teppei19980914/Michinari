import type { ReactNode } from 'react'
import { DashboardCardFrame } from './DashboardCardFrame'
import type { DashboardLayoutCard } from './dashboardCardRegistry'

/** 3カラムグリッド中の占有幅（1〜3）→ Tailwindクラスの対応表。`lg:col-span-${n}`のような
 * 動的な文字列組み立てはTailwind v4の自動クラス検出に乗らないため、リテラルな対応表で
 * 静的に持つ（frontend/src/index.cssの`@source`明示登録の注意書きと同じ理由）。 */
const SPAN_CLASS: Record<number, string> = {
  1: 'lg:col-span-1',
  2: 'lg:col-span-2',
  3: 'lg:col-span-3',
}

type DashboardCardSlotProps = {
  card: DashboardLayoutCard
  label: string
  isEditing: boolean
  isFirst: boolean
  isLast: boolean
  onMoveUp: () => void
  onMoveDown: () => void
  onToggleHidden: () => void
  onChangeSpan: (span: 1 | 2 | 3) => void
  onDragStart: () => void
  onDrop: () => void
  children: ReactNode
}

/** ダッシュボードのグリッド内の1カード分の枠（仕様書1.1改87）。幅クラスの適用と、編集モード中のみ
 * `DashboardCardFrame`で包む分岐をここに集約する（DashboardPage本体の行数を抑える、
 * CODING_RULES.md「1関数100行以内」）。 */
export function DashboardCardSlot({
  card,
  label,
  isEditing,
  isFirst,
  isLast,
  onMoveUp,
  onMoveDown,
  onToggleHidden,
  onChangeSpan,
  onDragStart,
  onDrop,
  children,
}: DashboardCardSlotProps) {
  const body = isEditing ? (
    <DashboardCardFrame
      cardLabel={label}
      span={card.span as 1 | 2 | 3}
      hidden={card.hidden}
      isFirst={isFirst}
      isLast={isLast}
      onMoveUp={onMoveUp}
      onMoveDown={onMoveDown}
      onToggleHidden={onToggleHidden}
      onChangeSpan={onChangeSpan}
      onDragStart={onDragStart}
      onDragOver={() => undefined}
      onDrop={onDrop}
    >
      {children}
    </DashboardCardFrame>
  ) : (
    children
  )

  return <div className={SPAN_CLASS[card.span] ?? SPAN_CLASS[1]}>{body}</div>
}
