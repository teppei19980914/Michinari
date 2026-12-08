import { Button } from '../../components/Button'
import { t } from '../../locales/t'
import { ScheduleGrid, type ScheduleGridProps } from './ScheduleGrid'
import type { ScheduleCsvRowError, ScheduleCsvRowInput } from './scheduleCsvImport'
import type { ScheduleDraft, ScheduleDraftItem } from './scheduleDraftTypes'

type ScheduleGridRowHandlers = Pick<
  ScheduleGridProps,
  | 'onMoveRow'
  | 'onInsertRowBelow'
  | 'onRemoveRow'
  | 'onFieldChange'
  | 'onStatusChange'
  | 'onCellChange'
  | 'onRenameColumn'
  | 'onMoveColumn'
  | 'onRemoveColumn'
>

function buildPreviewDraft(draft: ScheduleDraft, pendingRows: ScheduleCsvRowInput[]): ScheduleDraft {
  const previewItems: ScheduleDraftItem[] = pendingRows.map((row, index) => ({
    key: `csv-preview:${index}`,
    id: null,
    tempKey: `csv-preview:${index}`,
    cells: Object.fromEntries(draft.columns.map((column) => [column.key, ''])),
    ...row,
  }))
  return { ...draft, items: [...draft.items, ...previewItems] }
}

/** CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）の、取り込みエラー一覧または
 * 確認前のプレビュー（実際の`ScheduleGrid`を読み取り専用で表示）。`ScheduleTab`を1関数
 * 100行以内に収めるための分離（CODING_RULES.md「保守性（複雑度）」）。1行でも不正なら
 * 全件を取り込まない設計のため、エラーとプレビューは排他的に表示する。 */
export function ScheduleCsvImportPanel({
  fileError,
  rowErrors,
  pendingRows,
  draft,
  frozenRowCount,
  frozenColumnCount,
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
  onDismissErrors,
  onCancelPreview,
  onConfirm,
}: {
  fileError: string | null
  rowErrors: ScheduleCsvRowError[]
  pendingRows: ScheduleCsvRowInput[] | null
  draft: ScheduleDraft
  frozenRowCount: number
  frozenColumnCount: number
  columnHasAnyValue: ScheduleGridProps['columnHasAnyValue']
  onDismissErrors: () => void
  onCancelPreview: () => void
  onConfirm: () => void
} & ScheduleGridRowHandlers) {
  const hasErrors = fileError !== null || rowErrors.length > 0

  if (hasErrors) {
    return (
      <div className="flex flex-col gap-2 rounded-md border border-danger-text bg-surface-muted p-3">
        <p className="text-sm font-medium text-danger-text">{t('schedule.csvImport.errorsTitle')}</p>
        {fileError && <p className="text-sm text-danger-text">{fileError}</p>}
        {rowErrors.length > 0 && (
          <ul className="flex flex-col gap-1 text-xs text-danger-text">
            {rowErrors.map((rowError) => (
              <li key={rowError.rowNumber}>
                {t('schedule.csvImport.rowErrorLabel', {
                  row: rowError.rowNumber,
                  message: rowError.messages.join(t('common.listSeparator')),
                })}
              </li>
            ))}
          </ul>
        )}
        <div>
          <Button variant="secondary" onClick={onDismissErrors}>
            {t('common.action.close')}
          </Button>
        </div>
      </div>
    )
  }

  if (pendingRows === null) {
    return null
  }

  return (
    <div className="flex flex-col gap-2 rounded-md border border-border bg-surface-muted p-3">
      <p className="text-sm font-medium text-text-primary">
        {t('schedule.csvImport.previewTitle', { count: pendingRows.length })}
      </p>
      <p className="text-sm text-text-secondary">{t('schedule.csvImport.previewNote')}</p>
      <ScheduleGrid
        draft={buildPreviewDraft(draft, pendingRows)}
        readOnly
        frozenRowCount={frozenRowCount}
        frozenColumnCount={frozenColumnCount}
        fieldErrorsByItemKey={{}}
        columnErrorsByKey={{}}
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
      <div className="flex gap-2">
        <Button variant="primary" onClick={onConfirm}>
          {t('common.action.add')}
        </Button>
        <Button variant="secondary" onClick={onCancelPreview}>
          {t('common.action.cancel')}
        </Button>
      </div>
    </div>
  )
}
