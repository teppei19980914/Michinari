import { t } from '../../locales/t'
import { ScheduleCustomValueCells } from './ScheduleCustomValueCells'
import { ScheduleDefaultCells } from './ScheduleDefaultCells'
import { ScheduleRowActionsCell } from './ScheduleRowActionsCell'
import { ROW_ACTIONS_WIDTH_REM, stickyStyle } from './scheduleColumnLayout'
import type { ScheduleDraftColumn, ScheduleDraftItem } from './scheduleDraftTypes'
import type { ScheduleItemFieldErrors } from './scheduleValidation'

/**
 * 表（スケジュール）側の1行分（D-02改訂：ガントは別パネル`ScheduleGanttPanel`に分離）。
 * 既定7列は`ScheduleDefaultCells`、行操作列は`ScheduleRowActionsCell`へ分離している。
 * 固定列は`position: sticky`（左位置は呼び出し側の`scheduleColumnLayout.
 * computeStickyLeftOffsetsRem`で算出済み）、行の高さは`flex`の兄弟要素として自然に揃う
 * （D-16、別途の高さ合わせ不要）。
 * `rowNumber`（1始まりの連番、`ScheduleGanttPanel`のラベル列と同じ値）は行操作列に常時
 * 表示する（閲覧のみの目標で行操作ボタンが無い場合も表示するため、`ScheduleRowActionsCell`
 * ではなくここに置く）。同名の作業項目が複数あってもガントチャートの行と対応付けられる
 * ようにするため（利用者指摘）。
 */
export function ScheduleDataRow({
  item,
  customColumns,
  readOnly,
  canMoveUp,
  canMoveDown,
  fieldErrors,
  rowActionsLeftRem,
  columnLeftOffsetsRem,
  rowNumber,
  onMoveUp,
  onMoveDown,
  onInsertBelow,
  onDelete,
  onFieldChange,
  onStatusChange,
  onCellChange,
}: {
  item: ScheduleDraftItem
  customColumns: ScheduleDraftColumn[]
  readOnly: boolean
  canMoveUp: boolean
  canMoveDown: boolean
  fieldErrors: ScheduleItemFieldErrors | undefined
  rowActionsLeftRem: number | null
  columnLeftOffsetsRem: (number | null)[]
  rowNumber: number
  onMoveUp: () => void
  onMoveDown: () => void
  onInsertBelow: () => void
  onDelete: () => void
  onFieldChange: Parameters<typeof ScheduleDefaultCells>[0]['onFieldChange']
  onStatusChange: (status: ScheduleDraftItem['status']) => void
  onCellChange: (columnKey: string, value: string) => void
}) {
  return (
    <div
      className="flex items-stretch border-b border-border"
      data-testid="schedule-data-row"
      data-item-key={item.key}
    >
      <div
        className="flex shrink-0 flex-col items-center justify-center gap-0.5 bg-surface p-1"
        style={{ width: `${ROW_ACTIONS_WIDTH_REM}rem`, ...stickyStyle(rowActionsLeftRem) }}
      >
        <span
          data-testid="schedule-row-number"
          aria-label={t('schedule.columns.rowNumberAria', { number: rowNumber })}
          className="text-xs text-text-muted"
        >
          {rowNumber}
        </span>
        <ScheduleRowActionsCell
          readOnly={readOnly}
          canMoveUp={canMoveUp}
          canMoveDown={canMoveDown}
          onMoveUp={onMoveUp}
          onMoveDown={onMoveDown}
          onInsertBelow={onInsertBelow}
          onDelete={onDelete}
        />
      </div>

      <ScheduleDefaultCells
        item={item}
        readOnly={readOnly}
        errors={fieldErrors ?? {}}
        leftOffsetsRem={columnLeftOffsetsRem}
        onFieldChange={onFieldChange}
        onStatusChange={onStatusChange}
      />

      <ScheduleCustomValueCells
        item={item}
        customColumns={customColumns}
        readOnly={readOnly}
        columnLeftOffsetsRem={columnLeftOffsetsRem}
        onCellChange={onCellChange}
      />
    </div>
  )
}
