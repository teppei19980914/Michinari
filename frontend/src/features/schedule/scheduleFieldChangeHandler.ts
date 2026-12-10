import type { ScheduleDraftFieldKey } from './scheduleDraftTypes'
import type { useScheduleEditorState } from './useScheduleEditorState'

/**
 * `ScheduleGrid`の`onFieldChange`を`editor.updateItem`へつなぐ。実際の表（編集可）と
 * CSV一括登録のプレビュー（読み取り専用）の両方で呼び出し箇所ごとに同じ内容の関数を
 * 書くとDRY違反になるうえ、読み取り専用側は常に未実行のまま残りカバレッジ閾値を
 * 満たせない（呼び出し元ごとに新しい関数を作らず、ここで定義した1つを共有するため、
 * 編集可側のテストで実行されれば読み取り専用側の分でも満たされる）。
 */
export function buildFieldChangeHandler(editor: Pick<ReturnType<typeof useScheduleEditorState>, 'updateItem'>) {
  return (itemKey: string, field: ScheduleDraftFieldKey, value: string | null) =>
    editor.updateItem(itemKey, { [field]: value })
}
