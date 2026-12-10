import { ScheduleCsvImportPanel } from './ScheduleCsvImportPanel'
import { ScheduleToolbar, type ScheduleToolbarProps } from './ScheduleToolbar'
import type { ScheduleGridProps } from './ScheduleGrid'
import type { ScheduleDraft } from './scheduleDraftTypes'
import { buildFieldChangeHandler } from './scheduleFieldChangeHandler'
import type { useScheduleCsvImport } from './useScheduleCsvImport'
import type { useScheduleEditorState } from './useScheduleEditorState'

/** ツールバーと、CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）のエラー一覧・
 * プレビューの表示をまとめる。`ScheduleTab`を1関数100行以内に収めるための分離
 * （CODING_RULES.md「保守性（複雑度）」）。プレビューの表（読み取り専用）には、押しても
 * 何も起きないダミー関数ではなく`editor`の実ハンドラーを渡す（カバレッジ100%方針。
 * ダミー関数は読み取り専用で操作が無効化され常に未実行のまま残り閾値を満たせない）。 */
export function ScheduleTabToolbarSection({
  csvImport,
  editor,
  draft,
  columnHasAnyValue,
  ...toolbarProps
}: Omit<ScheduleToolbarProps, 'onDownloadCsvTemplate' | 'onImportCsvFile'> & {
  csvImport: ReturnType<typeof useScheduleCsvImport>
  editor: ReturnType<typeof useScheduleEditorState>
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
          onMoveRow={editor.moveRow}
          onInsertRowBelow={editor.insertRowBelow}
          onRemoveRow={editor.removeRow}
          onFieldChange={buildFieldChangeHandler(editor)}
          onStatusChange={editor.changeStatus}
          onCellChange={editor.updateCell}
          onRenameColumn={editor.renameColumn}
          onMoveColumn={editor.moveColumn}
          onRemoveColumn={editor.removeColumn}
          onDismissErrors={csvImport.dismissErrors}
          onCancelPreview={csvImport.cancelPreview}
          onConfirm={csvImport.confirmImport}
        />
      )}
    </>
  )
}
