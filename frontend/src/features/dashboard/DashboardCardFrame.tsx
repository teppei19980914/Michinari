import type { DragEvent, ReactNode } from 'react'
import { t } from '../../locales/t'

type Span = 1 | 2 | 3

type DashboardCardFrameProps = {
  /** 編集リスト・aria-label用のローカライズ済みカード名。 */
  cardLabel: string
  span: Span
  hidden: boolean
  isFirst: boolean
  isLast: boolean
  onMoveUp: () => void
  onMoveDown: () => void
  onToggleHidden: () => void
  onChangeSpan: (span: Span) => void
  /** HTML5標準のドラッグ&ドロップ（新規npm依存を増やさない、仕様書1.1改87設計メモ）。
   * 上下ボタンと機能が重複するが、より直感的な並び替え手段として併設する。 */
  onDragStart: () => void
  onDragOver: (event: DragEvent<HTMLDivElement>) => void
  onDrop: () => void
  children: ReactNode
}

const WIDTH_OPTIONS: { span: Span; labelKey: string }[] = [
  { span: 1, labelKey: 'dashboard.layoutEditor.widthSmall' },
  { span: 2, labelKey: 'dashboard.layoutEditor.widthMedium' },
  { span: 3, labelKey: 'dashboard.layoutEditor.widthLarge' },
]

/** ダッシュボードのカスタマイズ機能（編集モード）で各カードを包む枠（仕様書1.1改87）。
 * 並び替え（ドラッグ＋上下ボタンの二重の手段）・幅変更・表示/非表示トグルを提供する。
 * 非表示中のカードも内容を薄く表示したまま残す（何を隠しているか利用者が確認できるように
 * するため、通常表示〈編集モード外〉では描画自体をスキップする点とは異なる）。 */
export function DashboardCardFrame({
  cardLabel,
  span,
  hidden,
  isFirst,
  isLast,
  onMoveUp,
  onMoveDown,
  onToggleHidden,
  onChangeSpan,
  onDragStart,
  onDragOver,
  onDrop,
  children,
}: DashboardCardFrameProps) {
  return (
    <div
      draggable
      onDragStart={onDragStart}
      onDragOver={(event) => {
        event.preventDefault()
        onDragOver(event)
      }}
      onDrop={(event) => {
        event.preventDefault()
        onDrop()
      }}
      className="rounded-lg border-2 border-dashed border-border-strong p-2"
    >
      <div className="mb-2 flex flex-wrap items-center gap-2 text-xs">
        <span
          aria-hidden="true"
          className="cursor-grab select-none text-text-faint"
          title={t('dashboard.layoutEditor.dragHandleLabel', { card: cardLabel })}
        >
          ⠿
        </span>
        <span className="font-medium text-text-secondary">{cardLabel}</span>
        {hidden && (
          <span className="rounded bg-warning-bg px-1.5 py-0.5 text-warning-text-subtle">
            {t('dashboard.layoutEditor.hiddenBadge')}
          </span>
        )}
        <div className="ml-auto flex items-center gap-1">
          <button
            type="button"
            onClick={onMoveUp}
            disabled={isFirst}
            aria-label={t('dashboard.layoutEditor.moveUp', { card: cardLabel })}
            className="rounded border border-border-strong px-1.5 py-0.5 disabled:opacity-30"
          >
            ↑
          </button>
          <button
            type="button"
            onClick={onMoveDown}
            disabled={isLast}
            aria-label={t('dashboard.layoutEditor.moveDown', { card: cardLabel })}
            className="rounded border border-border-strong px-1.5 py-0.5 disabled:opacity-30"
          >
            ↓
          </button>
          <label className="flex items-center gap-1">
            {t('dashboard.layoutEditor.widthLabel')}
            <select
              value={span}
              onChange={(event) => onChangeSpan(Number(event.target.value) as Span)}
              className="rounded border border-border-strong bg-surface px-1 py-0.5"
            >
              {WIDTH_OPTIONS.map((option) => (
                <option key={option.span} value={option.span}>
                  {t(option.labelKey)}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={onToggleHidden}
            aria-label={
              hidden
                ? t('dashboard.layoutEditor.show', { card: cardLabel })
                : t('dashboard.layoutEditor.hide', { card: cardLabel })
            }
            className="rounded border border-border-strong px-1.5 py-0.5"
          >
            {hidden ? t('dashboard.layoutEditor.showShort') : t('dashboard.layoutEditor.hideShort')}
          </button>
        </div>
      </div>
      <div className={hidden ? 'pointer-events-none opacity-40' : undefined}>{children}</div>
    </div>
  )
}
