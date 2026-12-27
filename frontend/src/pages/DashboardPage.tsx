import { useEffect, useState, type ReactElement, type ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getDashboard } from '../api/dashboard'
import { listGoals } from '../api/goals'
import { updateSettings } from '../api/settings'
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
import { DashboardCardFrame } from '../features/dashboard/DashboardCardFrame'
import {
  DASHBOARD_CARD_DEFAULTS,
  moveDashboardCardDown,
  moveDashboardCardTo,
  moveDashboardCardUp,
  reconcileDashboardLayout,
  setDashboardCardHidden,
  setDashboardCardSpan,
  type DashboardCardId,
  type DashboardLayoutCard,
} from '../features/dashboard/dashboardCardRegistry'
import { QUERY_KEYS } from '../constants/queryKeys'

/** 3カラムグリッド中の占有幅（1〜3）→ Tailwindクラスの対応表。`lg:col-span-${n}`のような
 * 動的な文字列組み立てはTailwind v4の自動クラス検出に乗らないため、リテラルな対応表で
 * 静的に持つ（frontend/src/index.cssの`@source`明示登録の注意書きと同じ理由）。 */
const SPAN_CLASS: Record<number, string> = {
  1: 'lg:col-span-1',
  2: 'lg:col-span-2',
  3: 'lg:col-span-3',
}

/** SC-01 ダッシュボード（仕様書6.1）。起動時の初期表示画面。
 *
 * GET /dashboard 1回でこの画面に必要な全情報（本日の状態を含む）を取得する
 * （データ構造編6.2「複数のリソースを個別に取得せず1回の呼び出しで返す」、
 * 初期表示2秒以内の性能要件）。今日の一言・直近4週間カレンダー（S-4 4-5）のみ
 * 例外として別クエリで非同期取得する（前者はAI応答待ちのため、後者はGET /calendarを
 * 月次カレンダーと共用するため）。ダッシュボードのカスタマイズ機能（1.1改XX）の配置も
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

  // ダッシュボードのカスタマイズ機能（表示順・幅・表示/非表示、1.1改XX）。編集中はローカル
  // stateを真実源にして即座に再描画し、裏でPATCH /settingsへ保存する（AutostartBannerと
  // 同じ「即時ローカル反映＋保存」方式）。保存先はdashboard.layout_cardsと同じ
  // app_setting（dashboard.layout_cards）のため、保存成功後はdashboardクエリを無効化する。
  const [isEditingLayout, setIsEditingLayout] = useState(false)
  const [draftCards, setDraftCards] = useState<DashboardLayoutCard[] | null>(null)
  const [draggedCardId, setDraggedCardId] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const saveLayoutMutation = useMutation({
    mutationFn: (cards: DashboardLayoutCard[]) => updateSettings({ dashboard_layout: { cards } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.dashboard() }),
  })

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

  // サーバーに保存済みの配置と、現在の登録表を突き合わせる（将来のカード追加・削除に強くする、
  // reconcileDashboardLayoutのコメント参照）。編集中はdraftCardsを真実源にする。
  const effectiveCards = reconcileDashboardLayout(dashboard.layout_cards)
  const baseCards = draftCards ?? effectiveCards

  function applyLayoutChange(next: DashboardLayoutCard[]) {
    setDraftCards(next)
    saveLayoutMutation.mutate(next)
  }

  function startEditingLayout() {
    setDraftCards(effectiveCards)
    setIsEditingLayout(true)
  }

  function finishEditingLayout() {
    setIsEditingLayout(false)
    setDraftCards(null)
  }

  function resetLayout() {
    applyLayoutChange(DASHBOARD_CARD_DEFAULTS.map((card) => ({ ...card })))
  }

  /** カードの種類とここで使う値の対応づけ（返り値をReactElementに固定した網羅的なswitch。
   * GoalCardBodyと同じ理由で、idの追加漏れをtscが検知するようにする）。 */
  function renderCardContent(id: DashboardCardId): ReactElement | null {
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
        return targetGoalId !== null ? (
          <QuizTodaySection goalId={targetGoalId} count={todayQuizCount} />
        ) : null
      case 'calendar':
        return <RecentActivityCalendarSection today={dashboard.logical_date} />
      case 'onThisDay':
        return <OnThisDaySection onThisDay={dashboard.on_this_day} />
    }
  }

  const cardLabelKey: Record<DashboardCardId, string> = {
    todayMessage: 'dashboard.cards.todayMessage',
    todaySchedule: 'dashboard.todaySchedule.title',
    stats: 'dashboard.stats.title',
    goalCards: 'dashboard.cards.goalCards',
    weeklyRecap: 'dashboard.cards.weeklyRecap',
    calendar: 'dashboard.recentActivityCalendar.title',
    quiz: 'quiz.dashboardTitle',
    onThisDay: 'dashboard.onThisDay.title',
  }

  // 編集中は非表示カードも薄く表示したまま残す（何を隠しているか確認できるように、
  // DashboardCardFrame参照）。通常表示では非表示カードを描画自体しない。
  const visibleCards = isEditingLayout ? baseCards : baseCards.filter((card) => !card.hidden)

  function renderCard(card: DashboardLayoutCard, index: number): ReactNode {
    const label = t(cardLabelKey[card.id as DashboardCardId])
    const content = renderCardContent(card.id as DashboardCardId)
    const body = isEditingLayout ? (
      <DashboardCardFrame
        cardLabel={label}
        span={card.span as 1 | 2 | 3}
        hidden={card.hidden}
        isFirst={index === 0}
        isLast={index === visibleCards.length - 1}
        onMoveUp={() => applyLayoutChange(moveDashboardCardUp(baseCards, card.id))}
        onMoveDown={() => applyLayoutChange(moveDashboardCardDown(baseCards, card.id))}
        onToggleHidden={() => applyLayoutChange(setDashboardCardHidden(baseCards, card.id, !card.hidden))}
        onChangeSpan={(span) => applyLayoutChange(setDashboardCardSpan(baseCards, card.id, span))}
        onDragStart={() => setDraggedCardId(card.id)}
        onDragOver={() => undefined}
        onDrop={() => {
          if (draggedCardId !== null) {
            applyLayoutChange(moveDashboardCardTo(baseCards, draggedCardId, card.id))
            setDraggedCardId(null)
          }
        }}
      >
        {content}
      </DashboardCardFrame>
    ) : (
      content
    )

    return (
      <div key={card.id} className={SPAN_CLASS[card.span] ?? SPAN_CLASS[1]}>
        {body}
      </div>
    )
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-4 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text-primary">{t('dashboard.title')}</h1>
        <div className="flex items-center gap-2">
          {isEditingLayout && (
            <Button variant="secondary" onClick={resetLayout}>
              {t('common.action.reset')}
            </Button>
          )}
          <Button
            variant="secondary"
            onClick={isEditingLayout ? finishEditingLayout : startEditingLayout}
          >
            {isEditingLayout ? t('dashboard.layoutEditor.doneButton') : t('dashboard.layoutEditor.editButton')}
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
        {visibleCards.map((card, index) => renderCard(card, index))}
      </div>
    </div>
  )
}
