/** `PublishTargetsSection`の状態をまとめるフック（目標一覧→目標ごとの詳細設定
 * （選択→確認→公開）、公開停止、同期）。ミューテーションは`usePublishTargetMutations`に
 * 分離した（CODING_RULES.md「保守性（複雑度）」の1関数100行の目安に収めるため、
 * `useExamGoalWizard.ts`と同じ考え方）。
 */
import { useState } from 'react'
import { t } from '../../locales/t'
import { useToast } from '../../components/toastContext'
import type { PublishTargetRead } from '../../api/publish'
import { groupTargetsByGoal, keyForTarget } from './publishTargetKey'
import { usePublishTargetMutations } from './usePublishTargetMutations'

type Mode = 'list' | 'detail' | 'confirm'

export function usePublishTargets(targets: PublishTargetRead[]) {
  const { showToast } = useToast()
  const [mode, setMode] = useState<Mode>('list')
  const [selectedGoalId, setSelectedGoalId] = useState<number | null>(null)
  const [selectedKeys, setSelectedKeys] = useState<Set<string>>(new Set())

  const goals = groupTargetsByGoal(targets)
  const selectedGoal = goals.find((goal) => goal.goalId === selectedGoalId) ?? null
  const detailTargets = selectedGoal?.targets ?? []
  const selectedTargets = detailTargets.filter((target) => selectedKeys.has(keyForTarget(target)))

  function resetToList() {
    setSelectedGoalId(null)
    setSelectedKeys(new Set())
    setMode('list')
  }

  const mutations = usePublishTargetMutations({ selectedTargets, onPublished: resetToList })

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
    backToList: resetToList,
    goToConfirm,
    backToDetail,
    ...mutations,
  }
}
