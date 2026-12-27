import { useEffect, type ReactElement } from 'react'
import { Navigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getDashboard, type DashboardRead } from '../api/dashboard'
import { listGoals, type GoalRead } from '../api/goals'
import { apiErrorMessage } from '../api/client'
import { t } from '../locales/t'
import { ROUTES } from '../constants/routes'
import { Button } from '../components/Button'
import { TodayMessage } from '../features/dashboard/TodayMessage'
import { ScheduleRevisionBanner } from '../features/dashboard/ScheduleRevisionBanner'
import { TodayStatusSection } from '../features/dashboard/TodayStatusSection'
import { TodayScheduleItemsSection } from '../features/dashboard/TodayScheduleItemsSection'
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
import { DashboardCardSlot } from '../features/dashboard/DashboardCardSlot'
import { reconcileDashboardLayout, type DashboardCardId } from '../features/dashboard/dashboardCardRegistry'
import { useDashboardLayoutEditor } from '../features/dashboard/useDashboardLayoutEditor'
import { QUERY_KEYS } from '../constants/queryKeys'

/** カードの種類→ローカライズ済み見出しのロケールキー対応表。 */
const CARD_LABEL_KEYS: Record<DashboardCardId, string> = {
  todayMessage: 'dashboard.cards.todayMessage',
  todaySchedule: 'dashboard.todaySchedule.title',
  stats: 'dashboard.stats.title',
  goalCards: 'dashboard.cards.goalCards',
  weeklyRecap: 'dashboard.cards.weeklyRecap',
  calendar: 'dashboard.recentActivityCalendar.title',
  quiz: 'quiz.dashboardTitle',
  onThisDay: 'dashboard.onThisDay.title',
}

/** `renderDashboardCardContent`が必要とする、選択中の目標・日付に絞り込み済みの値一式。 */
type DashboardCardContext = {
  dashboard: DashboardRead
  targetGoalId: number | null
  targetGoalCategory: GoalRead['category'] | undefined
  goalCards: DashboardRead['goal_cards']
  goalStats: DashboardRead['goal_stats']
  todayScheduleItems: DashboardRead['today_schedule_items']
  weeklyDigest: DashboardRead['weekly_digests'][number] | null
  todayQuizCount: number
}

/** カードの種類とここで使う値の対応づけ（返り値をReactElementに固定した網羅的なswitch。
 * GoalCardBodyと同じ理由で、idの追加漏れをtscが検知するようにする）。DashboardPage本体の
 * 行数を抑えるためモジュールスコープの純粋関数として切り出す（CODING_RULES.md
 * 「1関数100行以内」）。 */
function renderDashboardCardContent(id: DashboardCardId, ctx: DashboardCardContext): ReactElement | null {
  const { dashboard, targetGoalId, targetGoalCategory, goalCards, goalStats, todayScheduleItems, weeklyDigest, todayQuizCount } =
    ctx
  switch (id) {
    case 'todayMessage':
      return <TodayMessage goalId={targetGoalId} />
    case 'todaySchedule':
      return (
        <TodayScheduleItemsSection
          todayScheduleItems={todayScheduleItems}
          availableSlotNames={dashboard.available_slot_names}
        />
      )
    case 'stats':
      return (
        <StatsSummary
          goalStats={goalStats}
          goalCards={goalCards}
          reportRateWindowDays={dashboard.report_rate_window_days}
        />
      )
    case 'goalCards':
      return <GoalCardList goalCards={goalCards} />
    case 'weeklyRecap':
      return targetGoalId !== null && targetGoalCategory !== 'WORK' ? (
        <RecapThemeSection goalId={targetGoalId} />
      ) : (
        <WeeklyDigestSection digest={weeklyDigest} />
      )
    case 'quiz':
      return targetGoalId !== null ? <QuizTodaySection goalId={targetGoalId} count={todayQuizCount} /> : null
    case 'calendar':
      return <RecentActivityCalendarSection today={dashboard.logical_date} />
    case 'onThisDay':
      return <OnThisDaySection onThisDay={dashboard.on_this_day} />
  }
}

/** SC-01 ダッシュボード（仕様書6.1）。起動時の初期表示画面。
 *
 * GET /dashboard 1回でこの画面に必要な全情報（本日の状態を含む）を取得する
 * （データ構造編6.2「複数のリソースを個別に取得せず1回の呼び出しで返す」、
 * 初期表示2秒以内の性能要件）。今日の一言・直近4週間カレンダー（S-4 4-5）のみ
 * 例外として別クエリで非同期取得する（前者はAI応答待ちのため、後者はGET /calendarを
 * 月次カレンダーと共用するため）。ダッシュボードのカスタマイズ機能（仕様書1.1改87）の配置も
 * `layout_cards`としてGET /dashboardに含めており、専用の往復は増やさない。
 *
 * 進行中の目標が2件以上の場合、日次報告・カレンダーと同じGoalTabBarで対象目標を
 * 切り替える方式に統一した（Phase25、旧仕様6.1「全目標を1画面で俯瞰」の据え置き判断
 * （1.1改8）を撤回）。goal_cards・goal_stats・today_schedule_items・weekly_digests・
 * 今日の一言はいずれもgoal_id付きの配列としてAPIから返るため、バックエンド変更なしで
 * 選択中goal_idへの絞り込みのみで対応できる。本日の状態（record_state）・本日の
 * 日種別・直近4週間カレンダーは目標に紐づかないアプリ全体の値のため、この目標切り替えの
 * 影響を受けない。 */
export function DashboardPage() {
  const dashboardQuery = useQuery({ queryKey: QUERY_KEYS.dashboard(), queryFn: getDashboard })
  const goalsQuery = useQuery({ queryKey: QUERY_KEYS.goals(), queryFn: () => listGoals() })
  const goalTabs = useGoalReportTabs(goalsQuery.data ?? [])
  const { reportableGoals, showGoalSelector, selectedGoalId, setSelectedGoalId } = goalTabs
  // ダッシュボードのカスタマイズ機能（表示順・幅・表示/非表示、仕様書1.1改87）。まだ取得中
  // （dashboardQuery.data === undefined）の間は空配列を渡す。フック自体は呼び出し順を
  // 一定に保つ必要がある（Reactのフックのルール）ため、後続のガードより前で呼ぶ。
  const effectiveCards = reconcileDashboardLayout(dashboardQuery.data?.layout_cards ?? [])
  const layoutEditor = useDashboardLayoutEditor(effectiveCards)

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
  const todayScheduleItems = dashboard.today_schedule_items.filter(
    (item) => item.goal_id === targetGoalId,
  )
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

  // 編集中は非表示カードも薄く表示したまま残す（何を隠しているか確認できるように、
  // DashboardCardFrame参照）。通常表示では非表示カードを描画自体しない。
  const visibleCards = layoutEditor.isEditing
    ? layoutEditor.cards
    : layoutEditor.cards.filter((card) => !card.hidden)
  const cardContext: DashboardCardContext = {
    dashboard,
    targetGoalId,
    targetGoalCategory,
    goalCards,
    goalStats,
    todayScheduleItems,
    weeklyDigest,
    todayQuizCount,
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-4 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text-primary">{t('dashboard.title')}</h1>
        <div className="flex items-center gap-2">
          {layoutEditor.isEditing && (
            <Button variant="secondary" onClick={layoutEditor.resetToDefault}>
              {t('dashboard.layoutEditor.resetButton')}
            </Button>
          )}
          <Button
            variant="secondary"
            onClick={layoutEditor.isEditing ? layoutEditor.finishEditing : layoutEditor.startEditing}
          >
            {layoutEditor.isEditing
              ? t('dashboard.layoutEditor.doneButton')
              : t('dashboard.layoutEditor.editButton')}
          </Button>
        </div>
      </div>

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

      <ScheduleRevisionBanner goalCards={goalCards} />
      <TodayStatusSection logicalDate={dashboard.logical_date} recordState={dashboard.record_state} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {visibleCards.map((card, index) => (
          <DashboardCardSlot
            key={card.id}
            card={card}
            label={t(CARD_LABEL_KEYS[card.id as DashboardCardId])}
            isEditing={layoutEditor.isEditing}
            isFirst={index === 0}
            isLast={index === visibleCards.length - 1}
            onMoveUp={() => layoutEditor.moveUp(card.id)}
            onMoveDown={() => layoutEditor.moveDown(card.id)}
            onToggleHidden={() => layoutEditor.toggleHidden(card.id, card.hidden)}
            onChangeSpan={(span) => layoutEditor.changeSpan(card.id, span)}
            onDragStart={() => layoutEditor.beginDrag(card.id)}
            onDrop={() => layoutEditor.dropOn(card.id)}
          >
            {renderDashboardCardContent(card.id as DashboardCardId, cardContext)}
          </DashboardCardSlot>
        ))}
      </div>
    </div>
  )
}
