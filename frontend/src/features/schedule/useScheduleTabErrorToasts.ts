import { useEffect } from 'react'
import { useToast } from '../../components/toastContext'
import { t } from '../../locales/t'
import type { useScheduleEditorState } from './useScheduleEditorState'
import type { useScheduleRevision } from './useScheduleRevision'

/** `ScheduleTab`のトースト（保存の成功・失敗、修正案の生成・判断の失敗）を1箇所にまとめる。
 * `ScheduleTab`を1関数100行以内に収めるための分離（CODING_RULES.md「保守性（複雑度）」）。
 * 保存成功は他画面の保存ボタンと同じ`common.saveSucceeded`トーストに揃える（利用者指摘：
 * 保存ボタンを押したあと保存できたか分かりづらい。他画面はこのトーストを出しているが、
 * スケジュールタブだけ漏れていた）。 */
export function useScheduleTabErrorToasts(
  editor: ReturnType<typeof useScheduleEditorState>,
  revision: ReturnType<typeof useScheduleRevision>,
) {
  const { showApiError, showToast } = useToast()

  useEffect(() => {
    if (editor.saveError && !editor.conflict) {
      showApiError(editor.saveError)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editor.saveError, editor.conflict])

  useEffect(() => {
    // `saveMutation.isSuccess`（`editor.saveSucceeded`）はmutate()のたびにfalse→trueと
    // 遷移するため（React Queryの仕様、保留中はfalseに戻る）、trueになった時だけ発火する
    // このeffectで多重表示にはならない。
    if (editor.saveSucceeded) {
      showToast(t('common.saveSucceeded'))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editor.saveSucceeded])

  useEffect(() => {
    if (revision.requestError) {
      showApiError(revision.requestError)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revision.requestError])

  useEffect(() => {
    if (revision.decideError) {
      showApiError(revision.decideError)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revision.decideError])
}
