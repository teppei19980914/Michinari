import type { ReactElement } from 'react'
import { Link } from 'react-router-dom'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { ProgressBar } from '../../components/ProgressBar'
import { formatPercent } from '../../utils/format'
import type { DashboardRead } from '../../api/dashboard'
import { resolveGoalCategoryAccentClass, resolveGoalCategoryIcon } from '../goal/goalCategoryBadge'
import { GoalRoadmapMini } from '../goal/GoalRoadmapMini'

function formatProgressRate(rate: number | null): string {
  return rate === null ? t('dashboard.goalCard.notAvailable') : formatPercent(rate)
}

function formatRemainingDays(days: number | null): string {
  return days === null
    ? t('dashboard.goalCard.remainingDaysUnavailable')
    : t('dashboard.goalCard.remainingDays', { days })
}

function formatRemainingDaysReading(days: number | null): string {
  return days === null
    ? t('dashboard.goalCard.remainingDaysUnavailable')
    : t('dashboard.goalCard.remainingDaysReading', { days })
}

type GoalCard = DashboardRead['goal_cards'][number]

/** 進捗率の数値表記＋視覚的なバー（UIリッチ化の続き、dataviz skillの手順）。
 * `null`（算出不可）の間はバーを描かず数値のフォールバック文言のみ表示する
 * （進捗0%と算出不可を混同させないため、formatProgressRateと同じ区別）。
 * 資格試験の全体進捗率・読書のページ進捗の両方で使う（DRYの原則）。 */
function GoalCardProgressRow({ label, rate }: { label: string; rate: number | null }) {
  return (
    <div>
      <div className="flex justify-between">
        <dt>{label}</dt>
        <dd>{formatProgressRate(rate)}</dd>
      </div>
      {rate !== null && (
        <ProgressBar ratio={rate} label={`${label} ${formatPercent(rate)}`} className="mt-1" />
      )}
    </div>
  )
}

/** 目標カードの見出し（目標種別アイコンUI-08/09/10＋目標名）。3種別のカードで共通に使う
 * （CLAUDE.md DRYの原則、種別ごとに書き写さない）。 */
function GoalCardHeader({ goal }: { goal: GoalCard }) {
  return (
    <div className="mb-2 flex items-center gap-2">
      <img
        src={resolveGoalCategoryIcon(goal.category)}
        alt=""
        className="h-6 w-6 shrink-0 rounded-full"
      />
      <h3 className="font-medium text-text-primary">{goal.goal_name}</h3>
    </div>
  )
}

/** 道のりマップの縮小版（開発Todo_道のりマップ_v1.0.md §0 U2・U15）。3種別のカードで共通に
 * 使う（GoalCardHeaderと同じ理由でDRY）。 */
function GoalCardRoadmap({ goal }: { goal: GoalCard }) {
  return (
    <div className="mb-2">
      {/* GoalCardReadに乖離日数は無い（教材分量廃止D-11で算出根拠ごと廃止、GoalRoadmapRead側の
          overrun_daysとは別物）。遅れ表示が要るときは道のりマップ本体（U7）を見る。 */}
      <GoalRoadmapMini
        category={goal.category}
        progressRatio={goal.roadmap_progress_ratio ?? null}
        isAchieved={goal.roadmap_is_achieved}
        overrunDays={null}
      />
    </div>
  )
}

/** 読書目標のカード内容（仕様書6.1、要件定義書R-71「ノルマではなく残日数・直近記録日・
 * 連続記録日数」）。完了予測日との乖離は表示しない（EXAM専用の計画管理のため）。 */
function ReadingGoalCard({ goal }: { goal: GoalCard }) {
  const book = goal.book
  return (
    <>
      <GoalCardHeader goal={goal} />
      <GoalCardRoadmap goal={goal} />
      <dl className="space-y-1 text-sm text-text-muted">
        <div>{formatRemainingDaysReading(goal.remaining_days)}</div>
        {book && (
          <>
            <div>
              {book.last_reading_date
                ? t('dashboard.goalCard.lastReadingDate', { date: book.last_reading_date })
                : t('dashboard.goalCard.lastReadingDateUnavailable')}
            </div>
            <div>
              {t('dashboard.goalCard.currentStreak', { days: book.current_streak })}
            </div>
            {book.progress_rate !== null && (
              <GoalCardProgressRow label={t('dashboard.goalCard.pageProgress')} rate={book.progress_rate} />
            )}
          </>
        )}
      </dl>
    </>
  )
}

/** 仕事目標のカード内容（仕様書6.1、要件定義書R-74「ノルマではなく経過日数・直近記録日・
 * 連続記録日数・直近の月次報告有無」、DSH-07）。読書と同様、進捗率・完了予測日は表示しない
 * （EXAM専用の計画管理のため）。月次報告タブへの遷移は、読書のReadingGoalCardと同様、
 * カード全体のリンク先（目標詳細、基本情報タブ）から利用者が手動でタブ切替する
 * （URLベースのタブ深いリンクは現状の実装方針に無いため導入しない）。 */
function WorkGoalCard({ goal }: { goal: GoalCard }) {
  const workAssignment = goal.work_assignment
  return (
    <>
      <GoalCardHeader goal={goal} />
      <GoalCardRoadmap goal={goal} />
      <dl className="space-y-1 text-sm text-text-muted">
        {workAssignment && (
          <>
            <div>
              {t('dashboard.goalCard.elapsedDays', { days: workAssignment.elapsed_days })}
            </div>
            <div>
              {workAssignment.last_work_date
                ? t('dashboard.goalCard.lastWorkDate', { date: workAssignment.last_work_date })
                : t('dashboard.goalCard.lastWorkDateUnavailable')}
            </div>
            <div>
              {t('dashboard.goalCard.currentStreakWork', { days: workAssignment.current_streak })}
            </div>
            <div>
              {workAssignment.has_recent_monthly_report
                ? t('dashboard.goalCard.hasRecentMonthlyReport')
                : t('dashboard.goalCard.hasRecentMonthlyReportNone')}
            </div>
          </>
        )}
      </dl>
    </>
  )
}

/** 目標種別に対応するカード部品を選ぶ。
 *
 * 返り値を ReactElement に固定した網羅的なswitchにしてあるため、種別を追加して分岐を
 * 書き忘れると「返り値がundefinedになり得る」としてtscが検知する。入れ子三項だと既定分岐で
 * 静かに資格試験のカードへ落ちるため、この形にしている。
 * （コンポーネントを変数へ代入して描画する書き方は、oxlintのreact(static-components)に
 * 抵触するため採らない。）
 */
function GoalCardBody({ goal }: { goal: GoalCard }): ReactElement {
  switch (goal.category) {
    case 'READING':
      return <ReadingGoalCard goal={goal} />
    case 'WORK':
      return <WorkGoalCard goal={goal} />
    case 'EXAM':
      return <ExamGoalCard goal={goal} />
  }
}

/** 資格試験目標のカード内容。完了予測日との乖離（旧UI-02/03/04、13.4）は教材分量廃止
 * （D-06・D-11）に伴い算出根拠ごと廃止した。遅延案内はScheduleRevisionBanner側で行う。 */
function ExamGoalCard({ goal }: { goal: GoalCard }) {
  return (
    <>
      <GoalCardHeader goal={goal} />
      <GoalCardRoadmap goal={goal} />
      <dl className="space-y-1 text-sm text-text-muted">
        <GoalCardProgressRow label={t('dashboard.goalCard.progressRate')} rate={goal.progress_rate} />
        <div>{formatRemainingDays(goal.remaining_days)}</div>
      </dl>
    </>
  )
}

/** 目標カード一覧（仕様書6.1「進行中の各目標について、全体進捗率、残日数を表示」）。
 * 読書目標（category=READING）はDSH-06に従い、ノルマ相当の指標ではなく残日数・
 * 直近記録日・連続記録日数を表示する。
 * 呼び出し元のDashboardPageはPhase25以降、GoalTabBarで選択中の1目標のみに絞り込んで渡す
 * （DashboardPage.tsx `goal_cards.filter((card) => card.goal_id === targetGoalId)`）ため、
 * ここに渡る件数は常に1件以下。複数件を横に並べる列は使わない（埋まらない列が右の余白として
 * 残るだけのため）。 */
export function GoalCardList({ goalCards }: { goalCards: DashboardRead['goal_cards'] }) {
  if (goalCards.length === 0) {
    return null
  }

  return (
    <div className="grid grid-cols-1 gap-3">
      {goalCards.map((goal) => (
        <Link key={goal.goal_id} to={ROUTES.goalDetail(goal.goal_id)}>
          <Card
            className={`h-full hover:border-accent-disabled ${resolveGoalCategoryAccentClass(goal.category)}`}
          >
            <GoalCardBody goal={goal} />
          </Card>
        </Link>
      ))}
    </div>
  )
}
