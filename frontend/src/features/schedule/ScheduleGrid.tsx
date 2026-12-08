import { useRef } from 'react'
import { ScheduleGridBody } from './ScheduleGridBody'
import { computeStickyLeftOffsetsRem } from './scheduleColumnLayout'
import type { ScheduleDraft, ScheduleDraftFieldKey, ScheduleDraftItem } from './scheduleDraftTypes'
import type { ScheduleItemFieldErrors } from './scheduleValidation'

export type ScheduleGridProps = {
  draft: ScheduleDraft
  readOnly: boolean
  frozenRowCount: number
  frozenColumnCount: number
  fieldErrorsByItemKey: Record<string, ScheduleItemFieldErrors>
  columnErrorsByKey: Record<string, 'NAME_REQUIRED' | 'DUPLICATE_NAME'>
  columnHasAnyValue: (columnKey: string) => boolean
  onMoveRow: (itemKey: string, offset: number) => void
  onInsertRowBelow: (itemKey: string) => void
  onRemoveRow: (itemKey: string) => void
  onFieldChange: (itemKey: string, field: ScheduleDraftFieldKey, value: string | null) => void
  onStatusChange: (itemKey: string, status: ScheduleDraftItem['status']) => void
  onCellChange: (itemKey: string, columnKey: string, value: string) => void
  onRenameColumn: (columnKey: string, name: string) => void
  onMoveColumn: (columnKey: string, offset: number) => void
  onRemoveColumn: (columnKey: string) => void
}

/**
 * スケジュール表本体（D-02改訂：ガントチャートは別パネル`ScheduleGanttPanel`に分離）。
 * 見出し行＋固定行は`position: sticky; top: 0`の1つのブロックにまとめて重ねる（高さの
 * 実測なしに複数行の固定を正しく積み上げるため）。固定列は各セル（`ScheduleDataRow`等）
 * 側で`position: sticky; left: Xrem`を適用する（列と行のsticky位置は独立に効くため、
 * 角のセルは両方が重なって正しく固定される）。座標の算出は
 * `scheduleColumnLayout.computeStickyLeftOffsetsRem`、描画は`ScheduleGridBody`へ分離
 * している（複雑度対策）。
 */
export function ScheduleGrid({
  draft,
  readOnly,
  frozenRowCount,
  frozenColumnCount,
  fieldErrorsByItemKey,
  columnErrorsByKey,
  columnHasAnyValue,
  onMoveRow,
  onInsertRowBelow,
  onRemoveRow,
  onFieldChange,
  onStatusChange,
  onCellChange,
  onRenameColumn,
  onMoveColumn,
  onRemoveColumn,
}: ScheduleGridProps) {
  const scrollRef = useRef<HTMLDivElement>(null)
  const showRowActions = !readOnly

  const { rowActionsLeftRem, columnLeftOffsetsRem } = computeStickyLeftOffsetsRem(
    draft.columns.length,
    frozenColumnCount,
    showRowActions,
  )

  return (
    <ScheduleGridBody
      scrollRef={scrollRef}
      draft={draft}
      readOnly={readOnly}
      frozenRowCount={frozenRowCount}
      rowActionsLeftRem={rowActionsLeftRem}
      columnLeftOffsetsRem={columnLeftOffsetsRem}
      fieldErrorsByItemKey={fieldErrorsByItemKey}
      columnErrorsByKey={columnErrorsByKey}
      columnHasAnyValue={columnHasAnyValue}
      onMoveRow={onMoveRow}
      onInsertRowBelow={onInsertRowBelow}
      onRemoveRow={onRemoveRow}
      onFieldChange={onFieldChange}
      onStatusChange={onStatusChange}
      onCellChange={onCellChange}
      onRenameColumn={onRenameColumn}
      onMoveColumn={onMoveColumn}
      onRemoveColumn={onRemoveColumn}
    />
  )
}
