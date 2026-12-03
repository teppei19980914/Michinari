import { useEffect } from 'react'
import { Navigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getDashboard } from '../api/dashboard'
import { listGoals } from '../api/goals'
import { apiErrorMessage } from '../api/client'
import { t } from '../locales/t'
import { ROUTES } from '../constants/routes'
import { TodayMessage } from '../features/dashboard/TodayMessage'
import { ScheduleRevisionBanner } from '../features/dashboard/ScheduleRevisionBanner'
import { WarningBanner } from '../features/dashboard/WarningBanner'
import { TodayStatusSection } from '../features/dashboard/TodayStatusSection'
import { TodayQuotaSection } from '../features/dashboard/TodayQuotaSection'
import { GoalCardList } from '../features/dashboard/GoalCardList'
import { StatsSummary } from '../features/dashboard/StatsSummary'
import { WeeklyDigestSection } from '../features/dashboard/WeeklyDigestSection'
import { RecapThemeSection } from '../features/dashboard/RecapThemeSection'
import { RecentActivityCalendarSection } from '../features/dashboard/RecentActivityCalendarSection'
import { OnThisDaySection } from '../features/dashboard/OnThisDaySection'
import { QuizTodaySection } from '../features/dashboard/QuizTodaySection'
import { AutostartBanner } from '../features/dashboard/AutostartBanner'
import { ReminderOnboardingPrompt } from '../features/desktop/ReminderOnboardingPrompt'
import { GoalTabBar } from '../features/record/GoalTabBar'
import { useGoalReportTabs } from '../features/record/useGoalReportTabs'
import { resolveTargetGoalId } from '../features/record/resolveTargetGoalId'
import { resolveDashboardGuard } from '../features/dashboard/resolveDashboardGuard'
import { QUERY_KEYS } from '../constants/queryKeys'

/** SC-01 ダッシュボード（仕様書6.1）。起動時の初期表示画面。
 *
 * GET /dashboard 1回でこの画面に必要な全情報（本日の状態を含む）を取得する
 * （データ構造編6.2「複数のリソースを個別に取得せず1回の呼び出しで返す」、
 * 初期表示2秒以内の性能要件）。今日の一言・直近4週間カレンダー（S-4 4-5）のみ
 * 例外として別クエリで非同期取得する（前者はAI応答待ちのため、後者はGET /calendarを
 * 月次カレンダーと共用するため）。
 *
 * 進行中の目標が2件以上の場合、日次報告・カレンダーと同じGoalTabBarで対象目標を
 * 切り替える方式に統一した（Phase25、旧仕様6.1「全目標を1画面で俯瞰」の据え置き判断
 * （1.1改8）を撤回）。goal_cards・goal_stats・today_quota・weekly_digests・warning・
 * 今日の一言はいずれもgoal_id付きの配列としてAPIから返るため、バックエンド変更なしで
 * 選択中goal_idへの絞り込みのみで対応できる。本日の状態（record_state）・本日の
 * 日種別・直近4週間カレンダーは目標に紐づかないアプリ全体の値のため、この目標切り替えの
 * 影響を受けない。 */
export function DashboardPage() {
  const dashboardQuery = useQuery({ queryKey: QUERY_KEYS.dashboard(), queryFn: getDashboard })
  const goalsQuery = useQuery({ queryKey: QUERY_KEYS.goals(), queryFn: () => listGoals() })
  const goalTabs = useGoalReportTabs(goalsQuery.data ?? [])
  const { reportableGoals, showGoalSelector, selectedGoalId, setSelectedGoalId } = goalTabs

  useEffect(() => {
    if (selectedGoalId === null && reportableGoals.length > 0) {
      setSelectedGoalId(reportableGoals[0].id)
    }
  }, [reportableGoals, selectedGoalId, setSelectedGoalId])

  // 表示状態（ローディング/エラー/表示可）の判定はresolveDashboardGuardへ集約している。
  // 全フックの呼び出しが済んだ後で評価する必要があるため、ここで呼ぶ。
  const guard = resolveDashboardGuard({ dashboard: dashboardQuery, goals: goalsQuery })
  if (guard.kind === 'LOADING') {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (guard.kind === 'ERROR') {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(guard.error)}</p>
  }

  // 目標が0件の初回起動時はウェルカム画面へ誘導する（仕様書「初回起動時のウェルカム画面」）。
  // 判定はDBの全goal件数（DRAFT等も含む）で都度行い、専用フラグは持たない。
  if ((goalsQuery.data ?? []).length === 0) {
    return <Navigate to={ROUTES.welcome} replace />
  }

  const dashboard = guard.dashboard
  const targetGoalId = resolveTargetGoalId(goalTabs)
  const goalCards = dashboard.goal_cards.filter((card) => card.goal_id === targetGoalId)
  const goalStats = dashboard.goal_stats.filter((stats) => stats.goal_id === targetGoalId)
  const todayQuota = dashboard.today_quota.filter((item) => item.goal_id === targetGoalId)
  const weeklyDigest = dashboard.weekly_digests.find((item) => item.goal_id === targetGoalId) ?? null
  // 今日の復習は資格試験目標に限るため、読書・仕事目標では該当項目が無く0件扱いになる
  // （仕様変更2026-12-03、目標の絞り込み）。
  const todayQuizCount =
    dashboard.today_quiz_counts.find((item) => item.goal_id === targetGoalId)?.count ?? 0
  const targetGoalCategory = goalsQuery.data?.find((goal) => goal.id === targetGoalId)?.category
  // 「進行中の目標があり、記録が一度も確定されていない」という実データ（ドメインイベント）
  // で判定する。location.stateのような遷移1回限りの状態には依存しない（S-4 4-2）ため、
  // リロード・ブラウザバックをまたいでも、最初の記録確定まで表示され続ける。
  const showFirstRecordBanner =
    !dashboard.has_ever_reported_record && dashboard.goal_cards.length > 0

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4 p-4">
      <h1 className="text-xl font-semibold text-text-primary">{t('dashboard.title')}</h1>

      <ReminderOnboardingPrompt open={dashboard.show_reminder_onboarding_prompt} />
      <AutostartBanner show={dashboard.show_reminder_autostart_banner} />

      {showFirstRecordBanner && (
        <p className="rounded-md bg-accent-muted-bg p-3 text-sm text-accent-muted-text">
          {t('dashboard.firstRecordBanner')}
        </p>
      )}

      {showGoalSelector && (
        <GoalTabBar
          goals={reportableGoals}
          selectedGoalId={selectedGoalId}
          onSelect={setSelectedGoalId}
        />
      )}

      <TodayMessage goalId={targetGoalId} />
      <WarningBanner goalCards={goalCards} />
      <ScheduleRevisionBanner goalCards={goalCards} />
      <TodayStatusSection logicalDate={dashboard.logical_date} recordState={dashboard.record_state} />
      <TodayQuotaSection
        todayQuota={todayQuota}
        availableSlotNames={dashboard.available_slot_names}
        isBufferDay={dashboard.today_day_type === 'BUFFER'}
      />
      <GoalCardList goalCards={goalCards} />
      <StatsSummary
        goalStats={goalStats}
        goalCards={goalCards}
        reportRateWindowDays={dashboard.report_rate_window_days}
      />
      {targetGoalId !== null && targetGoalCategory !== 'WORK' ? (
        <RecapThemeSection goalId={targetGoalId} />
      ) : (
        <WeeklyDigestSection digest={weeklyDigest} />
      )}
      {targetGoalId !== null && <QuizTodaySection goalId={targetGoalId} count={todayQuizCount} />}
      <RecentActivityCalendarSection today={dashboard.logical_date} />
      <OnThisDaySection onThisDay={dashboard.on_this_day} />
    </div>
  )
}
