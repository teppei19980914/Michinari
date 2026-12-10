import { useState } from 'react'
import { t } from '../../locales/t'
import { downloadBlob } from '../../utils/downloadBlob'
import { parseScheduleCsv, type ScheduleCsvRowError, type ScheduleCsvRowInput } from './scheduleCsvImport'
import { buildScheduleCsvTemplate } from './scheduleCsvTemplate'
import type { useScheduleEditorState } from './useScheduleEditorState'

/**
 * CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）のテンプレート配布・取り込み
 * フローの状態管理。`ScheduleTab`を1関数100行以内に収めるための分離
 * （CODING_RULES.md「保守性（複雑度）」）。新規バックエンドAPIは追加せず、検証済みの行を
 * ドラフトへ追加する（`appendRows`）だけで、確定（保存）は既存の「保存」ボタンに委ねる。
 */
export function useScheduleCsvImport(editor: ReturnType<typeof useScheduleEditorState>) {
  const [fileError, setFileError] = useState<string | null>(null)
  const [rowErrors, setRowErrors] = useState<ScheduleCsvRowError[]>([])
  const [pendingRows, setPendingRows] = useState<ScheduleCsvRowInput[] | null>(null)

  function downloadTemplate() {
    const blob = new Blob([buildScheduleCsvTemplate()], { type: 'text/csv;charset=utf-8' })
    downloadBlob(blob, t('schedule.csvImport.templateFilename'))
  }

  async function handleFileSelected(file: File) {
    if (editor.today === null || editor.draft === null || editor.maxItems === null) return
    const text = await file.text()
    const result = parseScheduleCsv(text, editor.today, editor.draft.items.length, editor.maxItems)
    if (!result.ok) {
      setFileError(result.fileError)
      setRowErrors(result.rowErrors)
      setPendingRows(null)
      return
    }
    setFileError(null)
    setRowErrors([])
    setPendingRows(result.rows)
  }

  function dismissErrors() {
    setFileError(null)
    setRowErrors([])
  }

  function cancelPreview() {
    setPendingRows(null)
  }

  function confirmImport() {
    if (!pendingRows) return
    editor.appendRows(pendingRows)
    setPendingRows(null)
  }

  return {
    fileError,
    rowErrors,
    pendingRows,
    downloadTemplate,
    handleFileSelected,
    dismissErrors,
    cancelPreview,
    confirmImport,
  }
}
