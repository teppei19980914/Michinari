/** `usePublishTargets`のミューテーション（公開・公開停止・同期・Web回答の取り込み）を
 * 分離したもの（CODING_RULES.md「保守性（複雑度）」の1関数100行の目安に収めるため）。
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
import { publishTargetKey } from './publishTargetKey'

export function usePublishTargetMutations({
  selectedTargets,
  onPublished,
}: {
  selectedTargets: PublishTargetRead[]
  onPublished: () => void
}) {
  const queryClient = useQueryClient()
  const { showToast, showApiError } = useToast()
  const [stoppingKey, setStoppingKey] = useState<string | null>(null)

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
      onPublished()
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

  return { stoppingKey, publishMutation, stopMutation, syncMutation, importAnswersMutation }
}
