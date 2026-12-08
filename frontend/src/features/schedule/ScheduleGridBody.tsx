import type { RefObject } from 'react'
import { ScheduleDataRow } from './ScheduleDataRow'
import { ScheduleFixedColumnsHeader } from './ScheduleFixedColumnsHeader'
import { buildScheduleRowProps } from './buildScheduleRowProps'
import type {
  ScheduleDraft,
  ScheduleDraftFieldKey,
  ScheduleDraftItem,
} from './scheduleDraftTypes'
import type { ScheduleItemFieldErrors } from './scheduleValidation'

type ScheduleGridBodyProps = {
  scrollRef: RefObject<HTMLDivElement | null>
  draft: ScheduleDraft
  readOnly: boolean
  frozenRowCount: number
  rowActionsLeftRem: number | null
  columnLeftOffsetsRem: (number | null)[]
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

/** `ScheduleGrid`の描画部分（算出済みの座標一式を受け取るだけ）。複雑度対策で分離。
 * ガントチャートは別パネル`ScheduleGanttPanel`に分離している（D-02改訂）。 */
export function ScheduleGridBody({
  scrollRef,
  draft,
  readOnly,
  frozenRowCount,
  rowActionsLeftRem,
  columnLeftOffsetsRem,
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
}: ScheduleGridBodyProps) {
  const frozenItems = draft.items.slice(0, frozenRowCount)
  const scrollableItems = draft.items.slice(frozenRowCount)

  const rowProps = (item: ScheduleDraftItem, index: number) =>
    buildScheduleRowProps({
      item,
      index,
      itemCount: draft.items.length,
      customColumns: draft.columns,
      readOnly,
      fieldErrorsByItemKey,
      rowActionsLeftRem,
      columnLeftOffsetsRem,
      onMoveRow,
      onInsertRowBelow,
      onRemoveRow,
      onFieldChange,
      onStatusChange,
      onCellChange,
    })

  return (
    <div ref={scrollRef} className="overflow-x-auto" data-testid="schedule-grid-scroll">
      <div className="sticky top-0 z-20 bg-surface">
        <ScheduleFixedColumnsHeader
          customColumns={draft.columns}
          readOnly={readOnly}
          rowActionsLeftRem={rowActionsLeftRem}
          columnLeftOffsetsRem={columnLeftOffsetsRem}
          columnErrorsByKey={columnErrorsByKey}
          columnHasAnyValue={columnHasAnyValue}
          onRenameColumn={onRenameColumn}
          onMoveColumn={onMoveColumn}
          onRemoveColumn={onRemoveColumn}
        />
        {frozenItems.map((item, index) => (
          <ScheduleDataRow key={item.key} {...rowProps(item, index)} />
        ))}
      </div>

      {scrollableItems.map((item, index) => (
        <ScheduleDataRow key={item.key} {...rowProps(item, index + frozenRowCount)} />
      ))}
    </div>
  )
}
