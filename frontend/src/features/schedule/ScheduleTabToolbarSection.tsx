import { ScheduleCsvImportPanel } from './ScheduleCsvImportPanel'
import { ScheduleToolbar, type ScheduleToolbarProps } from './ScheduleToolbar'
import type { ScheduleGridProps } from './ScheduleGrid'
import type { ScheduleDraft } from './scheduleDraftTypes'
import type { useScheduleCsvImport } from './useScheduleCsvImport'

/** ツールバーと、CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）のエラー一覧・
 * プレビューの表示をまとめる。`ScheduleTab`を1関数100行以内に収めるための分離
 * （CODING_RULES.md「保守性（複雑度）」）。 */
export function ScheduleTabToolbarSection({
  csvImport,
  draft,
  columnHasAnyValue,
  ...toolbarProps
}: Omit<ScheduleToolbarProps, 'onDownloadCsvTemplate' | 'onImportCsvFile'> & {
  csvImport: ReturnType<typeof useScheduleCsvImport>
  draft: ScheduleDraft
  columnHasAnyValue: ScheduleGridProps['columnHasAnyValue']
}) {
  return (
    <>
      <ScheduleToolbar
        {...toolbarProps}
        onDownloadCsvTemplate={csvImport.downloadTemplate}
        onImportCsvFile={csvImport.handleFileSelected}
      />
      {!toolbarProps.readOnly && (
        <ScheduleCsvImportPanel
          fileError={csvImport.fileError}
          rowErrors={csvImport.rowErrors}
          pendingRows={csvImport.pendingRows}
          draft={draft}
          frozenRowCount={toolbarProps.frozenRowCount}
          frozenColumnCount={toolbarProps.frozenColumnCount}
          columnHasAnyValue={columnHasAnyValue}
          onDismissErrors={csvImport.dismissErrors}
          onCancelPreview={csvImport.cancelPreview}
          onConfirm={csvImport.confirmImport}
        />
      )}
    </>
  )
}
