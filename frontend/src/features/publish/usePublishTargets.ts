/** `PublishTargetsSection`の状態・ミューテーションをまとめるフック（目標一覧→目標ごとの
 * 詳細設定（選択→確認→公開）、公開停止、同期）。CODING_RULES.md「保守性（複雑度）」の
 * 1関数100行の目安に収めるためコンポーネント本体から分離した
 * （`useExamGoalWizard.ts`と同じ考え方）。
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
import { groupTargetsByGoal, keyForTarget, publishTargetKey } from './publishTargetKey'

type Mode = 'list' | 'detail' | 'confirm'

export function usePublishTargets(targets: PublishTargetRead[]) {
  const queryClient = useQueryClient()
  const { showToast, showApiError } = useToast()
  const [mode, setMode] = useState<Mode>('list')
  const [selectedGoalId, setSelectedGoalId] = useState<number | null>(null)
  const [selectedKeys, setSelectedKeys] = useState<Set<string>>(new Set())
  const [stoppingKey, setStoppingKey] = useState<string | null>(null)

  const goals = groupTargetsByGoal(targets)
  const selectedGoal = goals.find((goal) => goal.goalId === selectedGoalId) ?? null
  const detailTargets = selectedGoal?.targets ?? []
  const selectedTargets = detailTargets.filter((target) => selectedKeys.has(keyForTarget(target)))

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
      setSelectedGoalId(null)
      setMode('list')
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

  function openGoalDetail(goalId: number) {
    const goal = goals.find((candidate) => candidate.goalId === goalId)
    setSelectedGoalId(goalId)
    // ガント・単語帳ともデフォルトで選択済みにする（開発Todo_Web公開_v1.0 D-04改訂、
    // 利用者が毎回チェックを入れ直さなくても両方公開できるようにする）。
    setSelectedKeys(new Set((goal?.targets ?? []).map(keyForTarget)))
    setMode('detail')
  }

  function backToList() {
    setSelectedGoalId(null)
    setSelectedKeys(new Set())
    setMode('list')
  }

  function goToConfirm() {
    if (selectedTargets.length === 0) {
      showToast(t('publish.targets.noSelection'), 'error')
      return
    }
    setMode('confirm')
  }

  function backToDetail() {
    setMode('detail')
  }

  return {
    mode,
    goals,
    selectedGoal,
    detailTargets,
    selectedKeys,
    selectedTargets,
    toggle,
    openGoalDetail,
    backToList,
    goToConfirm,
    backToDetail,
    stoppingKey,
    publishMutation,
    stopMutation,
    syncMutation,
    importAnswersMutation,
  }
}
