/** 統計サマリの出し分けを固定する（Phase 35）。
 *
 * 予備日消費率は資格試験目標にしか意味がない（読書・仕事は日種別による計画運用の対象外で、
 * バックエンドも null を返す）。読書・仕事の目標に「予備日消費率: —」が並ぶと、設定し忘れの
 * ように見えてしまうため、項目ごと出さないことを固定する。
 *
 * カテゴリの判定そのものは `statsVisibility.test.ts` が担う。 */
import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { GOAL_ID, makeGoalCard, makeGoalStats } from '../../test/fixtures'
import { StatsSummary } from './StatsSummary'

const WINDOW_DAYS = 14

afterEach(() => {
  cleanup()
})

describe('StatsSummary', () => {
  it('renders nothing when there is no statistics yet', () => {
    const { container } = renderWithProviders(
      <StatsSummary goalStats={[]} goalCards={[]} reportRateWindowDays={WINDOW_DAYS} />,
    )

    expect(container.textContent).toBe('')
  })

  it('shows a progress bar for the report rate (dataviz richness)', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats({ recent_report_rate: 0.6 })]}
        goalCards={[makeGoalCard()]}
        reportRateWindowDays={WINDOW_DAYS}
      />,
    )

    expect(screen.getAllByRole('progressbar')[0].getAttribute('aria-valuenow')).toBe('60')
  })

  it('does not render a progress bar for the buffer usage rate when it is unavailable', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats({ buffer_usage_rate: null })]}
        goalCards={[makeGoalCard()]}
        reportRateWindowDays={WINDOW_DAYS}
      />,
    )

    // 報告率の1本のみ（バッファ消費率は算出不可のため描かない）。
    expect(screen.getAllByRole('progressbar')).toHaveLength(1)
  })

  it('shows the buffer usage rate for an exam goal', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats({ buffer_usage_rate: 0.25 })]}
        goalCards={[makeGoalCard()]}
        reportRateWindowDays={WINDOW_DAYS}
      />,
    )

    expect(screen.getByText(t('dashboard.stats.bufferUsageRate'))).toBeDefined()
  })

  it('marks the buffer usage rate as unavailable when it could not be computed', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats({ buffer_usage_rate: null })]}
        goalCards={[makeGoalCard()]}
        reportRateWindowDays={WINDOW_DAYS}
      />,
    )

    expect(screen.getByText(t('dashboard.stats.bufferUsageRateUnavailable'))).toBeDefined()
  })

  it('drops the buffer usage rate entirely for a reading goal', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats({ buffer_usage_rate: null })]}
        goalCards={[makeGoalCard({ category: 'READING' })]}
        reportRateWindowDays={WINDOW_DAYS}
      />,
    )

    expect(screen.queryByText(t('dashboard.stats.bufferUsageRate'))).toBeNull()
    expect(screen.queryByText(t('dashboard.stats.bufferUsageRateUnavailable'))).toBeNull()
  })

  it('shows the window length that came from the settings', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats()]}
        goalCards={[makeGoalCard()]}
        reportRateWindowDays={30}
      />,
    )

    expect(
      screen.getByText(t('dashboard.stats.recentReportRate', { windowDays: 30 })),
    ).toBeDefined()
  })

  it('links each goal to the analytics screen filtered by that goal', () => {
    renderWithProviders(
      <StatsSummary
        goalStats={[makeGoalStats()]}
        goalCards={[makeGoalCard()]}
        reportRateWindowDays={WINDOW_DAYS}
      />,
    )

    expect(
      screen.getByRole('link', { name: t('dashboard.stats.analyticsLink') }).getAttribute('href'),
    ).toContain(`goal=${GOAL_ID}`)
  })
})
