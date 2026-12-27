import { Link } from 'react-router-dom'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { ProgressBar } from '../../components/ProgressBar'
import { StatTile } from '../../components/StatTile'
import { formatPercent } from '../../utils/format'
import { ROUTES } from '../../constants/routes'
import type { DashboardRead } from '../../api/dashboard'
import { buildCategoryByGoalId, showsBufferUsageRate } from './statsVisibility'

type StatsSummaryProps = {
  goalStats: DashboardRead['goal_stats']
  /** カテゴリ判定のために同じ目標の目標カードを受け取る（statsVisibility.ts参照）。 */
  goalCards: DashboardRead['goal_cards']
  reportRateWindowDays: number
}

/** 統計サマリ（仕様書6.1「連続報告日数、直近30日の報告率、バッファ消費率」）。実効速度は
 * 教材分量の廃止に伴い算出根拠が無くなったため廃止した（開発Todo_資格試験教材分量廃止・
 * スケジュール統合_v1.0 D-06）。
 * 連続報告日数・報告率・予備日消費率は目標開始日を起点に算出するため、目標ごとに表示する。
 * 予備日消費率は資格試験目標にのみ表示する（読書・仕事目標は日種別による計画運用の対象外の
 * ため。statsVisibility.ts参照）。
 * 「直近N日」のNは app_setting（dashboard.report_rate_window_days）から取得した値を表示し、
 * ソースコードへ数値を直接書かない（CLAUDE.md ゼロハードコーディング）。 */
export function StatsSummary({ goalStats, goalCards, reportRateWindowDays }: StatsSummaryProps) {
  if (goalStats.length === 0) {
    return null
  }
  const categoryByGoalId = buildCategoryByGoalId(goalCards)

  return (
    <Card>
      <h2 className="mb-2 font-medium text-text-primary">{t('dashboard.stats.title')}</h2>
      <div className="space-y-4">
        {goalStats.map((stats) => (
          <div key={stats.goal_id}>
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium text-text-secondary">{stats.goal_name}</h3>
              <Link
                to={`${ROUTES.analytics}?goal=${stats.goal_id}`}
                className="text-xs text-accent hover:underline"
              >
                {t('dashboard.stats.analyticsLink')}
              </Link>
            </div>
            <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-3 sm:grid-cols-3">
              <StatTile
                label={t('dashboard.stats.consecutiveReportDays')}
                value={String(stats.consecutive_report_days)}
              />
              <StatTile
                label={t('dashboard.stats.recentReportRate', { windowDays: reportRateWindowDays })}
                value={formatPercent(stats.recent_report_rate)}
              >
                <ProgressBar
                  ratio={stats.recent_report_rate}
                  label={`${t('dashboard.stats.recentReportRate', { windowDays: reportRateWindowDays })} ${formatPercent(stats.recent_report_rate)}`}
                />
              </StatTile>
              {showsBufferUsageRate(categoryByGoalId[stats.goal_id]) && (
                <StatTile
                  label={t('dashboard.stats.bufferUsageRate')}
                  value={
                    stats.buffer_usage_rate === null
                      ? t('dashboard.stats.bufferUsageRateUnavailable')
                      : formatPercent(stats.buffer_usage_rate)
                  }
                >
                  {stats.buffer_usage_rate !== null && (
                    <ProgressBar
                      ratio={stats.buffer_usage_rate}
                      label={`${t('dashboard.stats.bufferUsageRate')} ${formatPercent(stats.buffer_usage_rate)}`}
                    />
                  )}
                </StatTile>
              )}
            </dl>
          </div>
        ))}
      </div>
    </Card>
  )
}
