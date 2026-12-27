import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { t } from '../locales/t'
import { apiErrorMessage } from '../api/client'
import { listGoals } from '../api/goals'
import { GoalTabBar } from '../features/record/GoalTabBar'
import { resolveByGoalCategory } from '../features/goal/goalCategoryVariant'
import { QualityTrendTab } from '../features/analytics/QualityTrendTab'
import { AnalyticsStatusFilterFieldset } from '../features/analytics/AnalyticsStatusFilterFieldset'
import { GrowthDescriptionTab } from '../features/analytics/GrowthDescriptionTab'
import { ReadingLogHistoryTab } from '../features/analytics/ReadingLogHistoryTab'
import { WorkLogHistoryTab } from '../features/analytics/WorkLogHistoryTab'
import { MilestoneListTab } from '../features/analytics/MilestoneListTab'
import { QuizAccuracyTab } from '../features/analytics/QuizAccuracyTab'
import { MoodTrendTab } from '../features/analytics/MoodTrendTab'
import {
  DEFAULT_ANALYTICS_STATUS_FILTER,
  selectableAnalyticsGoals,
  type AnalyticsStatusFilter,
} from '../features/analytics/selectableAnalyticsGoals'
import { QUERY_KEYS } from '../constants/queryKeys'

const EXAM_TABS = [
  { key: 'quality', labelKey: 'analytics.tabs.quality' },
  { key: 'growthDescription', labelKey: 'analytics.tabs.growthDescription' },
  { key: 'milestones', labelKey: 'analytics.tabs.milestones' },
  { key: 'quizAccuracy', labelKey: 'analytics.tabs.quizAccuracy' },
  { key: 'mood', labelKey: 'analytics.tabs.mood' },
] as const

/** 読書目標（category=READING）は品質推移タブがMaterial（教材）に依存し適用できないため、
 * 想起記録の一覧（読書記録）に置き換える（仕様書6.8補足）。 */
const READING_TABS = [
  { key: 'readingLog', labelKey: 'analytics.tabs.readingLog' },
  { key: 'growthDescription', labelKey: 'analytics.tabs.growthDescription' },
  { key: 'milestones', labelKey: 'analytics.tabs.milestones' },
  { key: 'quizAccuracy', labelKey: 'analytics.tabs.quizAccuracy' },
  { key: 'mood', labelKey: 'analytics.tabs.mood' },
] as const

/** 仕事目標（category=WORK）も読書と同じ理由で業務記録の一覧に置き換える（仕様書6.8補足）。
 * クイズ正答率は資格試験・読書のみ対象だが、気分の推移は3種別共通（開発Todo
 * 「ひとこと記録」v1.0）のため仕事目標にも表示する。 */
const WORK_TABS = [
  { key: 'workLog', labelKey: 'analytics.tabs.workLog' },
  { key: 'growthDescription', labelKey: 'analytics.tabs.growthDescription' },
  { key: 'milestones', labelKey: 'analytics.tabs.milestones' },
  { key: 'mood', labelKey: 'analytics.tabs.mood' },
] as const

type TabKey =
  | (typeof EXAM_TABS)[number]['key']
  | (typeof READING_TABS)[number]['key']
  | (typeof WORK_TABS)[number]['key']

/** 種別ごとのタブ構成。要素の形が種別で異なるため union で受ける（as constはTabKeyの導出に必要）。 */
type AnalyticsTabs = typeof EXAM_TABS | typeof READING_TABS | typeof WORK_TABS

/** SC-09 分析（仕様書6.8）。目標を選択し、目標のカテゴリ（資格試験／読書／仕事）に応じた
 * タブ構成でデータを表示する。日次報告（DailyReportPage）と同じGoalTabBarで対象目標を
 * 切り替える方式に統一した（Phase25、分析タブの目標ごと表示の是正）。ダッシュボードの
 * 統計カードからは対象目標を指定した状態（?goal=<id>）で遷移してくる。目標タブに並べる
 * 対象（下書きを除く。既定は着手中（ACTIVE）のみで、状態フィルタで他の状態・アーカイブ済み
 * を任意に追加表示できる。2026-12改訂）はselectableAnalyticsGoals.tsで判定する。
 * （features/dashboard/StatsSummary.tsx参照）。「成長記述」タブも選択中の目標宛てに
 * 絞り込む（Phase26で目標単位に分離、features/analytics/GrowthDescriptionTab.tsx参照）。
 * 成長記述タブの未割り当てメッセージの割当候補（goals）も、本フィルタで絞り込んだ後の
 * リストをそのまま渡すため、フィルタと連動する（2026-12の利用者方針）。 */
export function AnalyticsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [tab, setTab] = useState<TabKey>('quality')
  const [selectedStatuses, setSelectedStatuses] = useState<ReadonlySet<AnalyticsStatusFilter>>(
    DEFAULT_ANALYTICS_STATUS_FILTER,
  )

  const goalsQuery = useQuery({ queryKey: QUERY_KEYS.goals(), queryFn: listGoals })

  if (goalsQuery.isLoading) {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (goalsQuery.isError || !goalsQuery.data) {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(goalsQuery.error)}</p>
  }

  const goals = selectableAnalyticsGoals(goalsQuery.data, selectedStatuses)
  const toggleStatus = (status: AnalyticsStatusFilter) => {
    setSelectedStatuses((prev) => {
      const next = new Set(prev)
      if (next.has(status)) {
        next.delete(status)
      } else {
        next.add(status)
      }
      return next
    })
  }
  const requestedGoalId = Number(searchParams.get('goal'))
  const selectedGoalId = goals.find((g) => g.id === requestedGoalId)?.id ?? goals[0]?.id
  const selectedGoal = goals.find((g) => g.id === selectedGoalId)
  // 目標が1件も無い場合のみ資格試験のタブ構成を仮置きする（画面が空でもタブ枠を描くため）。
  // 種別が決まっている場合は必ず対応表から引き、種別追加時の記述漏れをtscに検知させる。
  const tabs: AnalyticsTabs = selectedGoal
    ? resolveByGoalCategory<AnalyticsTabs>(selectedGoal.category, {
        EXAM: EXAM_TABS,
        READING: READING_TABS,
        WORK: WORK_TABS,
      })
    : EXAM_TABS
  const activeTab: TabKey = tabs.some((item) => item.key === tab) ? tab : tabs[0].key

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4 p-4">
      <h1 className="text-xl font-semibold text-text-primary">{t('analytics.title')}</h1>

      <AnalyticsStatusFilterFieldset selectedStatuses={selectedStatuses} onToggle={toggleStatus} />

      {goals.length === 0 ? (
        <p className="text-sm text-text-faint">{t('analytics.goalSelector.empty')}</p>
      ) : (
        <>
          <GoalTabBar
            goals={goals}
            selectedGoalId={selectedGoalId ?? null}
            onSelect={(goalId) => setSearchParams({ goal: String(goalId) })}
          />

          <div className="flex flex-wrap gap-1 border-b border-border">
            {tabs.map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setTab(item.key)}
                className={`px-3 py-2 text-sm font-medium ${
                  activeTab === item.key
                    ? 'border-b-2 border-accent text-accent-muted-text'
                    : 'text-text-faint hover:text-text-secondary'
                }`}
              >
                {t(item.labelKey)}
              </button>
            ))}
          </div>

          {selectedGoalId !== undefined && selectedGoal?.category === 'EXAM' && (
            <>{activeTab === 'quality' && <QualityTrendTab goalId={selectedGoalId} />}</>
          )}
          {selectedGoalId !== undefined && selectedGoal?.category === 'READING' && (
            <>{activeTab === 'readingLog' && <ReadingLogHistoryTab goalId={selectedGoalId} />}</>
          )}
          {selectedGoalId !== undefined && selectedGoal?.category === 'WORK' && (
            <>{activeTab === 'workLog' && <WorkLogHistoryTab goalId={selectedGoalId} />}</>
          )}
        </>
      )}

      {activeTab === 'growthDescription' && selectedGoalId !== undefined && (
        <GrowthDescriptionTab goalId={selectedGoalId} goals={goals} />
      )}
      {activeTab === 'milestones' && selectedGoalId !== undefined && selectedGoal && (
        <MilestoneListTab goalId={selectedGoalId} category={selectedGoal.category} />
      )}
      {activeTab === 'quizAccuracy' && selectedGoalId !== undefined && (
        <QuizAccuracyTab goalId={selectedGoalId} />
      )}
      {activeTab === 'mood' && selectedGoalId !== undefined && (
        <MoodTrendTab goalId={selectedGoalId} />
      )}
    </div>
  )
}
