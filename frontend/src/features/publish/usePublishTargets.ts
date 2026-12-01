/** `PublishTargetsSection`の状態・ミューテーションをまとめるフック（選択→確認→公開、
 * 公開停止、同期）。CODING_RULES.md「保守性（複雑度）」の1関数100行の目安に収めるため
 * コンポーネント本体から分離した（`useExamGoalWizard.ts`と同じ考え方）。
 */
import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { t } from '../../locales/t'
import { useToast } from '../../components/toastContext'
import {
  importRemoteAnswers,
  publishTargets,
  syncAllPublished,
  unpublishTarget,
  type PublishTargetRead,
  type PublishTargetType,
} from '../../api/publish'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { keyForTarget, publishTargetKey } from './publishTargetKey'

export function usePublishTargets(targets: PublishTargetRead[]) {
  const queryClient = useQueryClient()
  const { showToast, showApiError } = useToast()
  const [mode, setMode] = useState<'select' | 'confirm'>('select')
  const [selectedKeys, setSelectedKeys] = useState<Set<string>>(new Set())
  const [stoppingKey, setStoppingKey] = useState<string | null>(null)

  const selectedTargets = targets.filter((target) => selectedKeys.has(keyForTarget(target)))

  const invalidateTargets = () =>
    queryClient.invalidateQueries({ queryKey: QUERY_KEYS.publishTargets() })

  const publishMutation = useMutation({
    mutationFn: () =>
      publishTargets(
        selectedTargets.map((target) => ({
          target_type: target.target_type,
          local_id: target.local_id,
        })),
      ),
    meta: { overlay: 'saving' },
    onSuccess: () => {
      invalidateTargets()
      setSelectedKeys(new Set())
      setMode('select')
      showToast(t('publish.targets.publishSucceeded'))
    },
    onError: showApiError,
  })

  const stopMutation = useMutation({
    mutationFn: (target: { targetType: PublishTargetType; localId: number }) =>
      unpublishTarget(target.targetType, target.localId),
    onMutate: (target) => setStoppingKey(publishTargetKey(target.targetType, target.localId)),
    onSettled: () => setStoppingKey(null),
    onSuccess: () => {
      invalidateTargets()
      showToast(t('publish.targets.stopSucceeded'))
    },
    onError: showApiError,
  })

  const syncMutation = useMutation({
    mutationFn: syncAllPublished,
    meta: { overlay: 'saving' },
    onSuccess: () => {
      invalidateTargets()
      showToast(t('publish.targets.syncSucceeded'))
    },
    onError: showApiError,
  })

  const importAnswersMutation = useMutation({
    mutationFn: importRemoteAnswers,
    meta: { overlay: 'saving' },
    onSuccess: (result) => {
      showToast(
        t('publish.targets.importAnswersSucceeded', {
          importedCount: result.imported_count,
          skippedCount: result.skipped_count,
        }),
      )
    },
    onError: showApiError,
  })

  function toggle(target: PublishTargetRead, checked: boolean) {
    const key = keyForTarget(target)
    setSelectedKeys((current) => {
      const next = new Set(current)
      if (checked) {
        next.add(key)
      } else {
        next.delete(key)
      }
      return next
    })
  }

  function goToConfirm() {
    if (selectedTargets.length === 0) {
      showToast(t('publish.targets.noSelection'), 'error')
      return
    }
    setMode('confirm')
  }

  return {
    mode,
    setMode,
    selectedKeys,
    selectedTargets,
    toggle,
    goToConfirm,
    stoppingKey,
    publishMutation,
    stopMutation,
    syncMutation,
    importAnswersMutation,
  }
}
